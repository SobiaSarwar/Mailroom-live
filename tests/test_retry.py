import asyncio
import json
import time

import httpx
import pytest

from mailroom.issue import read_issue
from mailroom.plan import Entry, make_entries
from mailroom.send_all import send_plan, send_plan_at_once
from mailroom.sending import RETRY_WAITS, send_issue
from mailroom.subscribers import read_subscribers

ISSUE = "issues/issue-01.md"
URL = "http://localhost:4000"
KEY = "re_practice"
TO = "delivered@resend.dev"
NO_WAITS = [0.0, 0.0]  # still 3 tries, but the tests do not sleep

# every request a fake server got, so a test can count the tries
received: list[httpx.Request] = []


def plan_entries() -> list[Entry]:
    subscribers = read_subscribers("data/subscribers.csv").subscribers
    return make_entries(read_issue(ISSUE), subscribers)


def tries_for(to: str) -> int:
    count = 0
    for request in received:
        if json.loads(request.content)["to"] == to:
            count = count + 1
    return count


def accepted(to: str) -> httpx.Response:
    return httpx.Response(200, json={"id": "id-" + to})


def busy(status_code: int) -> httpx.Response:
    body = {"statusCode": status_code, "name": "busy", "message": "Try again later."}
    return httpx.Response(status_code, json=body)


def fails_twice_with_503(request: httpx.Request) -> httpx.Response:
    # each address gets a 503 on its first two tries, then a 200
    received.append(request)
    to = json.loads(request.content)["to"]
    if tries_for(to) <= 2:
        return busy(503)
    return accepted(to)


def always_503(request: httpx.Request) -> httpx.Response:
    received.append(request)
    return busy(503)


def fails_once_with_429(request: httpx.Request) -> httpx.Response:
    received.append(request)
    to = json.loads(request.content)["to"]
    if tries_for(to) == 1:
        return busy(429)
    return accepted(to)


def fails_once_with_500(request: httpx.Request) -> httpx.Response:
    received.append(request)
    to = json.loads(request.content)["to"]
    if tries_for(to) == 1:
        return busy(500)
    return accepted(to)


def refuses_with_422(request: httpx.Request) -> httpx.Response:
    received.append(request)
    body = {"statusCode": 422, "name": "validation_error", "message": "Missing `subject` field."}
    return httpx.Response(422, json=body)


def refuses_with_409(request: httpx.Request) -> httpx.Response:
    received.append(request)
    body = {"statusCode": 409, "name": "invalid_idempotent_request", "message": "Same key, other body."}
    return httpx.Response(409, json=body)


def no_connection_twice(request: httpx.Request) -> httpx.Response:
    received.append(request)
    to = json.loads(request.content)["to"]
    if tries_for(to) <= 2:
        raise httpx.ConnectError("No connection could be made", request=request)
    return accepted(to)


def times_out_once(request: httpx.Request) -> httpx.Response:
    received.append(request)
    to = json.loads(request.content)["to"]
    if tries_for(to) == 1:
        raise httpx.ReadTimeout("The read operation timed out", request=request)
    return accepted(to)


def never_connects(request: httpx.Request) -> httpx.Response:
    received.append(request)
    raise httpx.ConnectError("No connection could be made", request=request)


def client_for(handler: httpx.MockTransport) -> httpx.Client:
    received.clear()
    return httpx.Client(transport=handler)


def send_one(handler: httpx.MockTransport, waits: list[float] = NO_WAITS) -> int:
    # sends issue-01 to TO and gives back the last status code
    reply = send_issue(client_for(handler), URL, KEY, read_issue(ISSUE), TO, waits)
    return reply.status_code


# the idempotency key


def test_the_key_is_the_issue_file_name_a_slash_and_the_address() -> None:
    assert plan_entries()[0]["key"] == "issue-01/ayesha.khan@example.com"


def test_every_email_in_the_plan_has_its_own_key() -> None:
    keys: list[str] = []
    for entry in plan_entries():
        keys.append(entry["key"])
    assert len(set(keys)) == 24


def test_send_one_puts_the_key_in_the_idempotency_key_header() -> None:
    send_one(httpx.MockTransport(fails_once_with_500))
    assert received[0].headers["Idempotency-Key"] == "issue-01/delivered@resend.dev"


def test_a_retry_sends_the_same_key_again() -> None:
    send_one(httpx.MockTransport(fails_once_with_500))
    assert received[0].headers["Idempotency-Key"] == received[1].headers["Idempotency-Key"]


def test_send_plan_puts_each_emails_key_in_its_header() -> None:
    send_plan(client_for(httpx.MockTransport(fails_once_with_500)), URL, KEY, plan_entries(), 0, NO_WAITS)
    assert received[0].headers["Idempotency-Key"] == "issue-01/ayesha.khan@example.com"


# what is retried: only what can succeed later


def test_a_503_is_retried_and_the_third_try_is_sent() -> None:
    assert send_one(httpx.MockTransport(fails_twice_with_503)) == 200
    assert len(received) == 3


def test_a_429_is_retried() -> None:
    assert send_one(httpx.MockTransport(fails_once_with_429)) == 200
    assert len(received) == 2


def test_a_500_is_retried() -> None:
    assert send_one(httpx.MockTransport(fails_once_with_500)) == 200
    assert len(received) == 2


def test_no_connection_is_retried() -> None:
    assert send_one(httpx.MockTransport(no_connection_twice)) == 200
    assert len(received) == 3


def test_a_timeout_is_retried() -> None:
    assert send_one(httpx.MockTransport(times_out_once)) == 200
    assert len(received) == 2


def test_a_422_is_tried_only_once() -> None:
    assert send_one(httpx.MockTransport(refuses_with_422)) == 422
    assert len(received) == 1


def test_a_409_is_tried_only_once() -> None:
    assert send_one(httpx.MockTransport(refuses_with_409)) == 409
    assert len(received) == 1


# at most 3 tries


def test_three_503s_stop_after_3_tries_and_keep_the_last_answer() -> None:
    results = send_plan(client_for(httpx.MockTransport(always_503)), URL, KEY, plan_entries()[:1], 0, NO_WAITS)
    assert len(received) == 3
    assert results[0].status_code == 503
    assert results[0].id is None
    assert results[0].message == "Try again later."


def test_no_connection_3_times_still_stops_with_a_connect_error() -> None:
    with pytest.raises(httpx.ConnectError):
        send_one(httpx.MockTransport(never_connects))
    assert len(received) == 3


def test_after_three_503s_the_rest_of_the_plan_is_still_sent() -> None:
    send_plan(client_for(httpx.MockTransport(always_503)), URL, KEY, plan_entries()[:2], 0, NO_WAITS)
    assert tries_for("tom.becker@example.com") == 3


# growing waits


def test_the_waits_are_1_second_then_2_seconds() -> None:
    assert RETRY_WAITS == [1.0, 2.0]


def test_the_waits_happen_between_the_tries() -> None:
    start = time.perf_counter()
    send_one(httpx.MockTransport(always_503), [0.1, 0.2])
    assert time.perf_counter() - start >= 0.1 + 0.2


# at once retries the same way


def test_at_once_retries_each_email_until_it_is_sent() -> None:
    received.clear()
    client = httpx.AsyncClient(transport=httpx.MockTransport(fails_twice_with_503))
    results = asyncio.run(send_plan_at_once(client, URL, KEY, plan_entries(), 0, 5, NO_WAITS))
    assert len(received) == 24 * 3
    for result in results:
        assert result.status_code == 200
