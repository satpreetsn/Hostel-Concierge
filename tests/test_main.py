
from hostel_concierge.main import main


def test_guest_can_check_own_booking(monkeypatch, capsys):
    inputs = iter([
        "alex@example.com",
        "I want to check my booking",
        "exit",
    ])

    monkeypatch.setattr(
        "builtins.input",
        lambda _: next(inputs),
    )

    monkeypatch.setattr(
        "hostel_concierge.main.getpass",
        lambda _: "sunrise123",
    )

    main()

    captured = capsys.readouterr()

    assert "Welcome, Alex Johnson!" in captured.out
    assert "BOOK001" in captured.out
    assert "B-204" in captured.out
    assert "CONFIRMED" in captured.out
