import json
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest
from starlette.applications import Starlette
from starlette.middleware import Middleware
from starlette.responses import PlainTextResponse
from starlette.routing import Route
from starlette.testclient import TestClient

from agents.common.client import validate_endpoint
from agents.common.server import LocalAgentAccess
from agents.concierge import agent_tools
from agents.concierge.tool_policy import TravelToolPolicy
from agents.flight_agent.flight_agent import mcp_server
from database.queries import search_flights


def test_coordinator_only_advertises_travel_tools():
    tools = [SimpleNamespace(name=name) for name in ("build_travel_plan", "task", "read_file")]
    request = SimpleNamespace(tools=tools, override=lambda **changes: changes)
    policy = TravelToolPolicy(reviewer_name="itinerary_reviewer")
    result = policy.wrap_model_call(request, lambda restricted: restricted)
    assert result["tools"] == tools[:2]


@pytest.mark.asyncio
@pytest.mark.parametrize(("reviewer", "tool", "args"), [
    ("itinerary_reviewer", "read_file", {}),
    ("itinerary_reviewer", "task", {"subagent_type": "general-purpose"}),
    (None, "build_travel_plan", {}),
])
async def test_unauthorized_tool_calls_are_blocked(reviewer, tool, args):
    policy = TravelToolPolicy(reviewer_name=reviewer)
    request = SimpleNamespace(tool_call={"name": tool, "args": args, "id": "test-call"})
    handler = AsyncMock()
    result = await policy.awrap_tool_call(request, handler)
    assert result.status == "error"
    assert result.tool_call_id == "test-call"
    handler.assert_not_awaited()


def test_unregistered_endpoint_rejected():
    with pytest.raises(ValueError, match="Unregistered"):
        validate_endpoint("http://127.0.0.1:11999/")


def test_specialists_accept_only_local_native_clients():
    async def card(request):
        return PlainTextResponse("card")

    app = Starlette(routes=[Route("/", card)], middleware=[Middleware(LocalAgentAccess)])
    client = TestClient(app, client=("127.0.0.1", 50000))
    assert client.get("/").status_code == 200
    assert client.get("/", headers={"Origin": "https://example.test"}).status_code == 403
    assert TestClient(app).get("/").status_code == 403


def test_search_treats_punctuation_as_data():
    assert search_flights("Helsinki", "St. John's", "2027-03-15", "2027-03-18", 2) == []
    assert search_flights("Helsinki", "London", "2027-03-15", "2027-03-18", 2)


def test_mcp_child_does_not_receive_groq_key():
    assert set(mcp_server.env) == {"PYTHONPATH"}


@pytest.mark.asyncio
@pytest.mark.parametrize("error", [TimeoutError("internal detail"), ConnectionError("internal detail")])
async def test_specialist_failures_return_safe_errors(monkeypatch, error):
    mocked_send = AsyncMock(side_effect=error)
    monkeypatch.setattr(agent_tools, "send", mocked_send)
    result = await agent_tools.call_specialist("currency", {"source": "GBP", "target": "EUR"})
    assert result == {
        "agent": "currency", "status": "error", "error": "Specialist request failed.",
    }
    assert json.loads(mocked_send.await_args.args[1]) == {"source": "GBP", "target": "EUR"}
