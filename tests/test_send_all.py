import asyncio
import json
import time

import httpx
import pytest

from mailroom.issue import read_issue
from mailroom.plan import Entry, make_entries
from mailroom.send_all import EmailResult, send_plan, send_plan_at_once
from mailroom.subscribers import read_subscribers
from test_commands import exit_code

ISSUE = "issues/issue-01.md"
URL = "http://localhost:4000"
KEY = "re_practice"
RUN_DATE = ["--run-date", "2026-12-07"]

# every address a fake server got, in the order the requests arrived
received: list[str] = []
# every address the at-once fake server answered, in the order the answers finished
finished: list[str] = []
# how many requests are inside the fake server right now, and the most at one moment
running = {"now": 0, "most": 0}


def plan_entries() -> list[Entry]:
    # the real plan: 24 emails, ayesha.khan@example.com first
    subscribers = read_subscribers("data/subscribers.csv").subscribers
    return make_entries(read_issue(ISSUE), subscribers)


def addresses(results: list[EmailResult]) -> list[str]:
    found: list[str] = []
    for result in results:
        found.append(result.to)
    return found


def plan_addresses() -> list[str]:
    found: list[str] = []
    for entry in plan_entries():
        found.append(entry["to"])
    return found


# read once: reading files inside a fake server would block the others while it reads
PLAN_ADDRESSES = plan_addresses()


def accepts(request: httpx.Request) -> httpx.Response:
    # one by one: answers at once, with an id made from the address
    to = json.loads(request.content)["to"]
    received.append(to)
    return httpx.Response(200, json={"id": "id-" + to})


def refuses_one(request: httpx.Request) -> httpx.Response:
    # refuses the second subscriber's email, accepts the rest
    to = json.loads(request.content)["to"]
    received.append(to)
    if to == PLAN_ADDRESSES[1]:
        body = {"statusCode": 422, "name": "validation_error", "message": "Invalid `to` field."}
        return httpx.Response(422, json=body)
    return httpx.Response(200, json={"id": "id-" + to})


async def later_ones_answer_first(request: httpx.Request) -> httpx.Response:
    # the further down the plan, the faster the answer, so answers arrive out of order
    to = json.loads(request.content)["to"]
    received.append(to)
    running["now"] = running["now"] + 1
    running["most"] = max(running["most"], running["now"])
    position = PLAN_ADDRESSES.index(to)
    await asyncio.sleep((24 - position) * 0.002)
    running["now"] = running["now"] - 1
    finished.append(to)
    return httpx.Response(200, json={"id": "id-" + to})


def client_for(server: httpx.MockTransport) -> httpx.Client:
    received.clear()
    return httpx.Client(transport=server)


def send_at_once(entries: list[Entry], at_once: int, latency: float = 0) -> list[EmailResult]:
    received.clear()
    finished.clear()
    running["now"] = 0
    running["most"] = 0
    client = httpx.AsyncClient(transport=httpx.MockTransport(later_ones_answer_first))
    return asyncio.run(send_plan_at_once(client, URL, KEY, entries, latency, at_once))


# one by one


def test_one_by_one_sends_every_email_in_the_plans_order() -> None:
    results = send_plan(client_for(httpx.MockTransport(accepts)), URL, KEY, plan_entries(), 0)
    assert received == plan_addresses()
    assert addresses(results) == plan_addresses()
    assert results[0].id == "id-ayesha.khan@example.com"


def test_one_by_one_waits_the_latency_before_each_request() -> None:
    entries = plan_entries()[:10]
    start = time.perf_counter()
    send_plan(client_for(httpx.MockTransport(accepts)), URL, KEY, entries, 0.02)
    assert time.perf_counter() - start >= 10 * 0.02


def test_a_refused_email_is_not_retried_and_the_rest_are_still_sent() -> None:
    results = send_plan(client_for(httpx.MockTransport(refuses_one)), URL, KEY, plan_entries(), 0)
    assert len(received) == 24  # one request per email: the refused one was not tried again
    assert results[1].status_code == 422
    assert results[1].id is None
    assert results[1].message == "Invalid `to` field."
    assert results[2].id is not None


def test_every_guard_runs_before_any_request() -> None:
    entries = plan_entries()
    entries[5] = {"to": "sara.ali@gmail.com", "subject": "Hi", "text": "Hi"}
    with pytest.raises(ValueError):
        send_plan(client_for(httpx.MockTransport(accepts)), URL, KEY, entries, 0)
    assert len(received) == 0  # not even the first five went out


# many at once, with a limit


def test_at_once_keeps_the_plans_order_when_later_emails_answer_first() -> None:
    results = send_at_once(plan_entries(), 5)
    assert finished != plan_addresses()  # the fake server really did answer out of order
    assert addresses(results) == plan_addresses()
    assert results[0].id == "id-ayesha.khan@example.com"


def test_at_once_5_never_runs_more_than_5() -> None:
    results = send_at_once(plan_entries(), 5)
    assert len(results) == 24
    assert running["most"] == 5


def test_at_once_1_never_runs_more_than_1() -> None:
    send_at_once(plan_entries(), 1)
    assert running["most"] == 1


def test_at_once_runs_every_guard_before_any_request() -> None:
    entries = plan_entries()
    entries[5] = {"to": "sara.ali@gmail.com", "subject": "Hi", "text": "Hi"}
    with pytest.raises(ValueError):
        send_at_once(entries, 5)
    assert len(received) == 0


# the command line; none of these reach a server


def test_at_once_0_exits_2(capsys: pytest.CaptureFixture[str]) -> None:
    assert exit_code(["send", ISSUE, "--at-once", "0"] + RUN_DATE) == 2
    assert capsys.readouterr().out == "--at-once needs a whole number of 1 or more, like 5.\n"


def test_a_latency_that_is_not_a_number_exits_2(capsys: pytest.CaptureFixture[str]) -> None:
    assert exit_code(["send", ISSUE, "--latency", "slow"] + RUN_DATE) == 2
    assert capsys.readouterr().out == "--latency needs a number of seconds, like 0.3.\n"


def test_send_with_no_server_running_exits_2(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setenv("RESEND_API_URL", "http://localhost:4999")  # nothing runs there
    assert exit_code(["send", ISSUE] + RUN_DATE) == 2
    assert capsys.readouterr().out == (
        "The practice server is not running at http://localhost:4999. "
        "Start it in its own terminal, then try again.\n"
    )
