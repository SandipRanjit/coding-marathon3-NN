import asyncio, sys, os
from pathlib import Path
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

async def main():
    project_root = Path(__file__).resolve().parents[2]
    server = StdioServerParameters(command=sys.executable, args=[str(project_root / "mcp_tools" / "mcp_server" / "server.py")],
        env={
            **os.environ,
            "PYTHONPATH": str(project_root)
        })
    async with stdio_client(server) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            print(await session.list_tools())
            result = await session.call_tool("find_hotels",
                {
                    "destination": "London",
                    "check_in": "2027-03-15",
                    "check_out": "2027-03-18",
                    "travelers": 2
                })
            print(result)
            if result.isError:
                raise RuntimeError('Tool failed')

if __name__ == '__main__':
    asyncio.run(main())