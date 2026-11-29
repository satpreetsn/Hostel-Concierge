
import asyncio
from hostel_concierge.agents.kitchen_agent import create_kitchen_agent


async def main():
    agent = await create_kitchen_agent("UNKNOWN001")

    response = await agent.ainvoke({
        "messages": [
            {
                "role": "user",
                "content": "Show me all my food orders."
            }
        ]
    })

    print(response["messages"][-1].content)


if __name__ == "__main__":
    asyncio.run(main())
