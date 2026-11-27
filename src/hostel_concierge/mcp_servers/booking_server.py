"""
Booking MCP Server.

Expose Booking Functionality through MCP tools.
Business logic remains in core.booking.
"""

from dataclasses import asdict
from mcp.server import MCPServer
from hostel_concierge.core import booking

#create an independent booking MCP server.
mcp = MCPServer("Hostel Booking Server")

@mcp.tool()
def get_booking(guest_id : str) -> dict | None :
    """
    Retrieve the booking belonging to a guest.

    guest_id must originate from the trusted
    authenticated application session. It must
    never be invented by the LLM.

    Returns None if the guest has no booking.
    """

    guest_booking = booking.get_booking_for_guest(
        guest_id= guest_id
    )

    if guest_booking is None:
        return None

    return asdict(guest_booking)

if __name__ == "__main__":
    mcp.run(transport="stdio")