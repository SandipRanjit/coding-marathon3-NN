from langchain.agents.middleware import AgentMiddleware
from langchain_core.messages import ToolMessage


class TravelToolPolicy(AgentMiddleware):
    """Expose only the tools needed by each travel agent."""

    def __init__(self, *, reviewer_name=None):
        self.reviewer_name = reviewer_name
        self.allowed = {"build_travel_plan", "task"} if reviewer_name else set()

    def _restricted_request(self, request):
        return request.override(tools=[
            tool for tool in request.tools if getattr(tool, "name", None) in self.allowed
        ])

    def _rejection(self, call):
        name = call["name"]
        if name in self.allowed and (
            name != "task" or call["args"].get("subagent_type") == self.reviewer_name
        ):
            return None
        return ToolMessage(
            content="This tool or delegation target is unavailable.",
            tool_call_id=call["id"],
            name=name,
            status="error",
        )

    def wrap_model_call(self, request, handler):
        return handler(self._restricted_request(request))

    async def awrap_model_call(self, request, handler):
        return await handler(self._restricted_request(request))

    def wrap_tool_call(self, request, handler):
        rejection = self._rejection(request.tool_call)
        if rejection is not None:
            return rejection
        return handler(request)

    async def awrap_tool_call(self, request, handler):
        rejection = self._rejection(request.tool_call)
        if rejection is not None:
            return rejection
        return await handler(request)
