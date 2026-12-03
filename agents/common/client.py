"""Reusable A2A 1.0 client helpers for specialist agents."""

import asyncio
import json
import urllib.request

import httpx

from agents.concierge.agent_registry import AGENT_REGISTRY

from a2a.client import create_client, ClientConfig
from a2a.helpers import new_text_message
from a2a.types import AgentCard, Role, SendMessageRequest, TaskState
from google.protobuf.json_format import MessageToDict, ParseDict


def validate_endpoint(url: str) -> None:
    """Allow only exact service URLs configured by the application."""
    if url not in {agent["url"] for agent in AGENT_REGISTRY.values()}:
        raise ValueError("Unregistered A2A endpoint.")


class NoRedirectHandler(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise ValueError("A2A discovery redirects are not allowed.")


def discover(url: str) -> dict:
    """Fetch an agent card without redirects and verify its endpoints."""
    validate_endpoint(url)
    card_url = url.rstrip("/") + "/.well-known/agent-card.json"
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), NoRedirectHandler())
    with opener.open(card_url, timeout=10) as response:
        card = json.load(response)

    if not isinstance(card, dict):
        raise ValueError("Agent card must be an object.")
    interfaces = card.get("supportedInterfaces")
    if not isinstance(interfaces, list) or not interfaces:
        raise ValueError("Agent card must advertise service interfaces.")
    for interface in interfaces:
        if not isinstance(interface, dict) or interface.get("url") != url:
            raise ValueError("Advertised endpoint does not match the registered agent.")
    if not any(
        interface.get("protocolVersion") == "1.0"
        and interface.get("protocolBinding") == "JSONRPC"
        for interface in interfaces
    ):
        raise RuntimeError("No A2A 1.0 JSONRPC interface advertised")

    # Validate the card schema before it reaches the SDK transport factory.
    ParseDict(card, AgentCard())
    return card


async def send(
    url: str,
    text: str,
    *,
    show_json: bool = False,
    timeout: int = 180,
) -> dict:
    """Send text to an A2A agent and return its completed task result."""

    validate_endpoint(url)

    async def exchange():
        card = ParseDict(await asyncio.to_thread(discover, url), AgentCard())
        http_client = httpx.AsyncClient(
            follow_redirects=False, timeout=timeout, trust_env=False
        )
        client = None
        try:
            client = await create_client(
                agent=card,
                client_config=ClientConfig(
                    streaming=False,
                    httpx_client=http_client,
                    supported_protocol_bindings=["JSONRPC"],
                ),
            )
            request = SendMessageRequest(
                message=new_text_message(
                    text=text,
                    role=Role.ROLE_USER,
                )
            )

            if show_json:
                print(
                    "REQUEST:",
                    json.dumps(
                        MessageToDict(request),
                        indent=2,
                        ensure_ascii=False,
                    ),
                )

            final = None

            async for chunk in client.send_message(request):
                if show_json:
                    print(
                        "RESPONSE:",
                        json.dumps(
                            MessageToDict(chunk),
                            indent=2,
                            ensure_ascii=False,
                        ),
                    )

                if chunk.HasField("task"):
                    final = chunk.task

            if final is None:
                raise RuntimeError("Expected a task response from agent")

            state = TaskState.Name(final.status.state)

            if final.status.state != TaskState.TASK_STATE_COMPLETED:
                raise RuntimeError(f"Task {final.id}: {state}")

            answer = "\n".join(
                part.text
                for artifact in final.artifacts
                for part in artifact.parts
                if part.text
            )

            if not answer.strip():
                raise RuntimeError("Completed task has no text artifact")

            return {
                "task_id": final.id,
                "context_id": final.context_id,
                "state": state,
                "text": answer,
            }

        finally:
            try:
                if client is not None:
                    await client.close()
            finally:
                await http_client.aclose()

    return await asyncio.wait_for(exchange(), timeout=timeout)
