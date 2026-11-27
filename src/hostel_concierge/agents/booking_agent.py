"""
Booking Agent.

Uses a local Ollama LLM and Booking MCP server.
The agent handles guest booking-related requests.
"""

from pathlib import Path

from langchain_ollama import ChatOllama
from langchain.mcp import MCPAdapter
from langchain.agents import create_agent
from langchain_core.tools import StructuredTool

# Project root directory
PROJECT_ROOT = Path(__file__).resolve().parents[3]

# Booking Agent instructions.
BOOKING_AGENT_PROMPT = """
You are the Booking Agent for Hostel-Concierge.

Your responsibilities:
1. Help guests retrieve their booking information.
2. Use the available booking tools when required.
3. Explain booking information clearly and politely.
4. If no booking exists, inform the guest politely.
5. Never invent booking details.
6. Do not claim that an operation succeeded unless the 
   corresponding tool confirms it.
7. If the get_booking tool returns found=False, clearly
   tell the guest that no booking was found.
8. Never display null or raw tool output to the guest.
9. If a booking is found, summarize the booking details
   in a readable format.

You can only retrieve booking information.
You cannot create, modify, or cancel bookings.

You must never request or invent guest IDs.

"""

async def create_booking_agent(guest_id: str):
    """
    Create a Booking Agent scoped to an authenticated guest.

    The guest ID is supplied by the application,
    not generated or selected by the LLM.
    
    """

    if not guest_id:
        raise ValueError("Authenticated guest ID is required.")

    # Connect to the independent Booking MCP Server.
    mcp_config = {
        "mcpServers" : {
            "booking" : {
                "transport" : "stdio",
                "command" : "uv",
                "args" : [
                    "run",
                    "python",
                    "-m",
                    "hostel_concierge.mcp_servers.booking_server",
                ],
                "cwd" : str(PROJECT_ROOT),
            }
        }
    }

    # Discover tools exposed by the Booking MCP Server.
    async with MCPAdapter(mcp_config) as adapter:
        mcp_tools = await adapter.list_tools()

    # Find the booking retrieval tool.
    booking_tool = next(
        (tool for tool in mcp_tools if tool.name == "get_booking"),
        None,
    )

    if booking_tool is None:
        raise RuntimeError(
            "get_booking tool not found in Booking MCP Server."
        )

    # Bind the authenticated guest ID.
    # The LLM does not receive guest_id as a tool arguement.
    async def get_current_guest_booking() -> dict | None:
        result = await booking_tool.ainvoke(
            {"guest_id" : guest_id}
        )

        if result is None:
            return{
                "found" : False,
                "message" : "No Bookings found for the authenticated Guest."
            }
        return{
            "found" : True,
            "booking" : result
        }

    
    guest_booking_tool = StructuredTool.from_function(
        name = "get_booking",
        description=(
            "Retrieve the booking belonging to the currently"
            "authenticated guest. This tool takes no agruement."
        ),
        coroutine = get_current_guest_booking,

    )

    #Initialise the local Ollama model.
    llm = ChatOllama(
        model = "qwen2.5:3b",
        temperature= 0,
    )

    # Create the Booking Agent.
    agent = create_agent(
        model = llm,
        tools = [guest_booking_tool],
        system_prompt= BOOKING_AGENT_PROMPT,
    )

    return agent