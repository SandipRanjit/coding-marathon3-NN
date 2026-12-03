import asyncio
import logging

from datetime import date

from langchain.tools import tool

from agents.concierge.agent_tools import (
    discover_agents,
    search_flight_options,
    search_hotel_options,
    search_tour_options,
    retrieve_exchange_rate
)

from agents.concierge.planning_tools import (
    derive_travel_window,
    select_travel_plan
)


logger = logging.getLogger(__name__)


@tool
async def build_travel_plan(
    origin: str,
    destination: str,
    departure_date: str,
    return_date: str,
    travelers: int,
    budget_minor: int,
    required_nights: int,
    preferences: list[str],
    min_activities: int = 2
) -> dict:
    """Build and validate a simulated travel itinerary.

    Use full city names, YYYY-MM-DD dates and EUR minor units
    for the budget. For example, 1500 EUR is 150000 minor units.

    Discovers specialist agents, retrieves available options,
    validates schedules, calculates costs and revises over-budget plans.
    """

    try:
        departure = date.fromisoformat(departure_date)
        returning = date.fromisoformat(return_date)

        if returning <= departure:
            raise ValueError("Return date must be after departure.")

        if travelers <= 0:
            raise ValueError("Travelers must be positive.")

        if budget_minor <= 0:
            raise ValueError("Budget must be positive.")

        if required_nights <= 0:
            raise ValueError("Accommodation nights must be positive.")

        if min_activities < 2:
            raise ValueError("At least two activities are required.")
    except ValueError:
        return {
            "status": "error",
            "stage": "validation",
            "error": "Check the travel dates, party size, budget, nights and activity count."
        }

    try:
        # Discover all specialists
        discovery = await discover_agents.ainvoke({})

        for agent in discovery["agents"]:
            if agent.get("status") == "error":
                return {
                    "status": "error",
                    "stage": "discovery",
                    "details": agent
                }

        logger.info("All specialist agents discovered.")

        # Search flights
        flight_response = await search_flight_options.ainvoke({
            "origin": origin,
            "destination": destination,
            "departure_date": departure_date,
            "return_date": return_date,
            "travelers": travelers
        })

        if flight_response.get("status") == "error":
            return flight_response

        flights = flight_response["result"]["flights"]

        if not flights:
            return {
                "status": "no_suitable_plan",
                "reason": "No matching flights found."
            }

        # Derive accommodation and activity dates
        valid_flights = []

        for flight in flights:

            try:
                window = derive_travel_window(flight)

                if window["nights"] == required_nights:
                    valid_flights.append(flight)

            except ValueError:
                continue

        if not valid_flights:
            return {
                "status": "no_suitable_plan",
                "reason": "No flights match the required nights."
            }

        flights = valid_flights

        window = derive_travel_window(flights[0])

        check_in = window["check_in"]
        check_out = window["check_out"]
        destination = window["destination"]

        # Search hotels and activities concurrently
        hotel_response, tour_response = await asyncio.gather(
            search_hotel_options.ainvoke({
                "destination": destination,
                "check_in": check_in,
                "check_out": check_out,
                "travelers": travelers
            }),

            search_tour_options.ainvoke({
                "destination": destination,
                "start_date": check_in,
                "end_date": check_out,
                "travelers": travelers
            })
        )

        for response in [hotel_response, tour_response]:
            if response.get("status") == "error":
                return response

        hotels = hotel_response["result"]["hotels"]
        tours = tour_response["result"]["tours"]

        if not hotels:
            return {
                "status": "no_suitable_plan",
                "reason": "No available hotels found."
            }

        if len(tours) < min_activities:
            return {
                "status": "no_suitable_plan",
                "reason": "Insufficient available activities."
            }

        # Identify currencies requiring conversion
        currencies = {
            record["currency"].upper()
            for record in flights + hotels + tours
        }

        foreign_currencies = sorted(currencies - {"EUR"})

        exchange_rates = {}
        currency_task_ids = {}

        # Retrieve exchange rates from the Currency Agent
        for currency in foreign_currencies:

            response = await retrieve_exchange_rate.ainvoke({
                "source": currency,
                "target": "EUR"
            })

            if response.get("status") == "error":
                return response

            exchange_rates[f"{currency}_EUR"] = (
                response["result"]["exchange_rate"]
            )

            currency_task_ids[currency] = response["task_id"]

        # Retrieve identity rate when no conversion is required
        if not currency_task_ids:

            response = await retrieve_exchange_rate.ainvoke({
                "source": "EUR",
                "target": "EUR"
            })

            if response.get("status") == "error":
                return response

            currency_task_ids["EUR"] = response["task_id"]

        # Preserve actual specialist task IDs
        task_ids = {
            "flight": flight_response["task_id"],
            "hotel": hotel_response["task_id"],
            "tours": tour_response["task_id"],
            "currency": next(iter(currency_task_ids.values()))
        }

        logger.info(
            "Retrieved flights=%s hotels=%s tours=%s rates=%s",
            len(flights),
            len(hotels),
            len(tours),
            exchange_rates
        )

        # Select, validate and calculate the itinerary
        result = await select_travel_plan.ainvoke({
            "flights": flights,
            "hotels": hotels,
            "tours": tours,
            "travelers": travelers,
            "budget_minor": budget_minor,
            "exchange_rates": exchange_rates,
            "task_ids": task_ids,
            "min_activities": min_activities,
            "preferences": preferences,
            "required_nights": required_nights
        })

        result["task_ids"] = task_ids
        result["currency_task_ids"] = currency_task_ids
        result["exchange_rates"] = exchange_rates

        logger.info(
            "Travel planning completed status=%s",
            result["status"]
        )

        return result

    except Exception as e:

        logger.warning("Travel workflow failed: %s", type(e).__name__)

        return {
            "status": "error",
            "error": "Travel planning failed."
        }
