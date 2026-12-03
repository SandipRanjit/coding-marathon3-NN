# Coding Marathon 3 - Build a Travel Concierge

A multi-agent travel planning application built with Deep Agents, A2A, MCP and SQLite. The application coordinates specialist agents to create travel itineraries based on user preferences, availability and budget.

## 1. Design Decisions

Discuss the following questions with your group before you start coding.

| Question | Your decision | Why? |
|---|---|---|
| Which LLM will you use? | Groq-hosted `openai/gpt-oss-120b`. | Fast inference and tool-calling support. |
| How will you use Deep Agents for the Travel Concierge and internal subagents? | Deep Agents for the Concierge and internal reviewer. | To coordinate specialists and review itineraries. |
| What will each agent do? | Search flights, hotels, activities, provide exchange rates and review itineraries. | Separation of responsibilities. |
| How will the agents communicate? | A2A protocol, Deep Agents task delegation and direct Python function calls. | Standardized communication and efficient processing. |
| How will you use SQLite? | A shared database for simulated travel data. | Simple and consistent data management. |
| Where will you use direct tools? | Cost calculation, schedule validation, option selection and budget revision. | Reliable deterministic operations. |
| Where will you use MCP? | Flight, Hotel and Tours agents use MCP for data retrieval. | Standardized tool integration. |
| What will your internal subagent do? | Review the proposed itinerary and user requirements. | Additional itinerary validation. |
| How will you protect your application? | Input validation, parameterized SQL, restricted endpoints, environment variables and call limits. | Security and reliability. |
| How will you test your application? | Unit tests, specialist agent tests and end-to-end integration tests. | Verify individual components and complete workflows. |

### Architecture

```mermaid
flowchart TB
    U[User] --> C[Travel Concierge - Deep Agents]

    C --> W[Travel Workflow]
    C <--> S[Internal Reviewer]

    W <--> F[Flight Agent - A2A]
    W <--> H[Hotel Agent - A2A]
    W <--> T[Local Tours Agent - A2A]
    W <--> R[Currency Agent - A2A]
    W <--> D[Direct Python Tools]

    F --> M[MCP Server]
    H --> M
    T --> M

    M --> DB[(SQLite Database)]
    R --> DB

    C --> O[Final Itinerary]
```

## 2. Technology Stack

- Python 3.12
- Deep Agents and LangChain
- Groq
- Agent-to-Agent Protocol (A2A)
- Model Context Protocol (MCP)
- SQLite
- Uvicorn
- Pytest

## 3. Installation

### Create a virtual environment

```bash
python3 -m venv .venv
source .venv/bin/activate
```

### Install dependencies

```bash
python3 -m pip install -r requirements.txt
```

### Configure environment variables

Create a `.env` file in the project root:

```env
GROQ_API_KEY=your_api_key
```

### Initialize the database

```bash
python3 -m database.seed_database
```

The database is generated locally using the schema and simulated JSON data provided in the `database/` directory.

## 4. Running the Application

### Start the Specialist Agents

Run each command in a separate terminal from the project root, with the virtual environment activated.

| Agent | Command | Port |
|---|---|---|
| Flight | `python3 -m agents.flight_agent` | 11001 |
| Hotel | `python3 -m agents.hotel_agent` | 11002 |
| Tours | `python3 -m agents.tour_agent` | 11003 |
| Currency | `python3 -m agents.currency_agent` | 11004 |

### Run the Travel Concierge

With all four specialist agents running, execute:

```bash
python3 - <<'PY'
import asyncio
import logging

from agents.concierge.concierge_agent import concierge_agent

logging.basicConfig(level=logging.INFO)

async def main():
    request = """
    Origin: Helsinki
    Destination: London
    Departure: 2027-03-15
    Return: 2027-03-18
    Travelers: 2
    Nights: 3
    Budget: 1500 EUR
    Preferences: museum, sightseeing
    Minimum activities: 2
    """

    result = await concierge_agent.ainvoke(
        {"messages": [{"role": "user", "content": request}]},
        config={"recursion_limit": 300}
    )

    for message in result["messages"]:
        message.pretty_print()

asyncio.run(main())
PY
```

To test automatic budget revision, change the budget to `800 EUR`.

## 5. Running Tests

```bash
python3 -m pytest -v
```

## 6. Features

- A2A specialist agent discovery and communication.
- MCP-based travel data retrieval.
- Flight-dependent accommodation and activity planning.
- Currency conversion and cost calculation.
- Availability and schedule validation.
- Automatic budget revision.
- Cost ledger with A2A task IDs.
- Internal itinerary review.

All travel data is simulated. No actual bookings are made.

**Limitations:** Groq API rate limits may interrupt execution, and LLM reviewer verdicts may be inconsistent. Monetary calculations and itinerary validation are handled by deterministic Python functions.