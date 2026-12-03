# Coding Marathon 3 - Build a Travel Concierge

A multi-agent travel planning application built with Deep Agents, A2A, MCP and SQLite. The application coordinates specialist agents to create travel itineraries based on user preferences, availability and budget.

## 1. Design Decisions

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
    U["User"] --> C["Travel Concierge:<br/>Deep Agents<br/>Coordinator"]

    C <--> S["Reviewer:<br/>Internal<br/>Subagent"]

    subgraph A2A["A2A Specialist Agents"]
        F["Flight Agent"]
        H["Hotel Agent"]
        T["Local Tours<br/>Agent"]
        R["Currency Agent"]
    end

    C <--> F
    C <--> H
    C <--> T
    C <--> R

    C <--> D["Direct Python<br/>Tools"]

    F --> M["MCP Server"]
    H --> M
    T --> M

    M <--> DB[("SQLite DB")]
    R <--> DB

    C --> O["Final<br/>Travel<br/>Itinerary"]
    O -.-> U
```

## 2. Technology Stack

- Python 3.12 (project target), with verification also run on Python 3.14
- Deep Agents and LangChain
- Groq
- Agent-to-Agent Protocol (A2A)
- Model Context Protocol (MCP)
- SQLite
- Uvicorn
- Pytest

## 3. Installation

### Create a virtual environment

Create a virtual environment from the project root:

```bash
python3 -m venv .venv
```

Activate it:

**Git Bash (Windows):**
```bash
source .venv/Scripts/activate
```

**Windows PowerShell:**
```bash
.\.venv\Scripts\Activate.ps1
```

**Linux / macOS:**
```bash
source .venv/bin/activate
```

### Install dependencies

With the virtual environment activated:

```bash
python -m pip install -r requirements.txt
```

### Configure environment variables

Create a `.env` file in the project root:

```env
GROQ_API_KEY=your_api_key
```

Keep the .env file private and do not commit your API key.

### Initialize the database

The application uses a shared SQLite database located at
`database/travel.db`. If database/travel.db does not exist, initialize and populate the database by running:

```bash
python -m database.seed_database
```

The seeded records represent simulated flights, hotels, activities,
and currency exchange rates. The specialist agents retrieve this
data through the MCP server or their database access functions.

> No live airline, hotel, or tour-provider inventory is queried.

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

With all four specialist agents running, execute the example below. In
PowerShell, put the Python lines between `@'` and `'@ | python -` on their
own lines in place of the Bash heredoc delimiters.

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

See [Phase 9](#9-demonstration-and-submission) for the expected itinerary and follow-up requests.

## 5. Running Tests

```bash
python3 -m pytest -v
```

## 6. Features and Implementation Status

| Feature | Status | Description |
|---|---|---|
| Travel Concierge | Implemented | Coordinates the travel-planning workflow using Deep Agents. |
| Flight Agent | Implemented | Searches simulated flight records through A2A and MCP. |
| Hotel Agent | Implemented | Searches simulated hotel records through A2A and MCP. |
| Local Tours Agent | Implemented | Searches simulated activities through A2A and MCP. |
| Currency Agent | Implemented | Retrieves supported exchange rates through A2A. |
| Reviewer Subagent | Implemented | Reviews proposed itineraries for missing information, dates and budget issues. |
| Direct Python Tools | Implemented | Handle currency conversion, date validation and cost calculations. |
| Budget Revision | Implemented | Attempts alternative travel options when the initial plan exceeds the budget. |
| Cost Ledger | Implemented | Tracks calculated costs and specialist task IDs. |
| SQLite and MCP Integration | Implemented | Provides simulated travel records to the specialist agents. |

### Limitations and Incomplete Functionality

- All travel inventory and exchange-rate data are simulated.
- Actual flight, hotel and tour bookings are not supported.
- Live availability from external travel providers is not queried.
- Groq API rate limits may interrupt execution.
- The LLM-based Reviewer may produce inconsistent verdicts.
- Monetary calculations and itinerary validation use deterministic Python functions.

## 7. Evaluation

Run the evaluation against the seeded database. If `database/travel.db` is
missing, initialize it first using the command in section 3.

```bash
python3 -m pytest -v tests/test_travel_evaluation.py
```

The default run replaces A2A transport with SQLite-backed responses. It checks
the selected records, dates, capacities, activity schedule, EUR cost ledger,
budget revisions, and the requests and task IDs used by the workflow.
The evaluation covers 14 workflow cases, including the three budget examples,
unavailable options, and requests that should stop before a specialist call.

| Helsinki–London budget | Expected result |
|---|---|
| €1,500 | F1, H2, T1 and T2 cost €1,010, leaving €490. |
| €800 | Revises to F2, H2, T3 and T4 for €740, leaving €60. |
| €100 | No itinerary fits. The cheapest valid combination costs €740. |

For live trajectory evidence, start the four specialists from section 4, set
`TRAVEL_EVALUATION_LIVE=1`, and rerun the evaluation with
`--log-cli-level=INFO`. This sends real A2A requests and checks the task IDs
returned by the specialists against the final cost ledger. The flight, hotel,
and tour specialists query SQLite through MCP.

With the same specialists running and a configured `GROQ_API_KEY`, also set
`TRAVEL_EVALUATION_GROQ=1` to check the natural-language Concierge response and
its reviewer delegation. In PowerShell, set these flags with
`$env:TRAVEL_EVALUATION_LIVE = "1"` and
`$env:TRAVEL_EVALUATION_GROQ = "1"`.

The live regression run on Windows with Python 3.14 passed all 15 evaluation
cases, including the hosted Groq test. The hosted test checks that planning
succeeds before checking reviewer delegation and the final verdict and costs.

## 8. Security and Reliability

The Concierge exposes the travel planner and the itinerary reviewer. It
blocks other tools at execution, including filesystem tools and delegation
to the general-purpose subagent. The reviewer has no callable tools.
Both prompts treat retrieved travel records as data.

The A2A specialists accept native loopback requests with a local Host
header. The Concierge uses registered endpoints and checks advertised
interfaces. The local services assume other processes on the same machine
are trusted. Keep them on loopback.

Queries bind user values as SQLite parameters and use a read-only database
connection. MCP subprocesses receive the project path without copying the
parent environment. Keep the Groq key in the ignored `.env` file.

Specialist failures return a generic message, and the planner stops if a
required specialist fails. The A2A client has discovery and task timeouts.
Groq requests have a 30-second per-request timeout and bounded retries.

```bash
python3 -m pytest -v tests/test_travel_security.py
```

We derived ten security tests from the Phase 8 requirements.
The local suite covers tool restrictions, endpoint access, parameterized
lookup, MCP environment isolation, and safe timeout and connection errors.
On Windows with Python 3.14, all 10 security cases passed and the full local
suite reported 67 passes and one opt-in Groq test skipped.

## 9. Demonstration and Submission

Follow [installation](#3-installation) and [run the Concierge](#4-running-the-application)
with the supplied Helsinki–London request. It covers two adults traveling
15–18 March 2027, three hotel nights, a museum visit and sightseeing, with a
€1,500 budget.

### Verified itinerary

All times are local to the city shown. The Currency Agent supplies the simulated
rate of £1 = €1.20.

| Option | Schedule | Calculation | EUR |
|---|---|---|---:|
| Return flight F1 | 15 Mar, Helsinki 08:00 → London 09:10. 18 Mar, London 18:00 → Helsinki 23:00. | 2 × €220 return fare | €440 |
| Hotel H2 | 15–18 Mar, one room for two adults | 3 × £100 × 1.20 | €360 |
| Museum tour T1 | 16 Mar, 10:00–12:00 | 2 × £50 × 1.20 | €120 |
| Sightseeing walk T2 | 17 Mar, 14:00–16:00 | £75 per group × 1.20 | €90 |
| **Total** | | | **€1,010** |
| **Remaining budget** | | €1,500 − €1,010 | **€490** |

The itinerary uses simulated inventory and excludes meals, local transport and insurance.

### Show the agent calls and budget revision

1. In the [live evaluation](#7-evaluation), enable INFO logs and find the
   `agent_discovered` and `agent_call_completed` entries. Match the four
   returned specialist task IDs with the itinerary's cost ledger, including
   the currency conversion task ID. Task IDs are generated on each run.
2. In the Concierge output, show the successful `build_travel_plan` result,
   the `task` delegation to `itinerary_reviewer`, and the verdict reported
   in the final answer.
3. Rerun the same request at €800. The planner revises the initial €1,010
   itinerary to €740 using F2, H2, T3 and T4. At €100, it reports that no
   valid itinerary fits and gives €740 as the cheapest valid combination.

### Execution Evidence

The following screenshots were captured during an actual execution
of the Travel Concierge using the Helsinki–London travel request
with a €1,500 budget.

#### Agent Discovery

All four specialist agents were successfully discovered along with
their advertised skills.

![Agent Discovery](assets/agent_discovery.png)

#### Completed Agent Calls and Specialist Task IDs

All four specialist agents successfully completed their A2A requests
and returned unique task IDs.

![Completed Agent Calls](assets/agent_calls.png)

#### Travel Plan Result

The `build_travel_plan` tool successfully validated the itinerary
with a total cost of €1,010 and a remaining budget of €490.
The result includes the cost ledger, exchange rates and specialist
task IDs.

![Travel Plan Result](assets/travel_plan_result.png)

#### Reviewer Delegation

The Concierge delegated the generated itinerary to the internal
`itinerary_reviewer` subagent for validation.

![Reviewer Delegation](assets/reviewer_delegation.png)

#### Reviewer Verdict

The Reviewer returned an `APPROVED` verdict, confirming that the
itinerary satisfied the travel requirements, schedule constraints
and budget.

![Reviewer Verdict](assets/reviewer_verdict.png)

The [architecture and design decisions](#1-design-decisions) explain why A2A
connects the specialists, MCP retrieves travel data, and Python validates
schedules and costs. The [evaluation](#7-evaluation) and
[security results](#8-security-and-reliability) record the verification runs.