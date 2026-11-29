
from hostel_concierge.core.booking import (
    get_booking_for_guest,
    load_bookings,
)


def test_load_all_bookings():
    bookings = load_bookings()

    assert len(bookings) == 10


def test_guest_can_retrieve_own_booking():
    booking = get_booking_for_guest("GUEST001")

    assert booking is not None
    assert booking.booking_id == "BOOK001"
    assert booking.room_number == "B-204"


def test_guest_without_booking_gets_none():
    booking = get_booking_for_guest("GUEST999")

    assert booking is None


def test_booking_belongs_to_correct_guest():
    booking = get_booking_for_guest("GUEST002")

    assert booking is not None
    assert booking.guest_id == "GUEST002"
    assert booking.booking_id == "BOOK002"
