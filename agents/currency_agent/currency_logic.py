import json

from database.queries import get_exchange_rate


def currency_logic(query: str):
    """Parse a currency request and return the exchange rate."""
    request = json.loads(query)

    return get_exchange_rate(
        source=request["source"],
        target=request["target"],
    )