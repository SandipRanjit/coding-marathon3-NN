import pytest

from calculator import (
    convert_currency,
    calculate_total_cost
)


START = "2027-03-15"
END = "2027-03-18"


# Simulated travel options

FLIGHT = {
    "id": "F1",
    "fare_minor": 22000,
    "currency": "EUR",
    "unit": "return_per_person"
}

HOTEL = {
    "id": "H1",
    "nightly_minor": 12500,
    "currency": "GBP",
    "rooms_required": 1,
    "unit": "per_room_per_night"
}

TOURS = [
    {
        "id": "T1",
        "price_minor": 5000,
        "currency": "GBP",
        "unit": "per_person"
    },
    {
        "id": "T2",
        "price_minor": 7500,
        "currency": "GBP",
        "unit": "per_group"
    }
]


# -------------------------
# Currency conversion tests
# -------------------------

def test_convert_currency():
    assert convert_currency(
        12500, "GBP", "EUR"
    ) == 15000


def test_convert_same_currency():
    assert convert_currency(
        22000, "EUR", "EUR"
    ) == 22000


def test_convert_zero_amount():
    assert convert_currency(
        0, "GBP", "EUR"
    ) == 0


def test_convert_rounding():
    assert convert_currency(
        3, "GBP", "EUR"
    ) == 4


def test_convert_negative_amount():
    with pytest.raises(ValueError):
        convert_currency(-100, "GBP", "EUR")


def test_convert_unsupported_currency():
    with pytest.raises(ValueError):
        convert_currency(1000, "XXX", "EUR")


# -------------------------
# Travel cost tests
# -------------------------

def test_calculate_total_cost():

    result = calculate_total_cost(
        FLIGHT, HOTEL, TOURS,
        2, START, END, 150000
    )

    assert result["travelers"] == 2
    assert result["nights"] == 3
    assert result["rooms"] == 1

    assert result["flight_cost_minor"] == 44000
    assert result["hotel_cost_minor"] == 45000
    assert result["tour_cost_minor"] == 21000

    assert result["total_cost_minor"] == 110000
    assert result["remaining_budget_minor"] == 40000
    assert result["within_budget"] is True


def test_over_budget():

    result = calculate_total_cost(
        FLIGHT, HOTEL, TOURS,
        2, START, END, 100000
    )

    assert result["total_cost_minor"] == 110000
    assert result["remaining_budget_minor"] == -10000
    assert result["within_budget"] is False


def test_exact_budget():

    result = calculate_total_cost(
        FLIGHT, HOTEL, TOURS,
        2, START, END, 110000
    )

    assert result["remaining_budget_minor"] == 0
    assert result["within_budget"] is True


def test_without_tours():

    result = calculate_total_cost(
        FLIGHT, HOTEL, [],
        2, START, END, 150000
    )

    assert result["tour_cost_minor"] == 0
    assert result["total_cost_minor"] == 89000


def test_invalid_travelers():
    with pytest.raises(ValueError):
        calculate_total_cost(
            FLIGHT, HOTEL, TOURS,
            0, START, END, 150000
        )


def test_invalid_dates():
    with pytest.raises(ValueError):
        calculate_total_cost(
            FLIGHT, HOTEL, TOURS,
            2, END, START, 150000
        )


def test_negative_budget():
    with pytest.raises(ValueError):
        calculate_total_cost(
            FLIGHT, HOTEL, TOURS,
            2, START, END, -1000
        )


def test_invalid_pricing_unit():

    invalid_tours = [
        {
            "price_minor": 5000,
            "currency": "GBP",
            "unit": "unknown"
        }
    ]

    with pytest.raises(ValueError):
        calculate_total_cost(
            FLIGHT, HOTEL, invalid_tours,
            2, START, END, 150000
        )