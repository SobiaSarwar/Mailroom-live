import json
from pathlib import Path

from test_commands import exit_code

ISSUE = "issues/issue-01.md"
PLAN = Path("outbox/plan.json")
DRY_RUN = ["--dry-run", "--run-date", "2026-12-07"]


def read_plan() -> dict[str, object]:
    # the plan file, turned from JSON text back into Python values
    return json.loads(PLAN.read_text(encoding="utf-8"))


def first_entry() -> dict[str, str]:
    entries = read_plan()["entries"]
    assert isinstance(entries, list)
    return entries[0]


def test_send_dry_run_writes_one_entry_per_subscriber() -> None:
    assert exit_code(["send", ISSUE] + DRY_RUN) == 0
    entries = read_plan()["entries"]
    assert isinstance(entries, list)
    assert len(entries) == 24


def test_the_first_entry_is_to_ayesha_and_greets_her() -> None:
    exit_code(["send", ISSUE] + DRY_RUN)
    entry = first_entry()
    assert entry["to"] == "ayesha.khan@example.com"
    assert entry["subject"] == "The Steep Club opens Monday"
    assert "Hi Ayesha" in entry["text"]


def test_every_placeholder_is_filled() -> None:
    exit_code(["send", ISSUE] + DRY_RUN)
    text = first_entry()["text"]
    assert "{{" not in text
    assert "12 Leaf Lane, Portland, OR 97201" in text
    assert "Unsubscribe: https://kettlebird.example/unsubscribe" in text


def test_the_plan_has_the_run_date_as_text() -> None:
    exit_code(["send", ISSUE] + DRY_RUN)
    assert read_plan()["run_date"] == "2026-12-07"


def test_an_issue_that_fails_the_check_writes_no_plan(tmp_path: Path) -> None:
    bad_issue = tmp_path / "bad-issue.md"
    bad_issue.write_text("no subject, no greeting, no footer", encoding="utf-8")
    PLAN.unlink(missing_ok=True)  # start with no plan, so an old one cannot fool the test
    assert exit_code(["send", str(bad_issue)] + DRY_RUN) == 1
    assert not PLAN.exists()
