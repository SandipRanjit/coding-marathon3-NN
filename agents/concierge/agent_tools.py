"""Tools for discovering and communicating with specialist agents."""

from agents.common.client import discover
from agents.concierge.agent_registry import AGENT_REGISTRY
from typing import Literal
from langchain.tools import tool


def parse_specialist_result(agent_name: str, raw_result: str):
    """Convert specialist responses into structured Python data."""

    import json

    if agent_name == "currency":
        return {
            "exchange_rate": float(raw_result.strip())
        }

    if agent_name == "tours":
        decoder = json.JSONDecoder()
        results = []
        position = 0

        while position < len(raw_result):
            while (
                position < len(raw_result)
                and raw_result[position].isspace()
            ):
                position += 1

            if position >= len(raw_result):
                break

            item, position = decoder.raw_decode(
                raw_result,
                position
            )

            results.append(item)

        return {"tours": results}

    return json.loads(raw_result)

@tool
def discover_agent(
    agent_name: Literal["flight", "hotel", "currency", "tours"]
) -> dict:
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
    agent_name: Literal["flight", "hotel", "currency", "tours"],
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
        "result": parse_specialist_result(
            agent_name,
            result["text"]
        ),
    }