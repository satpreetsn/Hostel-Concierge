
import asyncio

from hostel_concierge.agents.kitchen_agent import (
    create_kitchen_agent,
)


async def main():
    guest_id = "GUEST001"

    agent = await create_kitchen_agent(guest_id)

    test_requests = [
        "I would like to order one ITEM001.",
        "I would like to order one Paneer Wrap.",
        "Please order two Masala Dosa.",
        "I want one Fresh Juice.",
        "I would like to order one Pizza.",
    ]

    for request in test_requests:
        print("\n" + "=" * 60)
        print("Guest:", request)

        response = await agent.ainvoke(
            {
                "messages": [
                    {
                        "role": "user",
                        "content": request,
                    }
                ]
            }
        )

        print("Kitchen Agent:")
        print(response["messages"][-1].content)


if __name__ == "__main__":
    asyncio.run(main())
