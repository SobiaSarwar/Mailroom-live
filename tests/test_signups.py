from datetime import date

from mailroom.signups import check_signup, read_signups
from mailroom.subscribers import Problem, ReadResult, parse_subscriber, read_lines


RUN_DATE = date(2026, 12, 20)  # fixed, so the tests give the same answer every day


def signup_for(first_name: str, run_date: date = RUN_DATE) -> ReadResult:
    # the checked row of one person in the new signups file
    row = 1  # the header is row 1
    for line in read_lines("data/new-signups.csv"):
        row = row + 1
        if line.startswith(first_name + ","):
            return check_signup(line, row, run_date)
    raise ValueError("no row for " + first_name)


def test_the_new_signups_file_gives_3_good_subscribers_and_5_problems() -> None:
    result = read_signups("data/new-signups.csv", RUN_DATE)
    assert (len(result.subscribers), len(result.problems)) == (3, 5)


def test_strict_stops_at_the_first_problem() -> None:
    result = read_signups("data/new-signups.csv", RUN_DATE, strict=True)
    assert len(result.problems) == 1
    assert result.problems[0].row == 3  # Omar
    assert result.problems[0].field == "email"


def test_one_row_with_two_bad_fields_is_two_problems() -> None:
    line = "Omar,Farooq,,gift-buyers,2026-11-03,"
    result = check_signup(line, 3, RUN_DATE)
    assert result.subscribers == []
    assert [problem.field for problem in result.problems] == ["email", "consent"]


def test_a_row_breaking_both_signup_rules_is_two_problems() -> None:
    line = "Sara,Ali,sara.ali@gmail.com,gift-buyers,2027-01-15,waitlist form"
    assert check_signup(line, 7, RUN_DATE).problems == [
        Problem(7, "email", "address is not at @example.com"),
        Problem(7, "joined_on", "date is after the run date"),
    ]


def test_a_row_with_too_few_columns_is_one_problem() -> None:
    assert check_signup("Maria,Lopez", 2, RUN_DATE).problems == [
        Problem(2, "columns", "expected 6 columns, found 2")
    ]


def test_maria_is_accepted() -> None:
    assert signup_for("Maria").problems == []


def test_sara_is_rejected_because_her_email_is_not_at_example_com() -> None:
    sara = signup_for("Sara")
    assert sara.subscribers == []
    assert sara.problems == [Problem(7, "email", "address is not at @example.com")]


def test_tom_is_rejected_because_he_joined_after_the_run_date() -> None:
    tom = signup_for("Tom")
    assert tom.subscribers == []
    assert tom.problems == [Problem(8, "joined_on", "date is after the run date")]


def test_tom_is_accepted_when_the_run_date_is_his_joining_date() -> None:
    assert signup_for("Tom", date(2027, 1, 15)).problems == []


def test_joining_on_the_run_date_is_accepted() -> None:
    line = "Maria,Lopez,maria.lopez@example.com,tea-curious,2026-12-20,waitlist form"
    assert check_signup(line, 2, RUN_DATE).problems == []


def test_joining_the_day_after_the_run_date_is_rejected() -> None:
    line = "Maria,Lopez,maria.lopez@example.com,tea-curious,2026-12-21,waitlist form"
    signup = check_signup(line, 2, RUN_DATE)
    assert signup.subscribers == []
    assert signup.problems == [Problem(2, "joined_on", "date is after the run date")]


def test_ines_is_accepted() -> None:
    assert signup_for("Ines").problems == []


def test_omar_is_rejected() -> None:
    assert signup_for("Omar").subscribers == []


def test_lena_is_rejected() -> None:
    assert signup_for("Lena").subscribers == []


def test_kofi_is_accepted() -> None:
    assert signup_for("Kofi").problems == []


def test_hana_is_rejected() -> None:
    assert signup_for("Hana").subscribers == []


def test_gift_buyers_with_capitals_and_a_space_becomes_gift_buyers() -> None:
    line = "Kofi,Mensah,kofi.mensah@example.com,Gift Buyers,2026-11-05,waitlist form"
    assert parse_subscriber(line).group == "gift-buyers"
