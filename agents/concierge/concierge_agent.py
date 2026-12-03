from langchain_groq import ChatGroq
from deepagents import create_deep_agent

from agents.reviewer_agent.reviewer import REVIEWER_SUBAGENT
from agents.concierge.agent_tools import discover_agent, call_specialist_agent
from dotenv import load_dotenv

load_dotenv()


CONCIERGE_SYSTEM_PROMPT = """
You are the Travel Concierge, responsible for coordinating travel planning.

Your responsibilities:

1. Understand the user's travel requirements:
   - Origin and destination
   - Departure and return dates
   - Number of travelers
   - Budget
   - Currency preferences
   - Accommodation and activity preferences

2. Coordinate the specialist agents:
   - Flight Agent: Find suitable flights.
   - Hotel Agent: Find suitable accommodation.
   - Currency Agent: Retrieve exchange rates.
   - Local Tours Agent: Find activities and tours.

3. Use the specialist agents' results to prepare a coherent travel itinerary.

4. Delegate the completed proposed itinerary to the itinerary_reviewer
   subagent for review.

5. If the Reviewer identifies problems:
   - Correct the issues using available specialist agents or tools.
   - Submit the corrected itinerary for another review.

6. Present the final itinerary clearly, including:
   - Flights
   - Accommodation
   - Activities
   - Currency information
   - Estimated total cost
   - Any missing information or limitations

Rules:
- Never invent flights, hotels, prices, or activities.
- Respect the user's budget and travel requirements.
- Clearly distinguish confirmed information from estimates.
- Do not claim that a booking has been made.
- Do not present an itinerary as approved unless the Reviewer approves it.
"""

def make_coordinator_model():
    return ChatGroq(
        model="openai/gpt-oss-120b",
        temperature=0,
        max_retries=2,
    )


concierge_agent = create_deep_agent(
    model=make_coordinator_model(),
    name="travel_concierge",
    system_prompt=CONCIERGE_SYSTEM_PROMPT,
    tools=[
        discover_agent,
        call_specialist_agent,
    ],
    subagents=[
        REVIEWER_SUBAGENT
    ],
)
