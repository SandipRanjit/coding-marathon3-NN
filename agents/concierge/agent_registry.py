"""Trusted registry of the Travel Concierge specialist agents."""

AGENT_REGISTRY = {
    "flight": {
        "url": "http://127.0.0.1:11001/",
        "skills": ["flight_search"],
    },
    "hotel": {
        "url": "http://127.0.0.1:11002/",
        "skills": ["hotel_search"],
    },
    "currency": {
        "url": "http://127.0.0.1:11004/",
        "skills": ["currency_conversion"],
    },
    "tours": {
        "url": "http://127.0.0.1:11003/",
        "skills": ["find_activities"],
    },
}