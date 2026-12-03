import asyncio
import json
import os
import sys
import uvicorn

from pathlib import Path
from mcp import Client, StdioServerParameters

from a2a.types import (
    AgentCard,
    AgentSkill,
    AgentCapabilities,
    AgentInterface
)

from agents.common.executor import SharedAgentExecutor
from agents.common.server import create_agent_app


# ==========================================
# 1. Configuration
# ==========================================

PROJECT_ROOT = Path(__file__).resolve().parents[2]

HOST = "127.0.0.1"
PORT = 11001


# ==========================================
# 2. MCP Server Configuration
# ==========================================

mcp_server = StdioServerParameters(
    command=sys.executable,
    args=[
        "-m",
        "mcp_tools.mcp_server.mcp_server"
    ],
    env={
        **os.environ,
        "PYTHONPATH": str(PROJECT_ROOT)
    }
)


# ==========================================
# 3. Flight Agent Behavior
# ==========================================

async def run_flight_agent(query: str) -> str:

    # Parse the incoming JSON request
    arguments = json.loads(query)

    if not isinstance(arguments, dict):
        raise ValueError("Request must be a JSON object.")

    required_fields = [
        "origin",
        "destination",
        "departure_date",
        "return_date",
        "travelers"
    ]

    for field in required_fields:
        if field not in arguments:
            raise ValueError(f"Missing required field: {field}")

    # Execute MCP tool
    async with Client(mcp_server) as client:

        result = await client.call_tool(
            "find_flights",
            arguments
        )

        if result.is_error:
            raise RuntimeError(result.model_dump_json())

        flights = result.structured_content["result"]

        return json.dumps({
            "status": "success",
            "count": len(flights),
            "flights": flights
        })


# ==========================================
# 4. Synchronous Execution Bridge
# ==========================================

def flight_logic(query: str) -> str:

    return asyncio.run(run_flight_agent(query))


# ==========================================
# 5. Agent Skill
# ==========================================

skill = AgentSkill(
    id="flight_search",
    name="Flight Search",
    description=(
        "Search available return flights using a JSON "
        "request containing origin, destination, "
        "departure_date, return_date and travelers."
    ),
    tags=[
        "travel",
        "flights",
        "availability"
    ],
    examples=[
        json.dumps({
            "origin": "Helsinki",
            "destination": "London",
            "departure_date": "2027-03-15",
            "return_date": "2027-03-18",
            "travelers": 2
        })
    ]
)


# ==========================================
# 6. Agent Card
# ==========================================

agent_card = AgentCard(
    name="Flight Agent",
    description=(
        "Deterministic specialist agent that searches "
        "available flights through an MCP server. "
        "Accepts JSON requests and returns JSON results."
    ),
    version="1.0.0",
    default_input_modes=["text/plain"],
    default_output_modes=["text/plain"],
    capabilities=AgentCapabilities(
        streaming=False
    ),
    supported_interfaces=[
        AgentInterface(
            protocol_binding="JSONRPC",
            protocol_version="1.0",
            url=f"http://{HOST}:{PORT}/"
        )
    ],
    skills=[skill]
)


# ==========================================
# 7. Shared Executor
# ==========================================

executor = SharedAgentExecutor(
    logic=flight_logic,
    artifact_name="flight_result",
    error_message="Flight search failed."
)


# ==========================================
# 8. Server Startup
# ==========================================

app = create_agent_app(
    agent_card,
    executor
)


if __name__ == "__main__":

    uvicorn.run(
        app,
        host=HOST,
        port=PORT
    )