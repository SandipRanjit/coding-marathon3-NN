"""Deterministic planning tools for the Travel Concierge."""

import logging

from datetime import date, datetime
from itertools import product, combinations

from langchain.tools import tool

from calculator import (
    convert_currency,
    calculate_total_cost
)


logger = logging.getLogger(__name__)


@tool
def currency_conversion_tool(
    amount_minor: int,
    source: str,
    target: str = "EUR",
    rate: str | None = None
) -> dict:
    """Convert currency using a supplied exchange rate."""

    try:
        converted = convert_currency(
            amount_minor=amount_minor,
            source=source,
            target=target,
            rate=rate
        )

        return {
            "original_amount_minor": amount_minor,
            "source_currency": source,
            "converted_amount_minor": converted,
            "target_currency": target,
            "rate": rate
        }

    except Exception as e:
        return {"error": str(e)}


@tool
def trip_cost_tool(
    flight: dict,
    hotel: dict,
    tours: list[dict],
    travelers: int,
    check_in: str,
    check_out: str,
    budget_minor: int,
    exchange_rates: dict,
    task_ids: dict,
    target_currency: str = "EUR"
) -> dict:
    """Calculate travel costs and generate a cost ledger."""

    try:
        required_agents = ["flight", "hotel", "currency"]

        if any(not task_ids.get(agent) for agent in required_agents):
            raise ValueError("Missing required A2A task IDs.")

        for tour in tours:
            tour_task_id = task_ids.get("tour_options", {}).get(
                tour["id"],
                task_ids.get("tours")
            )

            if not tour_task_id:
                raise ValueError(
                    f"Missing task ID for tour {tour['id']}"
                )

        return calculate_total_cost(
            flight=flight,
            hotel=hotel,
            tours=tours,
            travelers=travelers,
            check_in=check_in,
            check_out=check_out,
            budget_minor=budget_minor,
            target_currency=target_currency,
            exchange_rates=exchange_rates,
            task_ids=task_ids
        )

    except Exception as e:
        return {"error": str(e)}


@tool
def validate_travel_dates(
    departure_date: str,
    return_date: str,
    check_in: str | None = None,
    check_out: str | None = None
) -> dict:
    """Validate travel dates and optional accommodation dates."""

    try:
        departure = date.fromisoformat(departure_date)
        returning = date.fromisoformat(return_date)

        errors = []

        if returning <= departure:
            errors.append("Return date must be after departure.")

        if check_in is not None and check_out is not None:

            checkin = date.fromisoformat(check_in)
            checkout = date.fromisoformat(check_out)

            if checkout <= checkin:
                errors.append("Check-out must be after check-in.")

            if checkin < departure:
                errors.append("Check-in cannot be before departure.")

            if checkout > returning:
                errors.append("Check-out cannot be after return.")

        elif check_in is not None or check_out is not None:
            errors.append("Provide both hotel dates or neither.")

        return {
            "valid": not errors,
            "errors": errors
        }

    except ValueError as e:
        return {
            "valid": False,
            "errors": [str(e)]
        }


def derive_travel_window(flight: dict) -> dict:
    """Derive hotel dates and activity times from a flight."""

    outbound = datetime.fromisoformat(flight["out_depart"])
    arrival = datetime.fromisoformat(flight["out_arrive"])
    departure = datetime.fromisoformat(flight["return_depart"])
    returning = datetime.fromisoformat(flight["return_arrive"])

    if any(
        dt.utcoffset() is None
        for dt in [outbound, arrival, departure, returning]
    ):
        raise ValueError("Flight timestamps must include timezones.")

    if not outbound < arrival < departure < returning:
        raise ValueError("Invalid flight schedule.")

    check_in = arrival.date()
    check_out = departure.date()

    nights = (check_out - check_in).days

    if nights <= 0:
        raise ValueError("Invalid accommodation period.")

    return {
        "flight_id": flight["id"],
        "destination": flight["destination"],
        "check_in": check_in.isoformat(),
        "check_out": check_out.isoformat(),
        "nights": nights,
        "activity_start": arrival.isoformat(),
        "activity_end": departure.isoformat()
    }


@tool
def get_travel_window(flight: dict) -> dict:
    """Determine hotel dates and activity times from a selected flight."""

    try:
        return {
            "valid": True,
            **derive_travel_window(flight)
        }

    except Exception as e:
        return {
            "valid": False,
            "errors": [str(e)]
        }


def check_itinerary(
    flight: dict,
    hotel: dict,
    tours: list[dict],
    travelers: int,
    check_in: str,
    check_out: str,
    min_activities: int = 2,
    preferences: list[str] | None = None,
    required_nights: int | None = None
) -> dict:
    """Check availability, preferences and schedule consistency."""

    errors = []

    try:
        if type(travelers) is not int or travelers <= 0:
            raise ValueError("Invalid traveler count.")

        if type(min_activities) is not int or min_activities < 0:
            raise ValueError("Invalid minimum activity count.")

        window = derive_travel_window(flight)

        arrival = datetime.fromisoformat(window["activity_start"])
        departure = datetime.fromisoformat(window["activity_end"])

        checkin = date.fromisoformat(check_in)
        checkout = date.fromisoformat(check_out)

        nights = (checkout - checkin).days
        destination = flight["destination"].casefold()

        # Flight availability
        if flight["seats"] < travelers:
            errors.append("Insufficient flight seats.")

        # Hotel availability
        if hotel["destination"].casefold() != destination:
            errors.append("Hotel destination does not match flight.")

        if check_in != window["check_in"]:
            errors.append("Check-in does not match flight arrival.")

        if check_out != window["check_out"]:
            errors.append("Check-out does not match return departure.")

        if nights <= 0:
            errors.append("Invalid accommodation dates.")

        if required_nights is not None and nights != required_nights:
            errors.append("Accommodation does not match required nights.")

        available_from = date.fromisoformat(hotel["available_from"])
        available_until = date.fromisoformat(hotel["available_until"])

        if checkin < available_from or checkout > available_until:
            errors.append("Hotel unavailable for the selected dates.")

        capacity = hotel["capacity"]

        if type(capacity) is not int or capacity <= 0:
            raise ValueError("Invalid hotel capacity.")

        required_rooms = (travelers + capacity - 1) // capacity

        if hotel["rooms"] < required_rooms:
            errors.append("Insufficient hotel rooms.")

        if hotel["rooms_required"] != required_rooms:
            errors.append("Incorrect required room count.")

        # Activity availability
        if len(tours) < min_activities:
            errors.append("Insufficient number of activities.")

        tour_ids = [tour["id"] for tour in tours]

        if len(tour_ids) != len(set(tour_ids)):
            errors.append("Duplicate activities.")

        schedules = []

        for tour in tours:

            tour_id = tour["id"]

            start = datetime.fromisoformat(tour["start"])
            end = datetime.fromisoformat(tour["end"])

            if start.utcoffset() is None or end.utcoffset() is None:
                raise ValueError("Activity timestamps require timezones.")

            if tour["destination"].casefold() != destination:
                errors.append(f"{tour_id}: incorrect destination.")

            if tour["places"] < travelers:
                errors.append(f"{tour_id}: insufficient places.")

            if end <= start:
                errors.append(f"{tour_id}: invalid time range.")
                continue

            if start < arrival or end > departure:
                errors.append(f"{tour_id}: conflicts with flight schedule.")

            schedules.append((start, end, tour_id))

        # Activity overlap
        schedules.sort(key=lambda item: item[0])

        for i, current in enumerate(schedules):

            for following in schedules[i + 1:]:

                if following[0] >= current[1]:
                    break

                errors.append(
                    f"{current[2]} and {following[2]} overlap."
                )

        # Activity preferences
        if preferences:

            categories = {
                tour["category"].casefold()
                for tour in tours
            }

            for preference in preferences:
                if preference.casefold() not in categories:
                    errors.append(
                        f"No activity matches {preference}."
                    )

        return {
            "valid": not errors,
            "errors": errors,
            "nights": nights,
            "rooms_required": required_rooms,
            "activity_count": len(tours)
        }

    except Exception as e:
        return {
            "valid": False,
            "errors": errors + [str(e)]
        }


@tool
def validate_itinerary(
    flight: dict,
    hotel: dict,
    tours: list[dict],
    travelers: int,
    check_in: str,
    check_out: str,
    min_activities: int = 2,
    preferences: list[str] | None = None,
    required_nights: int | None = None
) -> dict:
    """Validate selected travel options."""

    return check_itinerary(
        flight=flight,
        hotel=hotel,
        tours=tours,
        travelers=travelers,
        check_in=check_in,
        check_out=check_out,
        min_activities=min_activities,
        preferences=preferences,
        required_nights=required_nights
    )


@tool
def check_budget(
    estimated_total_minor: int,
    budget_minor: int,
    currency: str = "EUR"
) -> dict:
    """Check whether the travel cost is within budget."""

    if estimated_total_minor < 0 or budget_minor < 0:
        return {
            "valid": False,
            "error": "Costs and budget cannot be negative."
        }

    remaining = budget_minor - estimated_total_minor

    return {
        "valid": True,
        "estimated_total_minor": estimated_total_minor,
        "budget_minor": budget_minor,
        "remaining_budget_minor": remaining,
        "within_budget": remaining >= 0,
        "currency": currency
    }


@tool
def select_travel_plan(
    flights: list[dict],
    hotels: list[dict],
    tours: list[dict],
    travelers: int,
    budget_minor: int,
    exchange_rates: dict,
    task_ids: dict,
    min_activities: int = 2,
    preferences: list[str] | None = None,
    required_nights: int | None = None
) -> dict:
    """Compare specialist options, validate schedules and revise the
    initial plan if it exceeds the budget.

    Pass actual specialist records, Currency Agent exchange rates
    and actual A2A task IDs. All monetary values use minor units.
    """

    try:
        if type(travelers) is not int or travelers <= 0:
            raise ValueError("Invalid traveler count.")

        if type(budget_minor) is not int or budget_minor < 0:
            raise ValueError("Invalid budget.")

        if type(min_activities) is not int or min_activities < 2:
            raise ValueError("At least two activities are required.")

        if not flights or not hotels:
            return {
                "status": "no_suitable_plan",
                "reason": "Flights or hotels are unavailable."
            }

        if len(tours) < min_activities:
            return {
                "status": "no_suitable_plan",
                "reason": "Insufficient available activities."
            }

        if any(
            not task_ids.get(agent)
            for agent in ["flight", "hotel", "currency"]
        ):
            raise ValueError("Missing required A2A task IDs.")

        for tour in tours:

            task_id = task_ids.get("tour_options", {}).get(
                tour["id"],
                task_ids.get("tours")
            )

            if not task_id:
                raise ValueError(
                    f"Missing task ID for {tour['id']}"
                )

        required_categories = {
            preference.casefold()
            for preference in preferences or []
        }

        activity_count = max(
            min_activities,
            len(required_categories)
        )

        if len(tours) < activity_count:
            return {
                "status": "no_suitable_plan",
                "reason": "Insufficient activities for requested preferences."
            }

        tour_combinations = list(
            combinations(tours, activity_count)
        )

        candidates = []

        # Compare available combinations
        for flight, hotel, selected_tours in product(
            flights,
            hotels,
            tour_combinations
        ):

            selected_tours = list(selected_tours)

            try:
                window = derive_travel_window(flight)
            except ValueError:
                continue

            validation = check_itinerary(
                flight=flight,
                hotel=hotel,
                tours=selected_tours,
                travelers=travelers,
                check_in=window["check_in"],
                check_out=window["check_out"],
                min_activities=min_activities,
                preferences=preferences,
                required_nights=required_nights
            )

            if not validation["valid"]:
                continue

            costs = calculate_total_cost(
                flight=flight,
                hotel=hotel,
                tours=selected_tours,
                travelers=travelers,
                check_in=window["check_in"],
                check_out=window["check_out"],
                budget_minor=budget_minor,
                target_currency="EUR",
                exchange_rates=exchange_rates,
                task_ids=task_ids
            )

            candidates.append({
                "flight": flight,
                "hotel": hotel,
                "tours": selected_tours,
                "travel_window": window,
                "validation": validation,
                "costs": costs
            })

        if not candidates:
            return {
                "status": "no_suitable_plan",
                "reason": (
                    "No available combination satisfies "
                    "the schedule and preferences."
                )
            }

        # Choose an initial plan prioritizing availability
        initial_plan = max(
            candidates,
            key=lambda plan: (
                plan["flight"]["seats"],
                plan["hotel"]["rooms"],
                sum(tour["places"] for tour in plan["tours"])
            )
        )

        cheapest_plan = min(
            candidates,
            key=lambda plan: plan["costs"]["total_cost_minor"]
        )

        initial_cost = initial_plan["costs"]["total_cost_minor"]

        initial_selection = {
            "flight": initial_plan["flight"]["id"],
            "hotel": initial_plan["hotel"]["id"],
            "tours": [
                tour["id"]
                for tour in initial_plan["tours"]
            ],
            "total_minor": initial_cost,
            "within_budget": initial_plan["costs"]["within_budget"]
        }

        logger.info(
            "initial_plan cost=%s budget=%s",
            initial_cost,
            budget_minor
        )

        revisions = []

        selected_plan = initial_plan

        # Revise an over-budget plan using cheaper alternatives
        if not initial_plan["costs"]["within_budget"]:

            selected_plan = cheapest_plan

            revised_cost = selected_plan["costs"]["total_cost_minor"]

            revisions.append({
                "attempt": 1,
                "previous_total_minor": initial_cost,
                "revised_total_minor": revised_cost,
                "savings_minor": initial_cost - revised_cost,
                "flight": selected_plan["flight"]["id"],
                "hotel": selected_plan["hotel"]["id"],
                "tours": [
                    tour["id"]
                    for tour in selected_plan["tours"]
                ],
                "within_budget": (
                    selected_plan["costs"]["within_budget"]
                )
            })

            logger.info(
                "budget_revision previous=%s revised=%s",
                initial_cost,
                revised_cost
            )

        if not selected_plan["costs"]["within_budget"]:

            return {
                "status": "over_budget",
                "reason": "No evaluated valid combination fits the budget.",
                "combinations_checked": len(candidates),
                "initial_selection": initial_selection,
                "revisions": revisions,
                "minimum_cost_minor": (
                    cheapest_plan["costs"]["total_cost_minor"]
                ),
                "budget_minor": budget_minor,
                "cheapest_plan": cheapest_plan
            }

        return {
            "status": "success",
            "combinations_checked": len(candidates),
            "initial_selection": initial_selection,
            "revisions": revisions,
            "selected_plan": selected_plan,
            "simulated": True,
            "bookings_made": False,
            "excluded_expenses": [
                "meals",
                "local transport",
                "insurance"
            ]
        }

    except Exception as e:

        logger.warning("planning_failed error=%s", str(e))

        return {
            "status": "error",
            "error": str(e)
        }