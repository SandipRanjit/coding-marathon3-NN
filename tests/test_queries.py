import sqlite3
import pytest

from contextlib import closing
from decimal import Decimal

from database.connection import get_read_only_connection

from database.queries import (
    search_flights,
    search_hotels,
    search_tours,
    get_exchange_rate
)


START = "2027-03-15"
END = "2027-03-18"


# -------------------------
# Flight tests
# -------------------------

def test_search_flights():
    result = search_flights(
        "Helsinki", "London", START, END, 2
    )

    assert [f["id"] for f in result] == ["F2", "F1"]


def test_flights_insufficient_seats():
    result = search_flights(
        "Helsinki", "London", START, END, 100
    )

    assert result == []


def test_flights_invalid_destination():
    result = search_flights(
        "Helsinki", "Paris", START, END, 2
    )

    assert result == []


def test_flights_invalid_dates():
    with pytest.raises(ValueError):
        search_flights(
            "Helsinki", "London", END, START, 2
        )


def test_flights_invalid_travelers():
    with pytest.raises(ValueError):
        search_flights(
            "Helsinki", "London", START, END, 0
        )


# -------------------------
# Hotel tests
# -------------------------

def test_search_hotels():
    result = search_hotels(
        "London", START, END, 2
    )

    assert [h["id"] for h in result] == ["H2", "H1", "H4"]
    assert all(h["rooms_required"] == 1 for h in result)


def test_hotel_multiple_rooms():
    result = search_hotels(
        "London", START, END, 5
    )

    assert [h["id"] for h in result] == ["H2", "H1"]
    assert all(h["rooms_required"] == 3 for h in result)


def test_hotels_unavailable_dates():
    result = search_hotels(
        "London", "2027-04-01", "2027-04-05", 2
    )

    assert result == []


def test_hotels_invalid_dates():
    with pytest.raises(ValueError):
        search_hotels("London", START, START, 2)


def test_hotels_invalid_travelers():
    with pytest.raises(ValueError):
        search_hotels("London", START, END, -1)


# -------------------------
# Tour tests
# -------------------------

def test_search_tours():
    result = search_tours(
        "London", START, END, 2
    )

    assert [t["id"] for t in result] == [
        "T1", "T3", "T4", "T2"
    ]


def test_tours_category_filter():
    result = search_tours(
        "London", START, END, 2, "museum"
    )

    assert [t["id"] for t in result] == ["T1", "T3"]


def test_tours_insufficient_places():
    result = search_tours(
        "London", START, END, 100
    )

    assert result == []


def test_tours_invalid_dates():
    with pytest.raises(ValueError):
        search_tours("London", END, START, 2)


def test_tours_invalid_travelers():
    with pytest.raises(ValueError):
        search_tours("London", START, END, 0)


# -------------------------
# Exchange rate tests
# -------------------------

def test_exchange_rate():
    assert get_exchange_rate(
        "GBP", "EUR"
    ) == Decimal("1.20")


def test_same_currency():
    assert get_exchange_rate(
        "EUR", "EUR"
    ) == Decimal("1.0")


def test_invalid_currency():
    with pytest.raises(ValueError):
        get_exchange_rate("XXX", "EUR")


# -------------------------
# Database security tests
# -------------------------

def test_read_only_connection():
    with closing(get_read_only_connection()) as conn:
        with pytest.raises(sqlite3.OperationalError):
            conn.execute(
                "DELETE FROM flights WHERE 1 = 0"
            )


def test_sql_injection():
    result = search_flights(
        "' OR 1=1 --", "London", START, END, 2
    )

    assert result == []