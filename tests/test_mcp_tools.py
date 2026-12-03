import pytest
import asyncio
import sys
from pathlib import Path

from mcp_tools import ClientSession, StdioServerParameters
from mcp_tools.client.stdio import stdio_client


SERVER_PATH = (
    Path(__file__)
    .resolve()
    .parent
    .parent
    / "mcp_tools"
    / "mcp_server"
    / "server.py"
)


@pytest.fixture
async def mcp_session():
    """
    Start MCP server and create client session.
    """

    server = StdioServerParameters(
        command=sys.executable,
        args=[str(SERVER_PATH)]
    )

    async with stdio_client(server) as (read, write):

        async with ClientSession(read, write) as session:
            await session.initialize()
            yield session

# Tool discovery tests
@pytest.mark.asyncio
async def test_mcp_tools_exist(mcp_session):

    tools = await mcp_session.list_tools()

    tool_names = [
        tool.name
        for tool in tools.tools
    ]

    assert "find_flights" in tool_names
    assert "find_hotels" in tool_names
    assert "find_activities" in tool_names

# Hotel tool tests
@pytest.mark.asyncio
async def test_find_hotels_valid_request(mcp_session):

    result = await mcp_session.call_tool(
        "find_hotels",
        {
            "destination": "Paris",
            "check_in": "2027-03-15",
            "check_out": "2027-03-18",
            "travelers": 2
        }
    )

    assert result.isError is False



@pytest.mark.asyncio
async def test_find_hotels_empty_destination(mcp_session):

    result = await mcp_session.call_tool(
        "find_hotels",
        {
            "destination": "",
            "check_in": "2027-03-15",
            "check_out": "2027-03-18",
            "travelers": 2
        }
    )

    assert result.isError is True

@pytest.mark.asyncio
async def test_find_hotels_invalid_date(mcp_session):

    result = await mcp_session.call_tool(
        "find_hotels",
        {
            "destination": "Paris",
            "check_in": "wrong-date",
            "check_out": "2027-03-18",
            "travelers": 2
        }
    )

    assert result.isError is True

@pytest.mark.asyncio
async def test_find_hotels_invalid_travelers(mcp_session):

    result = await mcp_session.call_tool(
        "find_hotels",
        {
            "destination": "Paris",
            "check_in": "2027-03-15",
            "check_out": "2027-03-18",
            "travelers": 0
        }
    )

    assert result.isError is True

# No result is not an error
@pytest.mark.asyncio
async def test_find_hotels_no_results(mcp_session):

    result = await mcp_session.call_tool(
        "find_hotels",
        {
            "destination": "Atlantis",
            "check_in": "2027-03-15",
            "check_out": "2027-03-18",
            "travelers": 2
        }
    )

    assert result.isError is False

# Flight tool tests
@pytest.mark.asyncio
async def test_find_flights_valid_request(mcp_session):

    result = await mcp_session.call_tool(
        "find_flights",
        {
            "origin": "HEL",
            "destination": "PAR",
            "departure_date": "2027-03-15",
            "return_date": "2027-03-18",
            "travelers": 2
        }
    )

    assert result.isError is False

@pytest.mark.asyncio
async def test_find_flights_negative_travelers(mcp_session):

    result = await mcp_session.call_tool(
        "find_flights",
        {
            "origin": "HEL",
            "destination": "PAR",
            "departure_date": "2027-03-15",
            "return_date": "2027-03-18",
            "travelers": -1
        }
    )

    assert result.isError is True

# Activity tool tests
@pytest.mark.asyncio
async def test_find_activities_valid_request(mcp_session):

    result = await mcp_session.call_tool(
        "find_activities",
        {
            "destination": "Paris",
            "start_date": "2027-03-15",
            "end_date": "2027-03-18",
            "travelers": 2
        }
    )

    assert result.isError is False

@pytest.mark.asyncio
async def test_find_activities_invalid_dates(mcp_session):

    result = await mcp_session.call_tool(
        "find_activities",
        {
            "destination": "Paris",
            "start_date": "2027-03-18",
            "end_date": "2027-03-15",
            "travelers": 2
        }
    )

    assert result.isError is True