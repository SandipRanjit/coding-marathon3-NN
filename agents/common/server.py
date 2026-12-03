import uvicorn

from starlette.applications import Starlette

from a2a.server.request_handlers import DefaultRequestHandler
from a2a.server.tasks import InMemoryTaskStore
from a2a.server.routes import create_agent_card_routes, create_jsonrpc_routes


def create_agent_app(agent_card, agent_executor):
    # Connect the executor to A2A
    request_handler = DefaultRequestHandler(
    agent_executor=agent_executor,
    task_store=InMemoryTaskStore(),
    agent_card=agent_card,
    )

     # Create HTTP routes
    routes = []

    routes.extend(create_agent_card_routes(agent_card))

    routes.extend(
        create_jsonrpc_routes(
            request_handler,
            "/"
        )
    )

    return Starlette(routes=routes)