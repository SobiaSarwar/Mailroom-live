import json
from pathlib import Path

import httpx
import pytest

from mailroom.issue import read_issue
from mailroom.plan import Entry, make_entries
from mailroom.report import write_sent
from mailroom.send_all import EmailResult, send_plan
from mailroom.subscribers import read_subscribers
from test_commands import exit_code

ISSUE = "issues/issue-01.md"
URL = "http://localhost:4000"
KEY = "re_practice"
NO_WAITS = [0.0, 0.0]


def plan_entries() -> list[Entry]:
    subscribers = read_subscribers("data/subscribers.csv").subscribers
    return make_entries(read_issue(ISSUE), subscribers)


def accepts(request: httpx.Request) -> httpx.Response:
    to = json.loads(request.content)["to"]
    return httpx.Response(200, json={"id": "id-" + to})


def refuses_tom(request: httpx.Request) -> httpx.Response:
    # tom.becker@example.com is in gift-buyers
    to = json.loads(request.content)["to"]
    if to == "tom.becker@example.com":
        body = {"statusCode": 422, "name": "validation_error", "message": "Invalid `to` field."}
        return httpx.Response(422, json=body)
    return httpx.Response(200, json={"id": "id-" + to})


def send_to_all_24(server: httpx.MockTransport) -> list[EmailResult]:
    client = httpx.Client(transport=server)
    return send_plan(client, URL, KEY, plan_entries(), 0, NO_WAITS)


def test_sent_json_has_each_emails_id_recipient_and_status(tmp_path: Path) -> None:
    sent = tmp_path / "sent.json"
    write_sent(send_to_all_24(httpx.MockTransport(accepts)), str(sent))
    emails = json.loads(sent.read_text(encoding="utf-8"))
    assert len(emails) == 24
    assert emails[0] == {"id": "id-ayesha.khan@example.com", "to": "ayesha.khan@example.com", "status": 200}


def test_a_refused_email_is_in_sent_json_with_no_id(tmp_path: Path) -> None:
    sent = tmp_path / "sent.json"
    write_sent(send_to_all_24(httpx.MockTransport(refuses_tom)), str(sent))
    emails = json.loads(sent.read_text(encoding="utf-8"))
    assert emails[1] == {"id": None, "to": "tom.becker@example.com", "status": 422}


def test_after_a_send_to_all_24_the_report_says_8_per_group_and_no_failures(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    sent = tmp_path / "sent.json"
    write_sent(send_to_all_24(httpx.MockTransport(accepts)), str(sent))
    assert exit_code(["report", str(sent)]) == 0
    assert capsys.readouterr().out == (
        "daily-drinkers: 8\n"
        "gift-buyers: 8\n"
        "tea-curious: 8\n"
        "failures: none\n"
    )


def test_a_failure_is_listed_with_its_recipient_and_status_and_exits_1(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    sent = tmp_path / "sent.json"
    write_sent(send_to_all_24(httpx.MockTransport(refuses_tom)), str(sent))
    assert exit_code(["report", str(sent)]) == 1
    assert capsys.readouterr().out == (
        "daily-drinkers: 8\n"
        "gift-buyers: 7\n"
        "tea-curious: 8\n"
        "failed: tom.becker@example.com 422\n"
    )


def test_report_with_no_sent_file_says_so_and_exits_2(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    missing = str(tmp_path / "sent.json")
    assert exit_code(["report", missing]) == 2
    assert capsys.readouterr().out == "Cannot find or open the file " + missing + ".\n"


def test_a_badly_shaped_sent_file_stops_with_exit_2(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    # JSON read from a file is outside data: it goes through a model too
    sent = tmp_path / "sent.json"
    sent.write_text('[{"to": "ayesha.khan@example.com"}]', encoding="utf-8")
    assert exit_code(["report", str(sent)]) == 2
    assert capsys.readouterr().out == "The file " + str(sent) + " is not a list of sent emails.\n"
