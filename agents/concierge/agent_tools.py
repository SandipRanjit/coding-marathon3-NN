"""Tools for discovering and communicating with specialist agents."""

from agents.common.client import discover
from agents.concierge.agent_registry import AGENT_REGISTRY
from typing import Literal
from langchain.tools import tool


@tool
def discover_agent(agent_name: str) -> dict:
    """Discover a registered specialist agent and its advertised skills."""

    if agent_name not in AGENT_REGISTRY:
        raise ValueError(f"Unknown specialist agent: {agent_name}")

    registered_agent = AGENT_REGISTRY[agent_name]

    card = discover(registered_agent["url"])

    advertised_skills = [
        skill["id"]
        for skill in card.get("skills", [])
    ]

    return {
        "name": card["name"],
        "description": card["description"],
        "url": registered_agent["url"],
        "registered_skills": registered_agent["skills"],
        "advertised_skills": advertised_skills,
    }


@tool
async def call_specialist_agent(
    agent_name: str,
    request: dict
) -> dict:
    """Send a structured request to a registered specialist agent."""

    from agents.common.client import send
    import json

    if agent_name not in AGENT_REGISTRY:
        raise ValueError(f"Unknown specialist agent: {agent_name}")

    registered_agent = AGENT_REGISTRY[agent_name]

    result = await send(
        registered_agent["url"],
        json.dumps(request),
    )

    return {
        "agent": agent_name,
        "task_id": result["task_id"],
        "state": result["state"],
        "result": result["text"],
    }