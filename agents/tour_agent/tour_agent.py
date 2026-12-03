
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

    def invoke(self, query: str, sessionId: str) -> str:
        """
        Specialist tour agent.
        Receives structured request
        from the main travel agent.
        """

        try:
            result = find_activities(
                destination=query["destination"],
                start_date=query["start_date"],
                end_date=query["end_date"],
                travelers=query["travelers"],
                category=query.get("category")
            )
            return result

        except Exception as e:
            return (
                f"Unable to search activities: {str(e)}"
            )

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