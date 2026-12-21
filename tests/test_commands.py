import sys
from pathlib import Path

import pytest

from mailroom.commands import main

SIGNUPS = "data/new-signups.csv"
RUN_DATE = ["--run-date", "2026-12-20"]


def exit_code(words: list[str]) -> int | str | None:
    # run Mailroom as if these words were typed; 0 means it finished normally
    words_before = sys.argv
    sys.argv = ["mailroom"] + words
    try:
        main()
    except SystemExit as stop:  # sys.exit() raises this
        return stop.code
    finally:
        sys.argv = words_before
    return 0


# capsys is pytest's: it collects what was printed


def test_a_good_file_exits_0() -> None:
    assert exit_code(["subscribers"]) == 0


def test_import_prints_every_problem_with_its_row_and_exits_1(
    capsys: pytest.CaptureFixture[str],
) -> None:
    assert exit_code(["import", SIGNUPS] + RUN_DATE) == 1
    printed = capsys.readouterr().out
    assert "row 3, email:" in printed
    assert "row 4, consent:" in printed
    assert "row 6, joined_on:" in printed
    assert "row 7, email: address is not at @example.com" in printed
    assert "row 8, joined_on: date is after the run date" in printed


def test_subscribers_with_bad_rows_prints_them_and_exits_1(
    capsys: pytest.CaptureFixture[str],
) -> None:
    assert exit_code(["subscribers", SIGNUPS]) == 1
    printed = capsys.readouterr().out
    assert "row 3, email:" in printed
    assert "row 4, consent:" in printed
    assert "row 6, joined_on:" in printed


@pytest.mark.parametrize(
    "words",
    [
        ["import", SIGNUPS, "--strict"] + RUN_DATE,
        ["import", "--strict", SIGNUPS] + RUN_DATE,
        ["subscribers", "--strict", SIGNUPS],
    ],
)
def test_strict_prints_only_the_first_problem_and_exits_1(
    words: list[str], capsys: pytest.CaptureFixture[str]
) -> None:
    assert exit_code(words) == 1
    lines = capsys.readouterr().out.splitlines()
    assert len(lines) == 1
    assert lines[0].startswith("row 3, email:")


@pytest.mark.parametrize("command", ["import", "subscribers", "check"])
def test_no_file_is_one_sentence_and_exits_2(
    command: str, capsys: pytest.CaptureFixture[str]
) -> None:
    assert exit_code([command, "data/nothing.csv"]) == 2
    assert capsys.readouterr().out == "Cannot find or open the file data/nothing.csv.\n"


@pytest.mark.parametrize("command", ["import", "subscribers"])
def test_wrong_columns_is_one_sentence_and_exits_2(
    command: str, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    path = tmp_path / "wrong.csv"  # tmp_path is pytest's: a new empty folder
    path.write_text("name,email\nMaria,maria@example.com\n")
    assert exit_code([command, str(path)]) == 2
    lines = capsys.readouterr().out.splitlines()
    assert len(lines) == 1
    assert "wrong columns" in lines[0]


@pytest.mark.parametrize(
    "words",
    [
        ["next-send", "--run-date", "tomorrow"],
        ["subscribers", "--since-days", "many"],
    ],
)
def test_a_badly_typed_option_is_one_sentence_and_exits_2(
    words: list[str], capsys: pytest.CaptureFixture[str]
) -> None:
    assert exit_code(words) == 2
    assert len(capsys.readouterr().out.splitlines()) == 1


def test_run_date_without_a_date_is_one_sentence_and_exits_2(
    capsys: pytest.CaptureFixture[str],
) -> None:
    assert exit_code(["import", SIGNUPS, "--run-date"]) == 2
    assert capsys.readouterr().out == "--run-date needs a date, like 2026-12-20.\n"


def test_since_days_without_a_number_is_one_sentence_and_exits_2(
    capsys: pytest.CaptureFixture[str],
) -> None:
    assert exit_code(["subscribers", "--since-days"]) == 2
    assert capsys.readouterr().out == "--since-days needs a whole number, like 30.\n"


def test_import_without_a_file_is_one_sentence_and_exits_2(
    capsys: pytest.CaptureFixture[str],
) -> None:
    assert exit_code(["import"]) == 2
    assert capsys.readouterr().out == "import needs a file, like data/new-signups.csv.\n"
