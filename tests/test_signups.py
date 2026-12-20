from mailroom.signups import Signup, check_signups
from mailroom.subscribers import parse_subscriber


def signup_for(first_name: str) -> Signup:
    # the checked row of one person in the new signups file
    for signup in check_signups("data/new-signups.csv"):
        if signup.first_name == first_name:
            return signup
    raise ValueError("no row for " + first_name)


def test_maria_is_accepted() -> None:
    assert signup_for("Maria").accepted is True


def test_sara_is_accepted() -> None:
    assert signup_for("Sara").accepted is True


def test_tom_is_accepted() -> None:
    assert signup_for("Tom").accepted is True


def test_ines_is_accepted() -> None:
    assert signup_for("Ines").accepted is True


def test_omar_is_rejected() -> None:
    assert signup_for("Omar").accepted is False


def test_lena_is_rejected() -> None:
    assert signup_for("Lena").accepted is False


def test_kofi_is_accepted() -> None:
    assert signup_for("Kofi").accepted is True


def test_hana_is_rejected() -> None:
    assert signup_for("Hana").accepted is False


def test_gift_buyers_with_capitals_and_a_space_becomes_gift_buyers() -> None:
    line = "Kofi,Mensah,kofi.mensah@example.com,Gift Buyers,2026-11-05,waitlist form"
    assert parse_subscriber(line).group == "gift-buyers"
