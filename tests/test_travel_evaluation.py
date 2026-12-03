"""Outcome and trajectory checks for the seeded travel workflow."""

import json
import os
import re
from datetime import datetime
from decimal import Decimal

import pytest

from agents.concierge import agent_tools
from agents.concierge.travel_workflow import build_travel_plan
from database.queries import (
    get_exchange_rate,
    search_flights,
    search_hotels,
    search_tours,
)


REQUEST = {
    "origin": "Helsinki",
    "destination": "London",
    "departure_date": "2027-03-15",
    "return_date": "2027-03-18",
    "travelers": 2,
    "budget_minor": 150_000,
    "required_nights": 3,
    "preferences": ["museum", "sightseeing"],
}


@pytest.fixture
def trajectory(monkeypatch):
    registry = agent_tools.AGENT_REGISTRY
    names = {agent["url"]: name for name, agent in registry.items()}
    real_discover, real_send = agent_tools.discover, agent_tools.send
    live = os.getenv("TRAVEL_EVALUATION_LIVE") == "1"
    discoveries, calls = [], []

    def discover(url):
        name = names[url]
        discoveries.append(name)
        if live:
            return real_discover(url)
        return {
            "description": name,
            "skills": [{"id": skill} for skill in registry[name]["skills"]],
        }

    async def send(url, message):
        name = names[url]
        request = json.loads(message)
        if live:
            response = await real_send(url, message)
        else:
            if name in {"flight", "hotel"}:
                query, field = {
                    "flight": (search_flights, "flights"),
                    "hotel": (search_hotels, "hotels"),
                }[name]
                records = query(**request)
                payload = {"status": "success", "count": len(records), field: records}
            elif name == "tours":
                payload = search_tours(**request)
            else:
                payload = get_exchange_rate(**request)
            response = {
                "task_id": f"test-{name}",
                "state": "TASK_STATE_COMPLETED",
                "text": str(payload) if name == "currency" else json.dumps(payload),
            }
        calls.append((name, request, response))
        return response

    monkeypatch.setattr(agent_tools, "discover", discover)
    monkeypatch.setattr(agent_tools, "send", send)
    return discoveries, calls


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("budget", "status", "ids", "total"),
    [
        (150_000, "success", ("F1", "H2", {"T1", "T2"}), 101_000),
        (80_000, "success", ("F2", "H2", {"T3", "T4"}), 74_000),
        (10_000, "over_budget", ("F2", "H2", {"T3", "T4"}), 74_000),
    ],
    ids=["standard-budget", "cheaper-revision", "infeasible-budget"],
)
async def test_itinerary_outcome_and_trajectory(trajectory, budget, status, ids, total):
    discoveries, calls = trajectory
    result = await build_travel_plan.ainvoke({**REQUEST, "budget_minor": budget})

    assert result["status"] == status, result
    assert sorted(discoveries) == ["currency", "flight", "hotel", "tours"]
    assert len(calls) == 4
    assert calls[0][0] == "flight"
    assert {call[0] for call in calls[1:3]} == {"hotel", "tours"}
    assert calls[-1][:2] == ("currency", {"source": "GBP", "target": "EUR"})
    assert result["exchange_rates"] == {"GBP_EUR": "1.20"}

    requests = {name: request for name, request, _ in calls}
    assert requests["flight"] == {
        key: REQUEST[key]
        for key in ("origin", "destination", "departure_date", "return_date", "travelers")
    }
    assert requests["hotel"] == {
        "destination": "London", "check_in": "2027-03-15",
        "check_out": "2027-03-18", "travelers": 2,
    }
    assert requests["tours"] == {
        "destination": "London", "start_date": "2027-03-15",
        "end_date": "2027-03-18", "travelers": 2,
    }
    task_ids = {name: response["task_id"] for name, _, response in calls}
    assert all(task_ids.values())
    assert result["task_ids"] == task_ids
    assert result["currency_task_ids"] == {"GBP": task_ids["currency"]}

    if status == "over_budget":
        assert "selected_plan" not in result
        assert result["minimum_cost_minor"] == total
        plan = result["cheapest_plan"]
    else:
        assert result["simulated"] is True
        assert result["bookings_made"] is False
        plan = result["selected_plan"]

    flight, hotel, tours = plan["flight"], plan["hotel"], plan["tours"]
    assert (flight["id"], hotel["id"], {tour["id"] for tour in tours}) == ids
    assert {tour["category"] for tour in tours} == {"museum", "sightseeing"}
    assert flight["seats"] >= 2
    assert hotel["rooms"] >= hotel["rooms_required"] == 1
    assert plan["travel_window"]["nights"] == 3
    assert plan["validation"]["valid"] is True
    timestamps = [flight["out_arrive"]]
    for tour in sorted(tours, key=lambda record: record["start"]):
        assert tour["places"] >= 2
        timestamps.extend((tour["start"], tour["end"]))
    timestamps.append(flight["return_depart"])
    times = list(map(datetime.fromisoformat, timestamps))
    assert all(earlier < later for earlier, later in zip(times, times[1:]))

    costs = plan["costs"]
    ledger = costs["cost_ledger"]
    assert ledger["conversion_task_id"] == task_ids["currency"]
    assert costs["currency"] == "EUR"
    assert costs["total_cost_minor"] == ledger["total_minor"] == total
    assert costs["remaining_budget_minor"] == budget - total
    assert costs["within_budget"] is (status == "success")
    assert len(ledger["entries"]) == 4
    quantities = {flight["id"]: 2, hotel["id"]: 3}
    quantities.update({tour["id"]: 2 if tour["unit"] == "per_person" else 1 for tour in tours})
    for entry in ledger["entries"]:
        assert entry["task_id"] == task_ids[entry["source_agent"]]
        assert entry["quantity"] == quantities[entry["option_id"]]
        assert entry["original_minor"] == entry["unit_price_minor"] * entry["quantity"]
        expected_rate = Decimal("1.20") if entry["currency"] == "GBP" else Decimal(1)
        assert Decimal(entry["rate"]) == expected_rate
        assert entry["converted_minor"] == entry["original_minor"] * expected_rate
    assert sum(entry["converted_minor"] for entry in ledger["entries"]) == total

    if budget < 101_000:
        revision, = result["revisions"]
        assert revision["previous_total_minor"] == 101_000
        assert revision["revised_total_minor"] == total
        assert revision["savings_minor"] == 101_000 - total
        assert revision["within_budget"] is (status == "success")
    else:
        assert result["revisions"] == []


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("changes", "status", "specialists"),
    [
        ({"travelers": 100}, "no_suitable_plan", {"flight"}),
        ({"destination": "Paris"}, "no_suitable_plan", {"flight"}),
        ({"departure_date": "2027-03-14"}, "no_suitable_plan", {"flight"}),
        ({"required_nights": 4}, "no_suitable_plan", {"flight"}),
        ({"min_activities": 5}, "no_suitable_plan", {"flight", "hotel", "tours"}),
        ({"preferences": ["skiing"]}, "no_suitable_plan", {"flight", "hotel", "tours", "currency"}),
        ({"return_date": "2027-03-15"}, "error", set()),
        ({"departure_date": "not-a-date"}, "error", set()),
        ({"travelers": 0}, "error", set()),
        ({"budget_minor": 0}, "error", set()),
        ({"required_nights": 0}, "error", set()),
    ],
    ids=[
        "insufficient-seats", "unknown-route", "unavailable-dates", "wrong-nights",
        "too-few-activities", "unavailable-preference", "reversed-window",
        "invalid-date", "zero-travelers", "zero-budget", "zero-nights",
    ],
)
async def test_unsatisfied_requests_stop_at_expected_stage(trajectory, changes, status, specialists):
    discoveries, calls = trajectory
    result = await build_travel_plan.ainvoke({**REQUEST, **changes})

    assert result["status"] == status, result
    assert "selected_plan" not in result
    assert sorted(discoveries) == sorted(agent_tools.AGENT_REGISTRY if specialists else ())
    assert sorted(name for name, _, _ in calls) == sorted(specialists)


@pytest.mark.asyncio
async def test_concierge_reviews_and_presents_itinerary(trajectory):
    if os.getenv("TRAVEL_EVALUATION_GROQ") != "1":
        pytest.skip("Set TRAVEL_EVALUATION_GROQ=1 to run the hosted-model evaluation.")

    from dotenv import load_dotenv

    load_dotenv()
    if not os.getenv("GROQ_API_KEY"):
        pytest.fail("GROQ_API_KEY is required for the hosted-model evaluation.")
    if os.getenv("TRAVEL_EVALUATION_LIVE") != "1":
        pytest.fail("Start the specialists and set TRAVEL_EVALUATION_LIVE=1.")

    from agents.concierge.concierge_agent import concierge_agent

    result = await concierge_agent.ainvoke(
        {"messages": [{
            "role": "user",
            "content": (
                "Plan a simulated Helsinki to London trip for two adults, "
                "March 15–18, 2027, with three hotel nights, return flights, "
                "a museum visit and sightseeing. Budget: EUR 1500."
            ),
        }]},
        config={"recursion_limit": 300},
    )
    messages = result["messages"]
    tool_calls = [
        call for message in messages for call in getattr(message, "tool_calls", [])
    ]
    assert tool_calls and tool_calls[0]["name"] == "build_travel_plan"
    planning, = [
        message for message in messages
        if getattr(message, "tool_call_id", None) == tool_calls[0]["id"]
    ]
    plan = json.loads(planning.text)
    assert plan["status"] == "success", {
        "request": tool_calls[0]["args"],
        "result": plan,
    }
    assert [call["name"] for call in tool_calls] == ["build_travel_plan", "task"], (
        "Planning succeeded but the Concierge did not follow the expected reviewer trajectory."
    )
    assert tool_calls[-1]["args"]["subagent_type"] == "itinerary_reviewer"
    assert sorted(name for name, _, _ in trajectory[1]) == [
        "currency", "flight", "hotel", "tours",
    ]

    review, = [
        message for message in messages
        if getattr(message, "tool_call_id", None) == tool_calls[-1]["id"]
    ]
    final = messages[-1].text
    verdicts = {"APPROVED", "REVISION_REQUIRED"}
    review_verdicts = {verdict for verdict in verdicts if verdict in review.text}
    assert len(review_verdicts) == 1
    assert {verdict for verdict in verdicts if verdict in final} == review_verdicts
    amounts = final.replace(r"\u202f", "\u202f").replace(r"\u00a0", "\u00a0")
    assert re.search(r"(?<!\d)1(?:[,\s])?010(?!\d)", amounts)
    assert re.search(r"(?<!\d)490(?!\d)", amounts)
    for option_id in ("F1", "H2", "T1", "T2"):
        assert option_id in final
