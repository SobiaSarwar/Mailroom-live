import httpx
import pytest

from mailroom.commands import deliver
from mailroom.issue import read_issue
from mailroom.sending import send_issue

ISSUE = "issues/issue-01.md"
URL = "http://localhost:4000"
KEY = "re_practice"
TO = "delivered@resend.dev"

# every request a fake server got, so a test can count them
received: list[httpx.Request] = []


def refuses_with_422(request: httpx.Request) -> httpx.Response:
    received.append(request)
    body = {"statusCode": 422, "name": "validation_error", "message": "Missing `subject` field."}
    return httpx.Response(422, json=body)


def refuses_the_key(request: httpx.Request) -> httpx.Response:
    # the real service answers 401 to a wrong key; the practice server never checks it
    received.append(request)
    body = {"statusCode": 401, "name": "validation_error", "message": "API key is invalid"}
    return httpx.Response(401, json=body)


def does_not_know_the_id(request: httpx.Request) -> httpx.Response:
    # accepts the email, then does not know its id
    received.append(request)
    if request.method == "POST":
        return httpx.Response(200, json={"id": "test-id-1"})
    body = {"statusCode": 404, "name": "not_found", "message": "Email not found"}
    return httpx.Response(404, json=body)


def is_switched_off(request: httpx.Request) -> httpx.Response:
    # what httpx raises when nothing listens on the port
    raise httpx.ConnectError("No connection could be made", request=request)


def client_for(server: httpx.MockTransport) -> httpx.Client:
    received.clear()
    return httpx.Client(transport=server)


def deliver_exit_code(server: httpx.MockTransport) -> int | str | None:
    # run deliver against a fake server; 0 means it finished normally
    try:
        deliver(client_for(server), URL, KEY, read_issue(ISSUE), TO)
    except SystemExit as stop:
        return stop.code
    return 0


# 422: the server refused the email


def test_a_422_gives_back_the_servers_message_field() -> None:
    client = client_for(httpx.MockTransport(refuses_with_422))
    reply = send_issue(client, URL, KEY, read_issue(ISSUE), TO)
    assert reply.status_code == 422
    assert reply.id is None
    assert reply.message == "Missing `subject` field."


def test_a_422_prints_the_status_code_and_the_servers_message_and_exits_1(
    capsys: pytest.CaptureFixture[str],
) -> None:
    assert deliver_exit_code(httpx.MockTransport(refuses_with_422)) == 1
    assert capsys.readouterr().out == (
        "status code: 422\n"
        "the server refused the email: Missing `subject` field.\n"
    )


def test_a_422_is_never_retried() -> None:
    deliver_exit_code(httpx.MockTransport(refuses_with_422))
    assert len(received) == 1


# 404: the server does not know the id


def test_a_404_says_the_id_is_unknown_and_exits_1(capsys: pytest.CaptureFixture[str]) -> None:
    assert deliver_exit_code(httpx.MockTransport(does_not_know_the_id)) == 1
    printed = capsys.readouterr().out.splitlines()
    assert printed[-1] == "The server does not know an email with id test-id-1."


# no connection: the practice server is not running


def test_no_connection_says_the_practice_server_is_not_running_and_exits_2(
    capsys: pytest.CaptureFixture[str],
) -> None:
    assert deliver_exit_code(httpx.MockTransport(is_switched_off)) == 2
    assert capsys.readouterr().out == (
        "The practice server is not running at http://localhost:4000. "
        "Start it in its own terminal, then try again.\n"
    )


# 401: the real service did not accept the key


def test_a_401_says_the_key_was_not_accepted_and_exits_1(capsys: pytest.CaptureFixture[str]) -> None:
    assert deliver_exit_code(httpx.MockTransport(refuses_the_key)) == 1
    printed = capsys.readouterr().out.splitlines()
    assert printed[-1] == "The server did not accept the key (401)."


def test_a_401_is_never_retried() -> None:
    deliver_exit_code(httpx.MockTransport(refuses_the_key))
    assert len(received) == 1
