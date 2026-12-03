"""Deterministic planning tools for the Travel Concierge."""

from langchain.tools import tool
from datetime import date

from calculator import (
    convert_currency,
    calculate_total_cost,
)

@tool
def currency_conversion_tool(
    amount_minor: int,
    source: str,
    target: str = "EUR"
) -> dict:
    """Convert an amount from one supported currency to another.

    Amounts must be provided in minor units, such as cents or pence.
    """

    try:
        converted = convert_currency(
            amount_minor=amount_minor,
            source=source,
            target=target,
        )

        return {
            "original_amount_minor": amount_minor,
            "source_currency": source,
            "converted_amount_minor": converted,
            "target_currency": target,
        }

    except Exception as e:
        return {
            "error": str(e)
        }


@tool
def trip_cost_tool(
    flight: dict,
    hotel: dict,
    tours: list[dict],
    travelers: int,
    check_in: str,
    check_out: str,
    budget_minor: int,
    target_currency: str = "EUR",
) -> dict:
    """Calculate total flight, hotel and tour costs and check the budget."""

    try:
        return calculate_total_cost(
            flight=flight,
            hotel=hotel,
            tours=tours,
            travelers=travelers,
            check_in=check_in,
            check_out=check_out,
            budget_minor=budget_minor,
            target_currency=target_currency,
        )

    except Exception as e:
        return {
            "error": str(e)
        }


@tool
def validate_travel_dates(
    departure_date: str,
    return_date: str,
    check_in: str,
    check_out: str,
) -> dict:
    """Validate departure, return, hotel check-in and check-out dates."""

    try:
        departure = date.fromisoformat(departure_date)
        returning = date.fromisoformat(return_date)
        checkin = date.fromisoformat(check_in)
        checkout = date.fromisoformat(check_out)

        errors = []

        if returning <= departure:
            errors.append("Return date must be after departure date.")

        if checkout <= checkin:
            errors.append("Hotel check-out must be after check-in.")

        if checkin < departure:
            errors.append("Hotel check-in cannot be before departure.")

        if checkout > returning:
            errors.append("Hotel check-out cannot be after return.")

        return {
            "valid": len(errors) == 0,
            "errors": errors,
        }

    except ValueError as e:
        return {
            "valid": False,
            "errors": [f"Invalid date: {e}"],
        }


@tool
def check_budget(
    estimated_total_minor: int,
    budget_minor: int,
    currency: str = "EUR",
) -> dict:
    """Check whether the estimated trip cost is within the user's budget."""

    if estimated_total_minor < 0 or budget_minor < 0:
        return {
            "valid": False,
            "error": "Costs and budget cannot be negative.",
        }

    difference = budget_minor - estimated_total_minor

    return {
        "valid": True,
        "estimated_total_minor": estimated_total_minor,
        "budget_minor": budget_minor,
        "remaining_budget_minor": difference,
        "within_budget": difference >= 0,
        "currency": currency,
    }