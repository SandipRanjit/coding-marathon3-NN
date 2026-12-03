import uvicorn, argparse, os, logging

from a2a.types import AgentCard, AgentCapabilities, AgentSkill, AgentInterface

from agents.common.server import create_agent_app
from agents.common.executor import SharedAgentExecutor
from agents.currency_agent.currency_logic import currency_logic

def parse_args():
    parser = argparse.ArgumentParser(description="Currency Agent A2A Server")

    parser.add_argument(
        "--host",
        default="127.0.0.1",
    )

    parser.add_argument(
        "--port",
        type=int,
        default=11004,
    )

    return parser.parse_args()

def get_public_url(args):
    return os.getenv(
        "HOST_OVERRIDE",
        f"http://{args.host}:{args.port}/",
    )


def main():
    args = parse_args()
    public_url = get_public_url(args)

    # 1. Advertise the agent's skill
    currency_skill = AgentSkill(
        id="currency_conversion",
        name="Currency Conversion",
        description="Provides exchange rates between supported currencies.",
        tags=["currency", "exchange rate", "conversion"],
        examples=[
            '{"source": "GBP", "target": "EUR"}',
            '{"source": "EUR", "target": "EUR"}',
        ],
    )

    currency_capabilities = AgentCapabilities(
        streaming=False,
    )

    currency_interface = AgentInterface(
        url=public_url,
        protocol_binding="JSONRPC",
        protocol_version="1.0",
    )

    # 2. Define the A2A v1 Agent Card
    currency_agent_card = AgentCard(
        name="Currency Agent",
        description="A specialist agent that provides currency exchange rates.",
        version="1.0.0",
        supported_interfaces=[currency_interface],
        default_input_modes=["text"],
        default_output_modes=["text"],
        capabilities=currency_capabilities,
        skills=[currency_skill],
    )

    # 3. Connect the common executor to A2A
    currency_executor = SharedAgentExecutor(
        logic=currency_logic,
        artifact_name="currency_result",
        error_message="Currency lookup failed.",
    )

    app = create_agent_app(
        agent_card=currency_agent_card,
        agent_executor=currency_executor,
    )

    logging.basicConfig(level=logging.INFO)

    uvicorn.run(
        app,
        host=args.host,
        proxy_headers=False,
        port=args.port,
    )


if __name__ == "__main__":
    main()
