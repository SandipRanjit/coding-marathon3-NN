from decimal import Decimal, ROUND_HALF_UP
from datetime import date

from database.queries import get_exchange_rate


def convert_currency(
    amount_minor: int,
    source: str,
    target: str = "EUR",
    rate: str | Decimal | None = None
) -> int:

    if type(amount_minor) is not int or amount_minor < 0:
        raise ValueError("Amount must be a non-negative integer.")

    source = source.upper().strip()
    target = target.upper().strip()

    if source == target:
        exchange_rate = Decimal("1.00")

    elif rate is not None:
        exchange_rate = Decimal(str(rate))

    else:
        exchange_rate = get_exchange_rate(source, target)

    if not exchange_rate.is_finite() or exchange_rate <= 0:
        raise ValueError("Invalid exchange rate.")

    converted = Decimal(amount_minor) * exchange_rate

    return int(
        converted.quantize(
            Decimal("1"),
            rounding=ROUND_HALF_UP
        )
    )


def resolve_exchange_rate(
    source: str,
    target: str,
    exchange_rates: dict | None = None
) -> Decimal:

    source = source.upper().strip()
    target = target.upper().strip()

    if source == target:
        return Decimal("1.00")

    if exchange_rates is None:
        rate = get_exchange_rate(source, target)

    else:
        key = f"{source}_{target}"

        if key not in exchange_rates:
            raise ValueError(f"Missing exchange rate: {key}")

        rate = Decimal(str(exchange_rates[key]))

    if not rate.is_finite() or rate <= 0:
        raise ValueError("Invalid exchange rate.")

    return rate


def create_cost_entry(
    option_id: str | None,
    source_agent: str,
    task_id: str | None,
    unit_price_minor: int,
    unit: str,
    quantity: int,
    currency: str,
    target_currency: str,
    exchange_rates: dict | None = None
) -> dict:

    if type(unit_price_minor) is not int or unit_price_minor < 0:
        raise ValueError("Invalid unit price.")

    if type(quantity) is not int or quantity <= 0:
        raise ValueError("Quantity must be a positive integer.")

    original_minor = unit_price_minor * quantity

    rate = resolve_exchange_rate(
        currency,
        target_currency,
        exchange_rates
    )

    converted_minor = convert_currency(
        amount_minor=original_minor,
        source=currency,
        target=target_currency,
        rate=rate
    )

    return {
        "option_id": option_id,
        "source_agent": source_agent,
        "task_id": task_id,
        "unit_price_minor": unit_price_minor,
        "unit": unit,
        "quantity": quantity,
        "original_minor": original_minor,
        "currency": currency,
        "rate": str(rate),
        "converted_minor": converted_minor,
        "target_currency": target_currency
    }


def calculate_total_cost(
    flight: dict,
    hotel: dict,
    tours: list[dict],
    travelers: int,
    check_in: str,
    check_out: str,
    budget_minor: int,
    target_currency: str = "EUR",
    exchange_rates: dict | None = None,
    task_ids: dict | None = None
) -> dict:

    target_currency = target_currency.upper().strip()

    nights = (
        date.fromisoformat(check_out)
        - date.fromisoformat(check_in)
    ).days

    if type(travelers) is not int or travelers <= 0:
        raise ValueError("Travelers must be a positive integer.")

    if nights <= 0:
        raise ValueError("Invalid number of nights.")

    if type(budget_minor) is not int or budget_minor < 0:
        raise ValueError("Invalid budget.")

    if task_ids is None:
        task_ids = {}

    entries = []

    # Flight cost
    flight_unit = flight.get("unit", "return_per_person")

    if flight_unit != "return_per_person":
        raise ValueError("Unknown flight pricing unit.")

    flight_entry = create_cost_entry(
        option_id=flight.get("id"),
        source_agent="flight",
        task_id=task_ids.get("flight"),
        unit_price_minor=flight["fare_minor"],
        unit=flight_unit,
        quantity=travelers,
        currency=flight["currency"],
        target_currency=target_currency,
        exchange_rates=exchange_rates
    )

    entries.append(flight_entry)
    flight_cost = flight_entry["converted_minor"]

    # Hotel cost
    rooms = hotel["rooms_required"]

    if type(rooms) is not int or rooms <= 0:
        raise ValueError("Invalid room count.")

    hotel_unit = hotel.get("unit", "per_room_per_night")

    if hotel_unit != "per_room_per_night":
        raise ValueError("Unknown hotel pricing unit.")

    hotel_entry = create_cost_entry(
        option_id=hotel.get("id"),
        source_agent="hotel",
        task_id=task_ids.get("hotel"),
        unit_price_minor=hotel["nightly_minor"],
        unit=hotel_unit,
        quantity=rooms * nights,
        currency=hotel["currency"],
        target_currency=target_currency,
        exchange_rates=exchange_rates
    )

    entries.append(hotel_entry)
    hotel_cost = hotel_entry["converted_minor"]

    # Tour costs
    tour_cost = 0

    for tour in tours:

        if tour["unit"] == "per_person":
            quantity = travelers

        elif tour["unit"] == "per_group":
            quantity = 1

        else:
            raise ValueError("Unknown tour pricing unit.")

        tour_task_ids = task_ids.get("tour_options", {})

        tour_entry = create_cost_entry(
            option_id=tour.get("id"),
            source_agent="tours",
            task_id=tour_task_ids.get(
                tour.get("id"),
                task_ids.get("tours")
            ),
            unit_price_minor=tour["price_minor"],
            unit=tour["unit"],
            quantity=quantity,
            currency=tour["currency"],
            target_currency=target_currency,
            exchange_rates=exchange_rates
        )

        entries.append(tour_entry)
        tour_cost += tour_entry["converted_minor"]

    # Total cost and remaining budget
    total_cost = flight_cost + hotel_cost + tour_cost
    remaining_budget = budget_minor - total_cost

    # Cost ledger
    cost_ledger = {
        "entries": entries,
        "conversion_task_id": task_ids.get("currency"),
        "total_minor": total_cost,
        "budget_minor": budget_minor,
        "remaining_minor": remaining_budget,
        "currency": target_currency
    }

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
        "currency": target_currency,
        "cost_ledger": cost_ledger
    }