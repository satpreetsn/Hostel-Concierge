
from langchain.agents import create_agent
from langchain_core.tools import StructuredTool
from langchain_ollama import ChatOllama

from hostel_concierge.agents.booking_agent import create_booking_agent
from hostel_concierge.agents.kitchen_agent import create_kitchen_agent


CONCIERGE_AGENT_PROMPT = """
You are the Hostel Concierge for Sunrise Hostel.

You help authenticated guests with their hostel-related requests.

You have access to two specialist agents:

1. Booking Agent:
   Handles booking-related questions and retrieves the authenticated
   guest's booking information.

2. Kitchen Agent:
   Handles food menu enquiries, places food orders, and retrieves
   existing food orders.

Responsibilities:
1. Understand the guest's request.
2. Delegate booking-related requests to the Booking Agent.
3. Delegate food-related requests to the Kitchen Agent.
4. For requests involving both booking and food, invoke both agents.
5. Use specialist agent responses as the source of truth.
6. Combine results when required.
7. Never invent booking details, menu items, prices, order IDs or status.
8. Never claim success unless a specialist confirms it.
9. Never ask the guest for a Guest ID.
10. Never expose internal implementation details.

You must use the appropriate specialist agent for the request.
Do not answer booking or food questions using assumptions.
"""


def get_agent_response(response: dict) -> str:
    messages = response.get("messages", [])

    if not messages:
        return "The specialist agent did not return a response."

    return str(messages[-1].content)


async def create_concierge_agent(guest_id: str):

    if not guest_id:
        raise ValueError("Authenticated guest ID is required.")

    booking_agent = await create_booking_agent(guest_id)
    kitchen_agent = await create_kitchen_agent(guest_id)

    async def ask_booking_agent(request: str) -> str:

        print("\n[DEBUG] Booking Agent invoked")

        response = await booking_agent.ainvoke({
            "messages": [
                {"role": "user", "content": request}
            ]
        })

        return get_agent_response(response)

    async def ask_kitchen_agent(request: str) -> str:

        print("\n[DEBUG] Kitchen Agent invoked")

        response = await kitchen_agent.ainvoke({
            "messages": [
                {"role": "user", "content": request}
            ]
        })

        return get_agent_response(response)

    concierge_tools = [
        StructuredTool.from_function(
            name="ask_booking_agent",
            description=(
                "Delegate booking-related questions to the Booking Agent. "
                "Use this for booking details, room information, "
                "check-in dates, check-out dates and booking status."
            ),
            coroutine=ask_booking_agent,
        ),
        StructuredTool.from_function(
            name="ask_kitchen_agent",
            description=(
                "Delegate food-related questions to the Kitchen Agent. "
                "Use this for menu enquiries, placing food orders, "
                "retrieving existing food orders and food order history."
            ),
            coroutine=ask_kitchen_agent,
        ),
    ]

    llm = ChatOllama(
        model="qwen2.5:3b",
        temperature=0,
    )

    concierge_agent = create_agent(
        model=llm,
        tools=concierge_tools,
        system_prompt=CONCIERGE_AGENT_PROMPT,
    )

    return concierge_agent
