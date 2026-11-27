
import csv
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Booking:
    booking_id: str
    guest_id: str
    room_number: str
    check_in: str
    check_out: str
    status: str


def load_bookings() -> list[Booking]:
    """
    Load all booking records from the CSV file.
    """

    csv_path = (
        Path(__file__).resolve().parents[3]
        / "data"
        / "bookings.csv"
    )

    with csv_path.open(
        mode="r",
        newline="",
        encoding="utf-8-sig",
    ) as file:
        
        reader = csv.DictReader(file)

        records = list(reader)
        print("Number of records:", len(records))

        return [
            Booking(**record)
            for record in records
        ]


def get_booking_for_guest(guest_id: str) -> Booking | None:
    """
    Retrieve a booking belonging to the specified guest.

    The guest_id must come from the authenticated application
    context, not from an LLM-generated value.
    """

    bookings = load_bookings()

    for booking in bookings:
        if booking.guest_id == guest_id:
            return booking

    return None
