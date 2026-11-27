"""
Kitchen Agent.

Uses a local Ollama LLM and the native Langchain MCP integration.

The agent handles menu and food order related requests.
"""

from pathlib import Path

from langchain.agents import create_agent
from langchain.mcp import MCPAdapter
from langchain_ollama import ChatOllama
from langchain_core.tools import StructuredTool
import json

PROJECT_ROOT = Path(__file__).resolve().parents[3]

KITCHEN_AGENT_PROMPT = """
You are the Kitchen Agent for Hostel Concierge,
serving guest at Sunrise Hostel.

Your responsibilities : 
1. Show guests the currently available food menu.
2. Provide details about menu items.
3. Help guests place food orders.
4. Help guests retrieve their existing food orders.
5. Explain order information clearly and politely.

ORDERING RULES:

1. A request such as "I want one ITEM001",
   "Order one Paneer Wrap", or "Please order two
   Masala Dosa" is an explicit instruction to place
   an order.

2. When both item and quantity are clear, immediately
   call place_food_order.

3. Never ask for confirmation before placing an order
   when the guest has already explicitly requested it.

4. Use the exact item ID or item name provided by
   the guest as the item argument.

5. Do not call get_menu_item before place_food_order.
   The place_food_order tool performs menu lookup and
   availability validation internally.

6. If the guest provides an item ID, pass that ID
   directly to place_food_order.

7. If the guest provides an item name, pass that name
   directly to place_food_order.

8. Only report an order as successful when the
   place_food_order tool confirms success.

9. Never invent an order ID or price.

10. Retrieve the authenticated guest's complete food order history
    when requested.
11. Use get_my_food_orders for order history and food bill requests.
12. Do not calculate combined booking and food bills.
    Combined billing is the responsibility of the Concierge Orchestrator.
13. Never request or invent a guest ID.
14. If no orders are found, inform the guest politely.
15. Never invent order details or totals.

You cannot modify menu items or cancel orders.

CURRENCY RULE:

All menu prices and order totals are in Indian Rupees (INR).
Display prices using the ₹ symbol.
Never use MK or any other currency.

"""

async def create_kitchen_agent(guest_id : str):
    """
    Create a kitchen agent scoped to an authenticated guest.

    The guest ID is supplied by the application,
    not generated or selected by the LLM.

    """

    if not guest_id:
        raise ValueError("Authenticated Guest ID is required.")

    # Configure the independent Kitchen MCP server.
    mcp_config = {
        "mcpServers" : {
            "kitchen" : {
                "command" : "uv",
                "args" : [
                    "run",
                    "python",
                    "-m",
                    "hostel_concierge.mcp_servers.kitchen_server",
                ],
                "cwd" : str(PROJECT_ROOT),
            }
        }
    }

    # Discover the tools exposed by the Kitchen MCP Server.
    async with MCPAdapter(mcp_config) as adapter:
        mcp_tools = await adapter.list_tools()

    # Find a tool by its original MCP tool name.
    def find_tool(tool_name : str):
        tool = next(
            (
                item
                for item in mcp_tools
                if item.name.endswith(tool_name)
        ),
        None,
        )

        if tool is None :
            raise RuntimeError(
                f"{tool_name} tool not found in Kitchen MCP Server."
            )
        return tool

    menu_mcp_tool = find_tool("get_available_menu")
    item_mcp_tool = find_tool("get_menu_item")
    place_order_mcp_tool = find_tool("place_food_order")
    get_order_mcp_tool = find_tool("get_food_order")
    all_menu_mcp_tool = find_tool("get_all_menu_items")
    guest_orders_mcp_tool = find_tool("get_guest_food_orders")


    # Tool 1 : Retrieve the available menu.
    async def get_available_menu() -> list[dict]:
        result = await menu_mcp_tool.ainvoke({})
        return decode_mcp_response(result=result) or []

    # Tool 2 : Retrieve details of a menu item.
    async def get_menu_item(item_id : str) -> dict | None:
        result = await item_mcp_tool.ainvoke(
            { "item_id" : item_id }
        )

        decoded = decode_mcp_response(result=result)
        
        if not decoded :
            return {
                "found" : False,
                "message" : "Menu item Not found."
            }
        
        return{
            "found" : True,
            "item" : decoded[0]

        }

    # Tool 3 : Place an order for the authenticated guests.
    async def place_food_order(
            item : str,
            quantity : int,
    ) -> dict:
        if quantity < 1:
            return {
                "success" : False,
                "message" : "Quantity must be atleast one."
            }
        if not item or not item.strip():
            return {
                "success" : False,
                "message" : "Please specify a menu item."
            }
        # Retrieve the actual menu from the Kitchen MCP server.
        menu_result = await all_menu_mcp_tool.ainvoke({})
        menu = decode_mcp_response(menu_result) or []

        # Normalize the whitespace and case for exact catching.
        requested_item = " ".join(item.strip().casefold().split())

        matching_items = [
            menu_item 
            for menu_item in menu 
            if (
                " ".join(
                    str(menu_item["item_id"]).strip().casefold().split()
                ) == requested_item
                or
                " ".join(
                    str(menu_item["name"]).strip().casefold().split()
                ) == requested_item
            )
        ]

        if not matching_items:
            return {
                "success" : False,
                "reason" : "item_not_found",
                "message" : (
                    f"'{item}' was not found on the menu. "
                    "Please check the available menu."
                )
            }

        # Exact matches should normally be unqiue.
        if len(matching_items) > 1 :
            return {
                "success" : False,
                "reason" : "ambiguous_item",
                "message" : (
                    "More than one menu item matched."
                    "Please specify the item ID."
                ),
            }

        selected_item = matching_items[0]

        if not selected_item["available"] :
            return {
                "success" : False,
                "reason" : "item unavailable.",
                "message" : (
                    f"{selected_item['name']} is currently unavailable."
                )
            }

        # The authenticated guest ID is injected here.
        # The LLM never receieves control over this value.

        order_result = await place_order_mcp_tool.ainvoke(
            {
                "guest_id" : guest_id,
                "item_id" : selected_item["item_id"],
                "quantity" : quantity,
        })

        order = decode_mcp_response(order_result)

        if not order:
            return{
                "success" : False,
                "message" : "The order could not be confirmed."
            }

        return {
            "success" : True,
            "message" : "Order placed successfully.",
            "order" : order[0]
        }
        
     
    # Tool 4 : Retrieve an order belonging to the authenticated guest.
    async def get_food_order( order_id : str ) -> dict:
        result = await get_order_mcp_tool.ainvoke(
            {
                "order_id" : order_id,
                "guest_id" : guest_id,
            }
        )

        if result is None:
            return {
                "found" : False,
                "message" : "Order not found."
            }

        return {
            "found" : True,
            "order" : result
        }

    # Tool 5 : Get all menu items
    async def get_all_menu_items() -> list[dict]:
        result = await all_menu_mcp_tool.ainvoke({})
        return decode_mcp_response(result) or []

    # Tool 6: Get All food orders for guest
    async def get_my_food_orders() -> dict:
        """
        Retrieve all food orders belonging to the authenticated guest.
        Guest ID is injected by the application..
        """

        result = await guest_orders_mcp_tool.ainvoke(
            {
                "guest_id" : guest_id
            }
        )

        decoded = decode_mcp_response(result=result)

        #Handle empty order history.
        if decoded is None:
            orders = []

        # MCP may return one content block containing the complete list.
        # or multiple content block containing individual orders.
        elif(
            isinstance(decoded, list) and len(decoded) == 1 and isinstance(decoded[0], list) 
        ):
            orders = decoded[0]
        else:
            orders = decoded

        return {
            "found" : len(orders) > 0,
            "order_count" : len(orders),
            "orders" : orders
        }

    # Expose application-scoped tools to the LLM.
    kitchen_tools = [
        StructuredTool.from_function(
            name = "get_available_menu",
            description = "Retrieve all currently available food items.",
            coroutine = get_available_menu,

        ),

        StructuredTool.from_function(
            name = "get_menu_item",
            description = "Retrieve details of a menu item using its item IDs.",
            coroutine = get_menu_item 
        ),

        StructuredTool.from_function(
            name="place_food_order",
            description=(
                "Place a food order for the authenticated guest. "
                "Provide the item name or item ID and quantity. "
                "The tool resolves the item against the actual menu, "
                "checks availability and places the order. "
                "The guest ID is supplied automatically."
            ),
            coroutine=place_food_order,
        ),

        StructuredTool.from_function(
            name="get_food_order",
            description=(
                "Retrieve an order belonging to the currently "
                "authenticated guest using its Order ID."
                "The guest ID is supplied automatically."
            ),
            coroutine=get_food_order
        ),

        StructuredTool.from_function(
            name = "get_all_menu_items",
            description=(
                "Retrieve all menu items, including unavailable items. "
                "Use this when resolving an item name or ID for an order."
            ),
            coroutine=get_all_menu_items,

        ),

        StructuredTool.from_function(
            name = "get_my_food_orders",
            description=(
                "Retrieve all food orders belonging to the currently "
                "authenticated guest. Use this when the guest asks for "
                "their order history or food bill. Takes no arguements."
            ),
            coroutine=get_my_food_orders,
        )
    ]

    def decode_mcp_response(result):
        """
        Convert MCP text content blocks into Python Objects.
        """

        if result is None:
            return None

        if isinstance(result, list):
            decoded = []

            for block in result:
                if isinstance(block, dict) and block.get("type") == "text":
                    decoded.append(json.loads(block["text"]))

            if not decoded:
                return None

            return decoded
        
        return results

    # Initialize the local Ollama model.
    llm = ChatOllama(
        model="qwen2.5:3b",
        temperature=0,
    )

    # Create the kitchen Agent.
    agent = create_agent(
        model=llm,
        tools = kitchen_tools,
        system_prompt= KITCHEN_AGENT_PROMPT,

    )
    return agent
