import asyncio

from hostel_concierge.agents.booking_agent import (
    create_booking_agent
)

async def main():

    #Simulate an authenticated guest session.
    guest_id = "GUEST1510"

    agent = await create_booking_agent(guest_id = guest_id )

    response = await agent.ainvoke(
        {
            "messages" : [
                {
                    "role": "user",
                    "content" : "Can you check my booking?"
                }
            ]
        }
    )
    print("\nBooking Agent Response : ")
    print(response["messages"][-1].content)

if __name__ == "__main__":
    asyncio.run(main())