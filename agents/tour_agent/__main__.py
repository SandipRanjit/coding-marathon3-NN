from a2a.types import (
    AgentCard,
    AgentCapabilities,
    AgentInterface,
    AgentSkill
)
from tour_agent import TourAgent
from common.executor import SharedAgentExecutor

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
    version="3.0.0",
    supported_interfaces=[
        AgentInterface(
            protocol_binding="JSONRPC",
            protocol_version="3.0",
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