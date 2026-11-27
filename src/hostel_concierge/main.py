
"""
Hostel-Concierge
Main application entry point.
"""

import asyncio
from getpass import getpass

from hostel_concierge.core.auth import (
    Guest,
    authenticate_guest,
)

from hostel_concierge.agents.concierge_agent import (
    create_concierge_agent,
)


def display_welcome() -> None:
    """Display the application welcome message."""

    print("\n" + "=" * 45)
    print("       WELCOME TO HOSTEL-CONCIERGE")
    print("          Sunrise Hostel")
    print("=" * 45)


def login_guest() -> Guest | None:
    """Authenticate a hostel guest."""

    print("\nPlease log in to continue.")

    email = input("Email: ").strip()
    password = getpass("Password: ")

    guest = authenticate_guest(email, password)

    if guest is None:
        print("\nHostel-Concierge: Invalid email or password.")
        return None

    print(f"\nWelcome, {guest.name}!")
    return guest


async def start_conversation(guest: Guest) -> None:
    """Start a conversation with an authenticated guest."""

    print("\nInitialising your Hostel Concierge...")

    concierge = await create_concierge_agent(guest.guest_id)

    print("\nHostel-Concierge: How can I help you today?")
    print("Type 'exit' or 'quit' to leave.")

    conversation_messages = []

    while True:

        user_message = input("\nYou: ").strip()

        if not user_message:
            continue

        if user_message.lower() in ("exit", "quit"):
            print("\nHostel-Concierge: Goodbye! Have a great day.")
            break

        conversation_messages.append({
            "role" : "user",
            "content" : user_message
        })

        try:
            response = await concierge.ainvoke(
                {
                    "messages": conversation_messages
                }
            )

            conversation_messages = response["messages"]

            final_message = response["messages"][-1].content

            print(f"\nHostel-Concierge: {final_message}")

        except Exception as exc:
            print(
                "\nHostel-Concierge: "
                "Sorry, I couldn't process your request."
            )

            # Keep technical details available during development.
            print(f"Debug information: {exc}")


async def main() -> None:
    """Application entry point."""

    try:
        display_welcome()

        guest = login_guest()

        if guest is None:
            return

        await start_conversation(guest)

    except (KeyboardInterrupt, EOFError):
        print("\nHostel-Concierge: Goodbye!")


if __name__ == "__main__":
    asyncio.run(main())
