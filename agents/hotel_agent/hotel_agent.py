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
PORT = 11002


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
# 3. Hotel Agent Behavior
# ==========================================

async def run_hotel_agent(query: str) -> str:

    # Parse the incoming JSON request
    arguments = json.loads(query)

    if not isinstance(arguments, dict):
        raise ValueError("Request must be a JSON object.")

    required_fields = [
        "destination",
        "check_in",
        "check_out",
        "travelers"
    ]

    for field in required_fields:
        if field not in arguments:
            raise ValueError(f"Missing required field: {field}")

    # Execute MCP tool
    async with Client(mcp_server) as client:

        result = await client.call_tool(
            "find_hotels",
            arguments
        )

        if result.is_error:
            raise RuntimeError(result.model_dump_json())

        hotels = result.structured_content["result"]

        return json.dumps({
            "status": "success",
            "count": len(hotels),
            "hotels": hotels
        })


# ==========================================
# 4. Synchronous Execution Bridge
# ==========================================

def hotel_logic(query: str) -> str:

    return asyncio.run(run_hotel_agent(query))


# ==========================================
# 5. Agent Skill
# ==========================================

skill = AgentSkill(
    id="hotel_search",
    name="Hotel Search",
    description=(
        "Search available hotels using a JSON "
        "request containing destination, check-in date, "
        "check-out date and travelers. "
        "Results include available rooms, room capacity, "
        "required rooms and nightly prices."
    ),
    tags=[
        "travel",
        "hotels",
        "accommodation",
        "availability"
    ],
    examples=[
        json.dumps({
            "destination": "London",
            "check_in": "2027-03-15",
            "check_out": "2027-03-18",
            "travelers": 2
        })
    ]
)


# ==========================================
# 6. Agent Card
# ==========================================

agent_card = AgentCard(
    name="Hotel Agent",
    description=(
        "Deterministic specialist agent that searches "
        "available hotels through an MCP server. "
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
    logic=hotel_logic,
    artifact_name="hotel_result",
    error_message="Hotel search failed."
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