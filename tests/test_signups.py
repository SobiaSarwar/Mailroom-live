from datetime import date

from mailroom.signups import Signup, check_signup, check_signups
from mailroom.subscribers import parse_subscriber


RUN_DATE = date(2026, 12, 20)  # fixed, so the tests give the same answer every day


def signup_for(first_name: str, run_date: date = RUN_DATE) -> Signup:
    # the checked row of one person in the new signups file
    for signup in check_signups("data/new-signups.csv", run_date):
        if signup.first_name == first_name:
            return signup
    raise ValueError("no row for " + first_name)


def test_maria_is_accepted() -> None:
    assert signup_for("Maria").accepted is True


def test_sara_is_rejected_because_her_email_is_not_at_example_com() -> None:
    sara = signup_for("Sara")
    assert sara.accepted is False
    assert sara.reason == "email: address is not at @example.com"


def test_tom_is_rejected_because_he_joined_after_the_run_date() -> None:
    tom = signup_for("Tom")
    assert tom.accepted is False
    assert tom.reason == "joined_on: date is after the run date"


def test_tom_is_accepted_when_the_run_date_is_his_joining_date() -> None:
    assert signup_for("Tom", date(2027, 1, 15)).accepted is True


def test_joining_on_the_run_date_is_accepted() -> None:
    line = "Maria,Lopez,maria.lopez@example.com,tea-curious,2026-12-20,waitlist form"
    assert check_signup(line, RUN_DATE).accepted is True


def test_joining_the_day_after_the_run_date_is_rejected() -> None:
    line = "Maria,Lopez,maria.lopez@example.com,tea-curious,2026-12-21,waitlist form"
    signup = check_signup(line, RUN_DATE)
    assert signup.accepted is False
    assert signup.reason == "joined_on: date is after the run date"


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
