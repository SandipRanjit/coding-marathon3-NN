from contextlib import closing
from datetime import date
from decimal import Decimal

from database.connection import get_read_only_connection


def search_flights(
    origin: str,
    destination: str,
    departure_date: str,
    return_date: str,
    travelers: int
) -> list[dict]:

    # Validate travel dates and traveler count
    departure = date.fromisoformat(departure_date)
    returning = date.fromisoformat(return_date)

    if returning <= departure:
        raise ValueError("Return date must be after departure date.")

    if travelers <= 0:
        raise ValueError("Number of travelers must be positive.")

    query = """
        SELECT *
        FROM flights
        WHERE origin = ? COLLATE NOCASE
          AND destination = ? COLLATE NOCASE
          AND substr(out_depart, 1, 10) = ?
          AND substr(return_depart, 1, 10) = ?
          AND seats >= ?
        ORDER BY fare_minor ASC
    """

    with closing(get_read_only_connection()) as conn:

        rows = conn.execute(
            query,
            (
                origin,
                destination,
                departure_date,
                return_date,
                travelers
            )
        ).fetchall()

        return [dict(row) for row in rows]

def search_hotels(
    destination: str,
    check_in: str,
    check_out: str,
    travelers: int
) -> list[dict]:

    # Validate inputs
    start = date.fromisoformat(check_in)
    end = date.fromisoformat(check_out)

    if end <= start:
        raise ValueError("Check-out must be after check-in.")

    if travelers <= 0:
        raise ValueError("Number of travelers must be positive.")

    query = """
        SELECT *,
            (? + capacity - 1) / capacity AS rooms_required
        FROM hotels
        WHERE destination = ? COLLATE NOCASE
          AND available_from <= ?
          AND available_until >= ?
          AND capacity > 0
          AND rooms >= (? + capacity - 1) / capacity
        ORDER BY nightly_minor ASC
    """

    with closing(get_read_only_connection()) as conn:

        rows = conn.execute(
            query,
            (
                travelers,
                destination,
                check_in,
                check_out,
                travelers
            )
        ).fetchall()

        return [dict(row) for row in rows]

def search_tours(
    destination: str,
    start_date: str,
    end_date: str,
    travelers: int,
    category: str | None = None
) -> list[dict]:

    # Validate inputs
    start = date.fromisoformat(start_date)
    end = date.fromisoformat(end_date)

    if end < start:
        raise ValueError("End date cannot be before start date.")

    if travelers <= 0:
        raise ValueError("Number of travelers must be positive.")

    query = """
        SELECT *
        FROM tours
        WHERE destination = ? COLLATE NOCASE
          AND substr(start, 1, 10) >= ?
          AND substr(end, 1, 10) <= ?
          AND places >= ?
    """

    params = [
        destination,
        start_date,
        end_date,
        travelers
    ]

    # Optional category filter
    if category is not None:
        query += " AND category = ? COLLATE NOCASE"
        params.append(category)

    query += " ORDER BY start ASC"

    with closing(get_read_only_connection()) as conn:

        rows = conn.execute(query, params).fetchall()

        return [dict(row) for row in rows]

def get_exchange_rate(
    source: str,
    target: str
) -> Decimal:

    source = source.upper().strip()
    target = target.upper().strip()

    if source == target:
        return Decimal("1.0")

    query = """
        SELECT rate
        FROM exchange_rates
        WHERE source = ?
          AND target = ?
    """

    with closing(get_read_only_connection()) as conn:

        row = conn.execute(
            query,
            (source, target)
        ).fetchone()

        if row is None:
            raise ValueError(
                f"Exchange rate not found: {source} to {target}"
            )

        return Decimal(row["rate"])

