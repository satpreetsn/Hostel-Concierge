from hostel_concierge.core import kitchen
import pytest

def test_load_menu():
    menu = kitchen.load_menu()

    assert len(menu) == 6

def test_get_available_menu():
    menu = kitchen.get_available_menu()

    assert len(menu) == 5
    assert all(item.available for item in menu)

def test_get_menu_item():
    item = kitchen.get_menu_item("ITEM002")

    assert item is not None
    assert item.name == "Paneer Wrap"
    assert item.price == 150

def test_get_unknown_menu_item():
    item = kitchen.get_menu_item("ITEM999")

    assert item is None

def test_place_order(monkeypatch, tmp_path):
    # Use a temporary CSV instead of the real orders.csv.
    orders_file = tmp_path / "orders.csv"
    monkeypatch.setattr(kitchen, "ORDERS_CSV", orders_file)

    order = kitchen.place_order(
        guest_id="GUEST001",
        item_id="ITEM002",
        quantity=2,
    )

    assert order.guest_id == "GUEST001"
    assert order.item_name == "Paneer Wrap"
    assert order.quantity == 2
    assert order.total_price == 300
    assert order.status == "PLACED"


def test_cannot_order_unavailable_item(monkeypatch, tmp_path):
    orders_file = tmp_path / "orders.csv"
    monkeypatch.setattr(kitchen, "ORDERS_CSV", orders_file)

    with pytest.raises(ValueError, match="unavailable"):
        kitchen.place_order(
            guest_id="GUEST001",
            item_id="ITEM006",
            quantity=1,
        )

    assert not orders_file.exists()


def test_cannot_order_zero_quantity():
    with pytest.raises(ValueError, match="Quantity"):
        kitchen.place_order(
            guest_id="GUEST001",
            item_id="ITEM001",
            quantity=0,
        )


def test_cannot_order_unknown_item():
    with pytest.raises(ValueError, match="does not exist"):
        kitchen.place_order(
            guest_id="GUEST001",
            item_id="ITEM999",
            quantity=1,
        )


def test_guest_can_retrieve_own_order(monkeypatch, tmp_path):
    orders_file = tmp_path / "orders.csv"
    monkeypatch.setattr(kitchen, "ORDERS_CSV", orders_file)

    order = kitchen.place_order(
        guest_id="GUEST001",
        item_id="ITEM001",
        quantity=2,
    )

    retrieved_order = kitchen.get_order_for_guest(
        order.order_id,
        "GUEST001",
    )

    assert retrieved_order is not None
    assert retrieved_order.order_id == order.order_id
    assert retrieved_order.total_price == 200


def test_guest_cannot_retrieve_another_guests_order(
    monkeypatch,
    tmp_path,
):
    orders_file = tmp_path / "orders.csv"
    monkeypatch.setattr(kitchen, "ORDERS_CSV", orders_file)

    order = kitchen.place_order(
        guest_id="GUEST001",
        item_id="ITEM001",
        quantity=1,
    )

    retrieved_order = kitchen.get_order_for_guest(
        order.order_id,
        "GUEST002",
    )

    assert retrieved_order is None
