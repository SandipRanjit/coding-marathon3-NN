from a2a.types import (
    AgentCard,
    AgentCapabilities,
    AgentInterface,
    AgentSkill
)
from agents.tour_agent.tour_agent import TourAgent
from agents.common.executor import SharedAgentExecutor
from agents.common.server import create_agent_app
import uvicorn

tour_agent = TourAgent()

executor = SharedAgentExecutor(
    logic=tour_agent.invoke,
    artifact_name="tour_recommendations",
    error_message="Tour search failed. Please try again."
)

skill = AgentSkill(
    id="find_activities",
    name="Tour and Activities Search",
    description=(
        "Finds tours, sightseeing experiences, "
        "museums and other activities."
    ),
    tags=[
        "tours",
        "activities",
        "sightseeing",
        "museums",
        "travel"
    ],
    examples=[
        "Find sightseeing activities in London.",
        "Find museums in Paris for two travelers.",
        "What walking tours are available in Helsinki?"
    ],
    input_modes=["text/plain"],
    output_modes=["text/plain"]
)

agent_card = AgentCard(
    name="tour_agent",
    description=(
        "Specialist agent for finding tours "
        "and travel activities."
    ),
    version="1.0.0",
    supported_interfaces=[
        AgentInterface(
            protocol_binding="JSONRPC",
            protocol_version="1.0",
            url="http://127.0.0.1:11003/"
        )
    ],
    capabilities=AgentCapabilities(
        streaming=False
    ),
    default_input_modes=["text/plain"],
    default_output_modes=["text/plain"],
    skills=[skill]
)

app = create_agent_app(agent_card, executor)


if __name__ == "__main__":
    uvicorn.run(
        app,
        host="127.0.0.1",
        proxy_headers=False,
        port=11003
    )
