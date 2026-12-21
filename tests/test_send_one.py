import json
from pathlib import Path

import httpx
import pytest

from mailroom.issue import read_issue
from mailroom.sending import get_email, is_allowed_recipient, is_localhost, send_issue
from test_commands import exit_code

ISSUE = "issues/issue-01.md"
URL = "http://localhost:4000"
KEY = "re_practice"

# every request the fake server got, so a test can look at what was sent
received: list[httpx.Request] = []


def fake_server(request: httpx.Request) -> httpx.Response:
    # answers like the practice server, without any network
    received.append(request)
    if request.method == "POST":
        return httpx.Response(200, json={"id": "test-id-1"})
    return httpx.Response(200, json={"id": "test-id-1", "last_event": "delivered"})


def fake_client() -> httpx.Client:
    received.clear()
    return httpx.Client(transport=httpx.MockTransport(fake_server))


# the localhost guard


def test_localhost_is_allowed() -> None:
    assert is_localhost("http://localhost:4000")


def test_the_real_resend_api_is_refused() -> None:
    assert not is_localhost("https://api.resend.com")


def test_a_host_that_only_starts_with_localhost_is_refused() -> None:
    assert not is_localhost("http://localhost.evil.com")


def test_127_0_0_1_is_refused_because_it_is_not_the_word_localhost() -> None:
    assert not is_localhost("http://127.0.0.1:4000")


# the recipient guard


def test_resend_dev_is_allowed() -> None:
    assert is_allowed_recipient("delivered@resend.dev")


def test_example_com_is_allowed() -> None:
    assert is_allowed_recipient("ana@example.com")


def test_capital_letters_in_the_domain_are_allowed() -> None:
    assert is_allowed_recipient("ANA@EXAMPLE.COM")


def test_a_real_mail_domain_is_refused() -> None:
    assert not is_allowed_recipient("ana@gmail.com")


def test_a_subdomain_of_example_com_is_refused() -> None:
    assert not is_allowed_recipient("ana@sub.example.com")


def test_a_domain_that_only_contains_example_com_is_refused() -> None:
    assert not is_allowed_recipient("ana@example.com.evil.net")


# sending, against the fake server


def test_send_posts_to_the_emails_path() -> None:
    send_issue(fake_client(), URL, KEY, read_issue(ISSUE), "delivered@resend.dev")
    assert received[0].method == "POST"
    assert str(received[0].url) == "http://localhost:4000/emails"


def test_send_puts_the_key_in_a_bearer_header() -> None:
    send_issue(fake_client(), URL, KEY, read_issue(ISSUE), "delivered@resend.dev")
    assert received[0].headers["Authorization"] == "Bearer re_practice"


def test_send_sends_from_to_subject_and_text() -> None:
    send_issue(fake_client(), URL, KEY, read_issue(ISSUE), "delivered@resend.dev")
    body = json.loads(received[0].content)
    assert body["from"] == "onboarding@resend.dev"
    assert body["to"] == "delivered@resend.dev"
    assert body["subject"] == "The Steep Club opens Monday"
    assert "You joined our waitlist" in body["text"]


def test_the_text_has_no_placeholders_left() -> None:
    send_issue(fake_client(), URL, KEY, read_issue(ISSUE), "delivered@resend.dev")
    text = json.loads(received[0].content)["text"]
    assert "{{" not in text
    assert "Hi there," in text


def test_send_gives_back_the_status_code_and_the_id() -> None:
    reply = send_issue(fake_client(), URL, KEY, read_issue(ISSUE), "delivered@resend.dev")
    assert reply.status_code == 200
    assert reply.id == "test-id-1"


def test_get_email_gives_back_its_status() -> None:
    email = get_email(fake_client(), URL, KEY, "test-id-1")
    assert str(received[0].url) == "http://localhost:4000/emails/test-id-1"
    assert email.last_event == "delivered"


def test_a_server_that_is_not_localhost_gets_no_request() -> None:
    with pytest.raises(ValueError):
        send_issue(fake_client(), "https://api.resend.com", KEY, read_issue(ISSUE), "delivered@resend.dev")
    assert len(received) == 0


def test_a_refused_recipient_gets_no_request() -> None:
    with pytest.raises(ValueError):
        send_issue(fake_client(), URL, KEY, read_issue(ISSUE), "ana@gmail.com")
    assert len(received) == 0


# the command line; none of these reach a server


def test_send_one_without_to_exits_2() -> None:
    assert exit_code(["send-one", ISSUE]) == 2


def test_send_one_to_a_refused_recipient_exits_2() -> None:
    assert exit_code(["send-one", ISSUE, "--to", "ana@gmail.com"]) == 2


def test_send_one_to_a_server_that_is_not_localhost_exits_2(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("RESEND_API_URL", "https://api.resend.com")
    assert exit_code(["send-one", ISSUE, "--to", "delivered@resend.dev"]) == 2


def test_send_one_with_an_issue_that_fails_the_check_exits_1(tmp_path: Path) -> None:
    bad_issue = tmp_path / "bad-issue.md"
    bad_issue.write_text("no subject, no greeting, no footer", encoding="utf-8")
    assert exit_code(["send-one", str(bad_issue), "--to", "delivered@resend.dev"]) == 1
