
import asyncio
import json
import os
import sys
from pathlib import Path
from dotenv import load_dotenv
from mcp import Client, StdioServerParameters

load_dotenv()

project_root = Path(__file__).resolve().parents[2]

server = StdioServerParameters(
    command=sys.executable,
    args=[
        "-m",
        "mcp_tools.mcp_server.mcp_server"
    ],
    env={
        **os.environ,
        "PYTHONPATH": str(project_root)
    }
)

async def call_mcp_tool(
    tool_name: str,
    arguments: dict
) -> str:

    async with Client(server) as client:

        result = await client.call_tool(
            tool_name,
            arguments
        )

        if getattr(result, "isError", False):
            raise RuntimeError(
                f"MCP tool execution failed: {result}"
            )

        content = getattr(result, "content", [])

        text_results = [
            item.text
            for item in content
            if hasattr(item, "text")
        ]

        if text_results:
            return "\n".join(text_results)

        structured = getattr(
            result,
            "structuredContent",
            None
        )

        if structured:
            return json.dumps(
                structured,
                indent=2,
                default=str
            )

        return str(result)

def find_activities(
    destination: str,
    start_date: str,
    end_date: str,
    travelers: int,
    category: str | None = None
):
     
     return asyncio.run(
        call_mcp_tool(
            "find_activities",
            {
                "destination": destination,
                "start_date": start_date,
                "end_date": end_date,
                "travelers": travelers,
                "category": category
            }
        )
    )

class TourAgent:

    def invoke(self, query: str) -> str:
        """
        Receives a JSON string from the shared A2A executor
        and searches for matching activities.
        """

        try:
            arguments = json.loads(query)

            if not isinstance(arguments, dict):
                raise ValueError("Request must be a JSON object.")

            required_fields = [
                "destination",
                "start_date",
                "end_date",
                "travelers"
            ]

            for field in required_fields:
                if field not in arguments:
                    raise ValueError(f"Missing required field: {field}")

            return find_activities(
                destination=arguments["destination"],
                start_date=arguments["start_date"],
                end_date=arguments["end_date"],
                travelers=arguments["travelers"],
                category=arguments.get("category")
            )

        except Exception as e:
            raise RuntimeError(f"Unable to search activities: {e}") from e

if __name__ == "__main__":
    agent = TourAgent()
    response = agent.invoke(
        {
            "destination": "London",
            "start_date": "2027-03-15",
            "end_date": "2027-03-18",
            "travelers": 2,
            "category": "museum"
        },
        "test-session"
    )
    print(response)