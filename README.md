# Coding Marathon 3 - Build a Travel Concierge

## 1. Design Decisions

Discuss the following questions with your group before you start coding.

| Question | Your decision | Why? |
|---|---|---|
| Which LLM will you use? | Groq hosted models | The models are optimized and execute faster. |
| How will you use Deep Agents for the Travel Concierge and internal subagents? | Concierge will use deepagents and subagents can use ordinary Python function. | We need a main concierge to understand users's request, co-ordinate with the sub-agents and creates final itinerary. |
| What will each agent do? | Find suitable flights, hotels, convert currencies, find tour activities respectively and the internal subagent reviews and reports back to the Concierge. | Because they are planned as such. |
| How will the agents communicate? | Use A2A protocol and Python functions. | A2A protocol is required for subagent communication. |
| How will you use SQLite? | Use one shared SQLite database to store simulated flights, hotels, activities, and currency exchange rates. | A shared database simplifies data management and allows the specialist agents to access consistent travel information. |
| Where will you use direct tools? | Use Python functions for searching and filtering travel data, calculating travel costs, currency conversion, checking budgets, and other deterministic operations. | Direct tools are suitable for predictable operations that do not require LLM reasoning. They are easier to test and help reduce unnecessary LLM calls. |
| Where will you use MCP? | Use an MCP server to expose selected travel search and data-access tools. The application will use an MCP client to connect to the server. | MCP provides a standardized way for agents to access tools and travel information. |
| What will your internal subagent do? | Review the proposed itinerary for incorrect dates, missing requirements, unavailable options, and budget problems. It will report its findings to the Concierge. | A separate review step helps identify problems before the final itinerary is presented to the user. |
| How will you protect your application? | Validate user inputs, use parameterized SQL queries, restrict tool access, protect API keys using environment variables, and handle errors safely. Treat retrieved travel data and external agent responses as untrusted input. | These measures help protect against SQL injection, prompt injection, unauthorized access, and service failures. |
| How will you test your application? | Test the Python functions, SQLite queries, MCP tools, and each A2A agent independently. Then test complete travel requests, including budget constraints, unavailable options, and security scenarios. Evaluate both the final itinerary and the agent's actions. | Component testing helps isolate errors. End-to-end and trajectory testing verify that the application produces correct results using the expected agents and tools. |

### Architecture Diagram

```mermaid
flowchart TB
    U(["`**User**`"]) --> C["Travel Concierge<br>Deep Agents"]
    C --> F["Flight Agent<br>A2A"] & H["Hotel Agent<br>A2A"] & R["Currency Agent<br>A2A"] & T["Local Tours Agent<br>A2A"] & S["Internal Review Subagent"] & D["Direct Python Tools"]
    F --> M["MCP Server"] & C
    H --> M & C
    R --> M & C
    T --> M & C
    M --> DB[("SQLite Database")]
    D --> DB
    S --> C
```