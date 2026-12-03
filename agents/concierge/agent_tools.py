"""Tools for discovering and communicating with specialist agents."""

from agents.common.client import discover
from agents.concierge.agent_registry import AGENT_REGISTRY
import json
import logging
import math
from datetime import date, datetime
from typing import Literal
from langchain.tools import tool


logger = logging.getLogger(__name__)


def validate_request(agent_name: str, request: dict) -> None:
    """Reject malformed requests before contacting a specialist."""
    fields = {
        "flight": {"origin", "destination", "departure_date", "return_date", "travelers"},
        "hotel": {"destination", "check_in", "check_out", "travelers"},
        "tours": {"destination", "start_date", "end_date", "travelers"},
        "currency": {"source", "target"},
    }
    required = fields[agent_name]
    allowed = required | ({"category"} if agent_name == "tours" else set())
    if not isinstance(request, dict) or not required <= request.keys() or request.keys() - allowed:
        raise ValueError(f"Invalid request fields for {agent_name}: expected {sorted(required)}")
    for key, value in request.items():
        if key == "travelers":
            if type(value) is not int or value <= 0:
                raise ValueError("Travelers must be a positive integer.")
        elif key == "category" and value is None:
            continue
        elif not isinstance(value, str) or not value.strip():
            raise ValueError(f"{key} must be nonempty text.")
    if agent_name == "currency":
        for value in request.values():
            if len(value.strip()) != 3 or not value.strip().isascii() or not value.strip().isalpha():
                raise ValueError("Currency codes must contain three letters.")
    else:
        start, end = {
            "flight": ("departure_date", "return_date"),
            "hotel": ("check_in", "check_out"),
            "tours": ("start_date", "end_date"),
        }[agent_name]
        if date.fromisoformat(request[end]) <= date.fromisoformat(request[start]):
            raise ValueError("End date must be after start date.")


def validate_records(agent_name: str, records: list) -> None:
    """Check fields used for itinerary planning and cost calculations."""
    text_fields = {
        "flight": ("id", "origin", "destination", "out_depart", "out_arrive", "return_depart", "return_arrive"),
        "hotel": ("id", "destination", "available_from", "available_until"),
        "tours": ("id", "destination", "name", "category", "start", "end"),
    }[agent_name]
    number_fields = {
        "flight": ("seats", "fare_minor"),
        "hotel": ("rooms", "capacity", "rooms_required", "nightly_minor"),
        "tours": ("places", "price_minor"),
    }[agent_name]
    units = {"flight": {"return_per_person"}, "hotel": {"per_room_per_night"}, "tours": {"per_person", "per_group"}}
    if not isinstance(records, list):
        raise ValueError("Specialist results must be a list.")
    for record in records:
        if not isinstance(record, dict):
            raise ValueError("Each specialist result must be an object.")
        for field in (*text_fields, "currency", "unit"):
            if not isinstance(record.get(field), str) or not record[field].strip():
                raise ValueError(f"Invalid or missing result field: {field}")
        for field in number_fields:
            value = record.get(field)
            if type(value) is not int or value < 0:
                raise ValueError(f"Invalid or missing result field: {field}")
        if record["unit"] not in units[agent_name]:
            raise ValueError("Unexpected pricing unit.")
        if len(record["currency"]) != 3 or not record["currency"].isascii() or not record["currency"].isalpha():
            raise ValueError("Invalid result currency.")
        if agent_name == "hotel":
            if record["capacity"] <= 0 or record["rooms_required"] <= 0 or record["rooms_required"] > record["rooms"]:
                raise ValueError("Invalid hotel capacity or room count.")
            if date.fromisoformat(record["available_until"]) < date.fromisoformat(record["available_from"]):
                raise ValueError("Invalid hotel availability dates.")
        else:
            pairs = (("out_depart", "out_arrive"), ("return_depart", "return_arrive")) if agent_name == "flight" else (("start", "end"),)
            for start, end in pairs:
                if datetime.fromisoformat(record[end]) <= datetime.fromisoformat(record[start]):
                    raise ValueError("Invalid result date range.")


def parse_specialist_result(agent_name: str, raw_result: str):
    """Convert specialist responses into structured Python data."""

    import json

    if agent_name == "currency":
        rate = float(raw_result.strip())
        if not math.isfinite(rate) or rate <= 0:
            raise ValueError("Exchange rate must be finite and positive.")
        return {"exchange_rate": rate}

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

            results.extend(item if isinstance(item, list) else [item])

        validate_records(agent_name, results)
        return {"tours": results}

    result = json.loads(raw_result)
    key = {"flight": "flights", "hotel": "hotels"}[agent_name]
    if not isinstance(result, dict) or result.get("status") != "success":
        raise ValueError("Specialist did not return a successful result.")
    validate_records(agent_name, result.get(key))
    if type(result.get("count")) is not int or result["count"] != len(result[key]):
        raise ValueError("Specialist result count does not match its records.")
    return result

@tool
def discover_agent(
    agent_name: Literal["flight", "hotel", "currency", "tours"]
) -> dict:
    """Discover a registered specialist agent and its advertised skills."""

    if agent_name not in AGENT_REGISTRY:
        raise ValueError(f"Unknown specialist agent: {agent_name}")

    registered_agent = AGENT_REGISTRY[agent_name]

    card = discover(registered_agent["url"])

    advertised_skills = [
        skill["id"]
        for skill in card.get("skills", [])
    ]

    if not set(registered_agent["skills"]) <= set(advertised_skills):
        raise ValueError("Agent does not advertise its registered skills.")
    logger.info("agent_discovered agent=%s skills=%s", agent_name, advertised_skills)

    return {
        "name": card["name"],
        "description": card["description"],
        "url": registered_agent["url"],
        "registered_skills": registered_agent["skills"],
        "advertised_skills": advertised_skills,
    }


@tool
async def call_specialist_agent(
    agent_name: Literal["flight", "hotel", "currency", "tours"],
    request: dict
) -> dict:
    """Send a structured request to a registered specialist agent."""

    from agents.common.client import send
    import json

    if agent_name not in AGENT_REGISTRY:
        raise ValueError(f"Unknown specialist agent: {agent_name}")

    registered_agent = AGENT_REGISTRY[agent_name]

    validate_request(agent_name, request)
    logger.info("agent_selected agent=%s skills=%s", agent_name, registered_agent["skills"])
    try:
        result = await send(registered_agent["url"], json.dumps(request))
        parsed = parse_specialist_result(agent_name, result["text"])
    except Exception:
        logger.warning("agent_call_failed agent=%s", agent_name)
        raise
    logger.info("agent_call_completed agent=%s task_id=%s", agent_name, result["task_id"])

    return {
        "agent": agent_name,
        "task_id": result["task_id"],
        "state": result["state"],
        "result": parsed,
    }