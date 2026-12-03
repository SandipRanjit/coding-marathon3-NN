import asyncio
import sys
from pathlib import Path

from mcp import Client, StdioServerParameters


async def main():
    # Find the project root
    project_root = Path(__file__).resolve().parents[2]

    # Define how the MCP client should start the server
    server = StdioServerParameters(
        command=sys.executable,
        args=[
            "-m",
            "mcp_tools.mcp_server.server"
        ],
        env={
            "PYTHONPATH": str(project_root)
        }
    )

    # Connect to the server
    async with Client(server) as client:

        # List available tools
        tools = await client.list_tools()

        print("Available MCP tools:")
        for tool in tools.tools:
            print(f"- {tool.name}")

        # Test the hotel search tool
        result = await client.call_tool(
            "find_flights",
            {
                "origin": "Helsinki",
                "destination": "London",
                "departure_date": "2027-03-15",
                "return_date": "2027-03-18",
                "travelers": 2
            }
        )

        print("\nFlight search result:")
        print(result)


if __name__ == "__main__":
    asyncio.run(main())