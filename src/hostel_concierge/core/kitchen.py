"""

Kitchen Module.

Handles menu retrival, order placement and order lookup.

"""

import csv
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

# Resolve the project's data directory independently of the 
# current working directory. This works across macOS, Windows,
# and Linux.

DATA_DIR = Path(__file__).resolve().parents[3] / "data"

MENU_CSV = DATA_DIR / "menu.csv"
ORDERS_CSV = DATA_DIR / "orders.csv"

@dataclass(frozen=True)
class MenuItem:
    item_id : str
    name : str
    description : str
    price : int
    available : bool

@dataclass(frozen=True)
class KitchenOrder:
    order_id : str
    guest_id : str
    item_id : str
    item_name : str
    quantity : int
    total_price : int
    status : str

def load_menu() -> list[MenuItem]:
    """Load all menu items from the CSV file."""

    with MENU_CSV.open(
        mode = "r",
        newline = "",
        encoding = "utf-8-sig"
    ) as file:
        reader = csv.DictReader(file)
        return [
            MenuItem(
                item_id=record["item_id"],
                name=record["name"],
                description=record["description"],
                price=int(record["price"]),
                available=record["available"].strip().lower() == "true",
            )
            for record in reader
        ]

def get_available_menu() -> list[MenuItem]:
    """ Return only currently available menu items. """

    return [
        item for item in load_menu()
        if item.available
    ]

def get_menu_item(item_id : str) -> MenuItem | None:
    """Retrieve a menu item using its ID."""

    for item in load_menu():
        if item.item_id == item_id:
            return item
    
    return None


def load_orders() -> list[KitchenOrder]:
    """Load all kitchen orders from the CSV file."""

    if not ORDERS_CSV.exists():
        return []

    with ORDERS_CSV.open(
        mode="r",
        newline="",
        encoding="utf-8-sig"
    ) as file:
        reader = csv.DictReader(file)

        return [
            KitchenOrder(
                order_id=record["order_id"],
                guest_id=record["guest_id"],
                item_id=record["item_id"],
                item_name=record["item_name"],
                quantity=int(record["quantity"]),
                total_price=int(record["total_price"]),
                status=record["status"],
            )
            for record in reader
        ]


def save_order(order: KitchenOrder) -> None:
    """Append a new order to the orders CSV file."""

    ORDERS_CSV.parent.mkdir(parents=True, exist_ok=True)

    file_exists = ORDERS_CSV.exists() and ORDERS_CSV.stat().st_size > 0

    with ORDERS_CSV.open(
        mode="a",
        newline="",
        encoding="utf-8"
    ) as file:

        fieldnames = [
            "order_id",
            "guest_id",
            "item_id",
            "item_name",
            "quantity",
            "total_price",
            "status",
        ]

        writer = csv.DictWriter(file, fieldnames=fieldnames)

        if not file_exists:
            writer.writeheader()

        writer.writerow({
            "order_id": order.order_id,
            "guest_id": order.guest_id,
            "item_id": order.item_id,
            "item_name": order.item_name,
            "quantity": order.quantity,
            "total_price": order.total_price,
            "status": order.status,
        })


def place_order(
    guest_id: str,
    item_id: str,
    quantity: int,
) -> KitchenOrder:
    """
    Place a kitchen order for an authenticated guest.

    The guest_id must come from the trusted application
    identity context, not from an LLM-generated value.
    """

    if not guest_id:
        raise ValueError("Guest identity is required.")

    if quantity <= 0:
        raise ValueError("Quantity must be greater than zero.")

    item = get_menu_item(item_id)

    if item is None:
        raise ValueError("Menu item does not exist.")

    if not item.available:
        raise ValueError("This menu item is currently unavailable.")

    order = KitchenOrder(
        order_id=f"ORD-{uuid4().hex[:8].upper()}",
        guest_id=guest_id,
        item_id=item.item_id,
        item_name=item.name,
        quantity=quantity,
        total_price=item.price * quantity,
        status="PLACED",
    )

    save_order(order)

    return order


def get_orders_for_guest(
    guest_id: str,
) -> list[KitchenOrder]:
    """
    Retrieve all orders belonging to a specific guest.

    Returns an empty list if the guest has no orders.
    """

    if not guest_id:
        raise ValueError("Guest ID is required.")

    return [order for order in load_orders() if order.guest_id == guest_id]
