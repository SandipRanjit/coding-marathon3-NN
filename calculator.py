from decimal import Decimal, ROUND_HALF_UP
from datetime import date

from database.queries import get_exchange_rate


def convert_currency(
    amount_minor: int,
    source: str,
    target: str = "EUR"
) -> int:

    if amount_minor < 0:
        raise ValueError("Amount cannot be negative.")

    rate = get_exchange_rate(source, target)

    converted = Decimal(amount_minor) * rate

    return int(
        converted.quantize(
            Decimal("1"),
            rounding=ROUND_HALF_UP
        )
    )

def calculate_total_cost(
    flight: dict,
    hotel: dict,
    tours: list[dict],
    travelers: int,
    check_in: str,
    check_out: str,
    budget_minor: int,
    target_currency: str = "EUR"
) -> dict:

    nights = (
        date.fromisoformat(check_out)
        - date.fromisoformat(check_in)
    ).days

    if nights <= 0 or travelers <= 0:
        raise ValueError("Invalid nights or traveler count.")

    if budget_minor < 0:
        raise ValueError("Budget cannot be negative.")

    # Flight cost
    flight_cost = convert_currency(
        flight["fare_minor"] * travelers,
        flight["currency"],
        target_currency
    )

    # Hotel cost
    rooms = hotel["rooms_required"]

    hotel_cost = convert_currency(
        hotel["nightly_minor"] * rooms * nights,
        hotel["currency"],
        target_currency
    )

    # Tour costs
    tour_cost = 0

    for tour in tours:

        if tour["unit"] == "per_person":
            amount = tour["price_minor"] * travelers

        elif tour["unit"] == "per_group":
            amount = tour["price_minor"]

        else:
            raise ValueError("Unknown tour pricing unit.")

        tour_cost += convert_currency(
            amount,
            tour["currency"],
            target_currency
        )

    # Total cost
    total_cost = flight_cost + hotel_cost + tour_cost
    remaining_budget = budget_minor - total_cost

    return {
        "travelers": travelers,
        "nights": nights,
        "rooms": rooms,
        "flight_cost_minor": flight_cost,
        "hotel_cost_minor": hotel_cost,
        "tour_cost_minor": tour_cost,
        "total_cost_minor": total_cost,
        "budget_minor": budget_minor,
        "remaining_budget_minor": remaining_budget,
        "within_budget": total_cost <= budget_minor,
        "currency": target_currency
    }

