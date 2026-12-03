"""Tools for discovering and communicating with specialist agents."""

import asyncio
import json
import logging

from datetime import date, datetime
from decimal import Decimal

from langchain.tools import tool

from agents.common.client import discover, send
from agents.concierge.agent_registry import AGENT_REGISTRY


logger = logging.getLogger(__name__)


def validate_request(agent_name: str, request: dict) -> None:
    """Reject malformed requests before contacting a specialist."""

    fields = {
        "flight": {
            "origin", "destination", "departure_date",
            "return_date", "travelers"
        },
        "hotel": {
            "destination", "check_in", "check_out", "travelers"
        },
        "tours": {
            "destination", "start_date", "end_date", "travelers"
        },
        "currency": {
            "source", "target"
        }
    }

    required = fields[agent_name]

    allowed = required | (
        {"category"} if agent_name == "tours" else set()
    )

    if (
        not isinstance(request, dict)
        or not required <= request.keys()
        or request.keys() - allowed
    ):
        raise ValueError(
            f"Invalid request fields for {agent_name}: "
            f"expected {sorted(required)}"
        )

    for key, value in request.items():

        if key == "travelers":
            if type(value) is not int or value <= 0:
                raise ValueError(
                    "Travelers must be a positive integer."
                )

        elif key == "category" and value is None:
            continue

        elif not isinstance(value, str) or not value.strip():
            raise ValueError(f"{key} must be nonempty text.")

    if agent_name == "currency":

        for value in request.values():
            if (
                len(value.strip()) != 3
                or not value.strip().isascii()
                or not value.strip().isalpha()
            ):
                raise ValueError(
                    "Currency codes must contain three letters."
                )

    else:
        start, end = {
            "flight": ("departure_date", "return_date"),
            "hotel": ("check_in", "check_out"),
            "tours": ("start_date", "end_date")
        }[agent_name]

        start_date = date.fromisoformat(request[start])
        end_date = date.fromisoformat(request[end])

        if agent_name == "tours":
            if end_date < start_date:
                raise ValueError(
                    "End date cannot be before start date."
                )

        elif end_date <= start_date:
            raise ValueError(
                "End date must be after start date."
            )


def validate_records(agent_name: str, records: list) -> None:
    """Validate specialist records used for planning and calculations."""

    text_fields = {
        "flight": (
            "id", "origin", "destination",
            "out_depart", "out_arrive",
            "return_depart", "return_arrive"
        ),
        "hotel": (
            "id", "destination",
            "available_from", "available_until"
        ),
        "tours": (
            "id", "destination", "name",
            "category", "start", "end"
        )
    }[agent_name]

    number_fields = {
        "flight": ("seats", "fare_minor"),
        "hotel": (
            "rooms", "capacity",
            "rooms_required", "nightly_minor"
        ),
        "tours": ("places", "price_minor")
    }[agent_name]

    units = {
        "flight": {"return_per_person"},
        "hotel": {"per_room_per_night"},
        "tours": {"per_person", "per_group"}
    }

    if not isinstance(records, list):
        raise ValueError("Specialist results must be a list.")

    for record in records:

        if not isinstance(record, dict):
            raise ValueError(
                "Each specialist result must be an object."
            )

        for field in (*text_fields, "currency", "unit"):
            if (
                not isinstance(record.get(field), str)
                or not record[field].strip()
            ):
                raise ValueError(
                    f"Invalid or missing result field: {field}"
                )

        for field in number_fields:
            value = record.get(field)

            if type(value) is not int or value < 0:
                raise ValueError(
                    f"Invalid or missing result field: {field}"
                )

        if record["unit"] not in units[agent_name]:
            raise ValueError("Unexpected pricing unit.")

        currency = record["currency"]

        if (
            len(currency) != 3
            or not currency.isascii()
            or not currency.isalpha()
        ):
            raise ValueError("Invalid result currency.")

        if agent_name == "hotel":

            if (
                record["capacity"] <= 0
                or record["rooms_required"] <= 0
                or record["rooms_required"] > record["rooms"]
            ):
                raise ValueError(
                    "Invalid hotel capacity or room count."
                )

            if (
                date.fromisoformat(record["available_until"])
                < date.fromisoformat(record["available_from"])
            ):
                raise ValueError("Invalid hotel availability dates.")

        else:
            pairs = (
                (
                    ("out_depart", "out_arrive"),
                    ("return_depart", "return_arrive")
                )
                if agent_name == "flight"
                else (("start", "end"),)
            )

            for start, end in pairs:

                start_time = datetime.fromisoformat(record[start])
                end_time = datetime.fromisoformat(record[end])

                if (
                    start_time.utcoffset() is None
                    or end_time.utcoffset() is None
                ):
                    raise ValueError(
                        "Result timestamps must include timezones."
                    )

                if end_time <= start_time:
                    raise ValueError("Invalid result date range.")


def validate_response_against_request(
    agent_name: str,
    request: dict,
    result: dict
) -> None:
    """Ensure returned options match the specialist request."""

    if agent_name == "currency":
        return

    key = {
        "flight": "flights",
        "hotel": "hotels",
        "tours": "tours"
    }[agent_name]

    travelers = request["travelers"]

    for record in result[key]:

        if (
            record["destination"].casefold()
            != request["destination"].casefold()
        ):
            raise ValueError("Incorrect result destination.")

        if agent_name == "flight":

            if (
                record["origin"].casefold()
                != request["origin"].casefold()
            ):
                raise ValueError("Incorrect flight origin.")

            if record["seats"] < travelers:
                raise ValueError("Insufficient flight seats.")

            if record["out_depart"][:10] != request["departure_date"]:
                raise ValueError("Incorrect departure date.")

            if record["return_depart"][:10] != request["return_date"]:
                raise ValueError("Incorrect return date.")

        elif agent_name == "hotel":

            if (
                date.fromisoformat(record["available_from"])
                > date.fromisoformat(request["check_in"])
                or date.fromisoformat(record["available_until"])
                < date.fromisoformat(request["check_out"])
            ):
                raise ValueError(
                    "Hotel is unavailable for the requested dates."
                )

            required_rooms = (
                travelers + record["capacity"] - 1
            ) // record["capacity"]

            if record["rooms"] < required_rooms:
                raise ValueError("Insufficient hotel rooms.")

            if record["rooms_required"] != required_rooms:
                raise ValueError("Incorrect required room count.")

        elif agent_name == "tours":

            if record["places"] < travelers:
                raise ValueError("Insufficient activity places.")

            if (
                date.fromisoformat(record["start"][:10])
                < date.fromisoformat(request["start_date"])
                or date.fromisoformat(record["end"][:10])
                > date.fromisoformat(request["end_date"])
            ):
                raise ValueError(
                    "Activity is outside the requested dates."
                )

            category = request.get("category")

            if (
                category
                and record["category"].casefold() != category.casefold()
            ):
                raise ValueError("Incorrect activity category.")


def parse_specialist_result(
    agent_name: str,
    raw_result: str
) -> dict:
    """Convert specialist responses into structured Python data."""

    if agent_name == "currency":

        rate = Decimal(raw_result.strip())

        if not rate.is_finite() or rate <= 0:
            raise ValueError(
                "Exchange rate must be finite and positive."
            )

        return {"exchange_rate": str(rate)}

    if agent_name == "tours":

        decoder = json.JSONDecoder()
        results = []
        position = 0

        while position < len(raw_result):

            while (
                position < len(raw_result)
                and raw_result[position].isspace()
            ):
                position += 1

            if position >= len(raw_result):
                break

            item, position = decoder.raw_decode(
                raw_result,
                position
            )

            results.extend(
                item if isinstance(item, list) else [item]
            )

        validate_records(agent_name, results)

        return {"tours": results}

    result = json.loads(raw_result)

    key = {
        "flight": "flights",
        "hotel": "hotels"
    }[agent_name]

    if (
        not isinstance(result, dict)
        or result.get("status") != "success"
    ):
        raise ValueError(
            "Specialist did not return a successful result."
        )

    validate_records(agent_name, result.get(key))

    if (
        type(result.get("count")) is not int
        or result["count"] != len(result[key])
    ):
        raise ValueError(
            "Specialist result count does not match its records."
        )

    return result


def normalize_city(city: str) -> str:
    """Normalize airport codes used by the simulated dataset."""

    city = city.strip()

    aliases = {
        "hel": "Helsinki",
        "lon": "London",
        "lhr": "London"
    }

    return aliases.get(city.casefold(), city)


def discover_registered_agent(agent_name: str) -> dict:
    """Discover one registered agent and verify its skills."""

    registered_agent = AGENT_REGISTRY[agent_name]

    card = discover(registered_agent["url"])

    advertised_skills = [
        skill["id"]
        for skill in card.get("skills", [])
    ]

    if not set(registered_agent["skills"]) <= set(advertised_skills):
        raise ValueError("Required agent skills are missing.")

    logger.info(
        "agent_discovered agent=%s skills=%s",
        agent_name,
        advertised_skills
    )

    return {
        "agent": agent_name,
        "skills": advertised_skills,
        "description": card["description"]
    }


@tool
async def discover_agents() -> dict:
    """Discover all registered travel specialists and their skills."""

    names = list(AGENT_REGISTRY)

    results = await asyncio.gather(
        *[
            asyncio.to_thread(discover_registered_agent, name)
            for name in names
        ],
        return_exceptions=True
    )

    agents = []

    for name, result in zip(names, results):

        if isinstance(result, Exception):
            agents.append({
                "agent": name,
                "status": "error",
                "error": "Specialist discovery failed."
            })
        else:
            agents.append(result)

    return {"agents": agents}


async def call_specialist(
    agent_name: str,
    request: dict
) -> dict:
    """Communicate with a registered specialist agent."""

    if agent_name not in AGENT_REGISTRY:
        raise ValueError(f"Unknown specialist agent: {agent_name}")

    registered_agent = AGENT_REGISTRY[agent_name]

    try:
        validate_request(agent_name, request)

        logger.info(
            "agent_selected agent=%s skills=%s",
            agent_name,
            registered_agent["skills"]
        )

        response = await send(
            registered_agent["url"],
            json.dumps(request)
        )

        parsed = parse_specialist_result(
            agent_name,
            response["text"]
        )

        validate_response_against_request(
            agent_name,
            request,
            parsed
        )

        logger.info(
            "agent_call_completed agent=%s task_id=%s",
            agent_name,
            response["task_id"]
        )

        return {
            "agent": agent_name,
            "task_id": response["task_id"],
            "state": response["state"],
            "result": parsed
        }

    except Exception as e:

        logger.warning(
            "agent_call_failed agent=%s error=%s",
            agent_name,
            type(e).__name__
        )

        return {
            "agent": agent_name,
            "status": "error",
            "error": "Specialist request failed."
        }


@tool
async def search_flight_options(
    origin: str,
    destination: str,
    departure_date: str,
    return_date: str,
    travelers: int
) -> dict:
    """Search available return flights using full city names,
    YYYY-MM-DD dates and the number of travelers."""

    return await call_specialist(
        "flight",
        {
            "origin": normalize_city(origin),
            "destination": normalize_city(destination),
            "departure_date": departure_date,
            "return_date": return_date,
            "travelers": travelers
        }
    )


@tool
async def search_hotel_options(
    destination: str,
    check_in: str,
    check_out: str,
    travelers: int
) -> dict:
    """Search available hotels using a city name,
    YYYY-MM-DD hotel dates and traveler count."""

    return await call_specialist(
        "hotel",
        {
            "destination": normalize_city(destination),
            "check_in": check_in,
            "check_out": check_out,
            "travelers": travelers
        }
    )


@tool
async def search_tour_options(
    destination: str,
    start_date: str,
    end_date: str,
    travelers: int,
    category: str | None = None
) -> dict:
    """Search available activities. Omit category to retrieve
    all activities within the requested date range."""

    request = {
        "destination": normalize_city(destination),
        "start_date": start_date,
        "end_date": end_date,
        "travelers": travelers
    }

    if category is not None:
        request["category"] = category

    return await call_specialist("tours", request)


@tool
async def retrieve_exchange_rate(
    source: str,
    target: str = "EUR"
) -> dict:
    """Retrieve a simulated exchange rate using currency codes."""

    return await call_specialist(
        "currency",
        {
            "source": source.upper().strip(),
            "target": target.upper().strip()
        }
    )
