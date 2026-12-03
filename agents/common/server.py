from starlette.applications import Starlette
from starlette.middleware import Middleware
from starlette.middleware.trustedhost import TrustedHostMiddleware
from starlette.requests import Request
from starlette.responses import PlainTextResponse

from a2a.server.request_handlers import DefaultRequestHandler
from a2a.server.tasks import InMemoryTaskStore
from a2a.server.routes import create_agent_card_routes, create_jsonrpc_routes


class LocalAgentAccess:
    """Keep A2A endpoints available to local native clients only."""

    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] == "http":
            request = Request(scope)
            if (
                request.client is None
                or request.client.host not in {"127.0.0.1", "::1"}
                or "origin" in request.headers
            ):
                await PlainTextResponse("Forbidden", status_code=403)(scope, receive, send)
                return
        await self.app(scope, receive, send)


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

    return Starlette(routes=routes, middleware=[
        Middleware(LocalAgentAccess),
        Middleware(TrustedHostMiddleware, allowed_hosts=["127.0.0.1", "localhost"]),
    ])
