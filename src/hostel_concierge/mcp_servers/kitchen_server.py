"""
Kitchen MCP Server.

Expose Kitchen Functionality through MCP tools.
Business logic remains in core.kitchen.

"""

from dataclasses import asdict

from mcp.server import MCPServer

from hostel_concierge.core import kitchen

# Create independent kitchen MCP server.
mcp = MCPServer("Hostel Kitchen Server")

@mcp.tool()
def get_available_menu() -> list[dict]:
    """
    Retrieve all currently available food items.

    Returns menu items with their IDs, names, descriptions and prices.
    """

    menu = kitchen.get_available_menu()

    return [asdict(item) for item in menu]

@mcp.tool()
def get_menu_item(item_id: str) -> dict | None:
    """
    Retrieve a menu item using its item ID.
    """

    item = kitchen.get_menu_item(item_id)

    if item is None:
        return None

    return asdict(item)

@mcp.tool()
def place_food_order(
    guest_id : str,
    item_id : str,
    quantity: int,
) -> dict:
    """
    Place a food order for an authenticated guest.

    guest_id must originate from the trusted
    authenticated application session. It must
    never be invented by the LLM.
    """

    order = kitchen.place_order(
        guest_id=guest_id,
        item_id=item_id,
        quantity=quantity
    )

    return asdict(order)

@mcp.tool()
def get_food_order(
    order_id : str,
    guest_id : str,
) -> dict | None:
    """
    Retrieve an order belonging to the specified guest.

    Returns None if the order does not exist or belongs to another guest.
    """

    order = kitchen.get_order_for_guest(
        order_id= order_id,
        guest_id=guest_id
    )

    if order is None:
        return None
    
    return asdict(order)

@mcp.tool()
def get_all_menu_items() -> list[dict]:
    """
    Retrieve all menu items, including unavailable items.
    """

    menu = kitchen.load_menu()
    return [asdict(item) for item in menu ]

@mcp.tool()
def get_guest_food_orders(guest_id : str) -> list[dict]:
    """
    Retrieve all food orders belonging to a specific guest.
    """

    orders = kitchen.get_orders_for_guest(guest_id=guest_id)
    return [asdict(order) for order in orders]

if __name__ == "__main__":
    mcp.run(transport="stdio")