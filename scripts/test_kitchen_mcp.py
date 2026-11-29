
import asyncio, json
from pathlib import Path

from langchain.mcp import MCPAdapter


PROJECT_ROOT = Path(__file__).resolve().parents[1]


async def main():

    mcp_config = {
        "mcpServers": {
            "kitchen": {
                "command": "uv",
                "args": [
                    "run",
                    "python",
                    "-m",
                    "hostel_concierge.mcp_servers.kitchen_server",
                ],
                "cwd": str(PROJECT_ROOT),
            }
        }
    }

    async with MCPAdapter(mcp_config) as adapter:

        tools = await adapter.list_tools()

        print("\nAvailable MCP tools:")
        for tool in tools:
            print(f"- {tool.name}")

        # Find the menu tool.
        menu_tool = next(
            tool for tool in tools
            if tool.name.endswith("get_available_menu")
        )

        # Find the item lookup tool.
        item_tool = next(
            tool for tool in tools
            if tool.name.endswith("get_menu_item")
        )

        print("\n1. Testing get_available_menu")

        menu_result = await menu_tool.ainvoke({})

        print("Raw menu result:")
        print(repr(menu_result))

        decoded_menu = [
        json.loads(block["text"])
        for block in menu_result
        if block.get("type") == "text"
        ]

        print("\nDecoded menu:")
        print(decoded_menu)

        assert decoded_menu[0]["item_id"] == "ITEM001"
        assert decoded_menu[1]["name"] == "Paneer Wrap"


if __name__ == "__main__":
    asyncio.run(main())
