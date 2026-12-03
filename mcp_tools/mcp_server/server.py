from mcp.server import MCPServer

from database.queries import (
    search_flights,
    search_hotels,
    search_tours
)
from datetime import date

mcp = MCPServer("travel-tools")

def validate_date(date_string: str):
    try:
        date.fromisoformat(date_string)
    except ValueError:
        raise ValueError(
            f"Invalid date format: {date_string}. Use YYYY-MM-DD"
        )

def validate_date_range(start_date: str, end_date: str):
    start = date.fromisoformat(start_date)
    end = date.fromisoformat(end_date)

    if end <= start:
        raise ValueError("End date must be after start date.")
    
def validate_travelers(travelers: int):
    if travelers <= 0:
        raise ValueError("Travelers must be greater than 0")

def validate_text(value: str, field_name: str):
    """Validate required text fields."""
    if not value or not value.strip():
        raise ValueError(f"{field_name} cannot be empty.")
    
@mcp.tool()
def lookup_category(category: str) -> list[str]:
    """Look up a category in a small fixed catalogue."""
    return {'museum':['art','history'], 'sightseeing':['walking']}.get(category.casefold(), [])

@mcp.tool()
def find_flights(
    origin: str,
    destination: str,
    departure_date: str,
    return_date: str,
    travelers: int
) -> list[dict]:
    """
    Find available return flights for a trip.
    """
    try:
        validate_text(origin, "Origin")
        validate_text(destination, "Destination")
        validate_date(departure_date)
        validate_date(return_date)
        validate_date_range(departure_date, return_date)
        validate_travelers(travelers)

        return search_flights(
            origin,
            destination,
            departure_date,
            return_date,
            travelers
        )

    except ValueError as e:
        raise ValueError(str(e))

    except Exception as e:
        raise RuntimeError(f"Flight search failed: {e}")

@mcp.tool()
def find_hotels(
    destination: str,
    check_in: str,
    check_out: str,
    travelers: int
) -> list[dict]:
    """
    Find available hotels at the destination.
    """
    try:
        if not destination.strip():
            raise ValueError("Destination cannot be empty")

        validate_text(destination, "Destination")
        validate_date(check_in)
        validate_date(check_out)
        validate_date_range(check_in, check_out)
        validate_travelers(travelers)

        return search_hotels(
            destination,
            check_in,
            check_out,
            travelers
        )
    except ValueError as e:
        raise ValueError(str(e))

    except Exception as e:
        raise RuntimeError(f"Hotel search failed: {e}")


@mcp.tool()
def find_activities(
    destination: str,
    start_date: str,
    end_date: str,
    travelers: int,
    category: str | None = None
) -> list[dict]:
    """
    Find available activities and tours.
    """
    try:
        validate_text(destination, "Destination")
        validate_date(start_date)
        validate_date(end_date)
        validate_date_range(start_date, end_date)
        validate_travelers(travelers)

        return search_tours(
            destination,
            start_date,
            end_date,
            travelers,
            category
        )

    except ValueError as e:
        raise ValueError(str(e))

    except Exception as e:
        raise RuntimeError(f"Activity search failed: {e}")


if __name__ == "__main__":
    mcp.run()