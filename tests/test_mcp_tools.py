import pytest
import sys
import os

from pathlib import Path
from contextlib import asynccontextmanager

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


@asynccontextmanager
async def get_session():

    project_root = Path(__file__).resolve().parent.parent

    server = StdioServerParameters(
        command=sys.executable,
        args=[
            str(
                project_root
                / "mcp_tools"
                / "mcp_server"
                / "server.py"
            )
        ],
        env={
            **os.environ,
            "PYTHONPATH": str(project_root)
        }
    )

    async with stdio_client(server) as (read, write):

        async with ClientSession(read, write) as session:

            await session.initialize()

            yield session



# -------------------------
# Tool discovery
# -------------------------

@pytest.mark.asyncio
async def test_mcp_tools_exist():

    async with get_session() as session:

        tools = await session.list_tools()

        tool_names = [
            tool.name
            for tool in tools.tools
        ]

        assert "find_flights" in tool_names
        assert "find_hotels" in tool_names
        assert "find_activities" in tool_names



# -------------------------
# Hotels
# -------------------------

@pytest.mark.asyncio
async def test_find_hotels_valid_request():

    async with get_session() as session:

        result = await session.call_tool(
            "find_hotels",
            {
                "destination": "Paris",
                "check_in": "2027-03-15",
                "check_out": "2027-03-18",
                "travelers": 2
            }
        )

        assert result.is_error is False



@pytest.mark.asyncio
async def test_find_hotels_empty_destination():

    async with get_session() as session:

        result = await session.call_tool(
            "find_hotels",
            {
                "destination": "",
                "check_in": "2027-03-15",
                "check_out": "2027-03-18",
                "travelers": 2
            }
        )

        assert result.is_error is True



@pytest.mark.asyncio
async def test_find_hotels_invalid_date():

    async with get_session() as session:

        result = await session.call_tool(
            "find_hotels",
            {
                "destination": "Paris",
                "check_in": "wrong-date",
                "check_out": "2027-03-18",
                "travelers": 2
            }
        )

        assert result.is_error is True



@pytest.mark.asyncio
async def test_find_hotels_invalid_travelers():

    async with get_session() as session:

        result = await session.call_tool(
            "find_hotels",
            {
                "destination": "Paris",
                "check_in": "2027-03-15",
                "check_out": "2027-03-18",
                "travelers": 0
            }
        )

        assert result.is_error is True



# -------------------------
# Flights
# -------------------------

@pytest.mark.asyncio
async def test_find_flights_valid_request():

    async with get_session() as session:

        result = await session.call_tool(
            "find_flights",
            {
                "origin": "HEL",
                "destination": "PAR",
                "departure_date": "2027-03-15",
                "return_date": "2027-03-18",
                "travelers": 2
            }
        )

        assert result.is_error is False



@pytest.mark.asyncio
async def test_find_flights_negative_travelers():

    async with get_session() as session:

        result = await session.call_tool(
            "find_flights",
            {
                "origin": "HEL",
                "destination": "PAR",
                "departure_date": "2027-03-15",
                "return_date": "2027-03-18",
                "travelers": -1
            }
        )

        assert result.is_error is True



# -------------------------
# Activities
# -------------------------

@pytest.mark.asyncio
async def test_find_activities_valid_request():

    async with get_session() as session:

        result = await session.call_tool(
            "find_activities",
            {
                "destination": "Paris",
                "start_date": "2027-03-15",
                "end_date": "2027-03-18",
                "travelers": 2
            }
        )

        assert result.is_error is False



@pytest.mark.asyncio
async def test_find_activities_invalid_dates():

    async with get_session() as session:

        result = await session.call_tool(
            "find_activities",
            {
                "destination": "Paris",
                "start_date": "2027-03-18",
                "end_date": "2027-03-15",
                "travelers": 2
            }
        )

        assert result.is_error is True