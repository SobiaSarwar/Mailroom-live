import asyncio
import os
import sys
import time
from datetime import date
from typing import NoReturn

import httpx

from pydantic import ValidationError

from mailroom.checks import check_issue
from mailroom.guard import ToolCall, blocked_reasons
from mailroom.issue import Issue, read_issue
from mailroom.plan import PLAN_PATH, Entry, make_entries, make_plan, write_plan
from mailroom.report import SENT_PATH, count_by_group, failures, read_sent, write_sent
from mailroom.send_all import send_plan, send_plan_at_once_with_new_client
from mailroom.send_date import next_send
from mailroom.sending import get_email, send_issue
from mailroom.signups import read_signups
from mailroom.subscribers import (
    Problem,
    ReadResult,
    Subscriber,
    count_consent,
    count_emails,
    count_group,
    count_recent,
    read_subscribers,
)


def load_subscribers(path: str, strict: bool) -> ReadResult:
    try:
        return read_subscribers(path, strict)
    except UnicodeDecodeError:  # also a ValueError, so main() must get it first
        raise
    except ValueError as error:  # the wrong columns
        print(error)
        sys.exit(2)


def load_signups(path: str, run_date: date, strict: bool) -> ReadResult:
    try:
        return read_signups(path, run_date, strict)
    except UnicodeDecodeError:  # also a ValueError, so main() must get it first
        raise
    except ValueError as error:  # the wrong columns
        print(error)
        sys.exit(2)


def show_problems(problems: list[Problem]) -> None:
    # prints every problem; exit code 1 tells the shell that some data is bad
    for problem in problems:
        print("row " + str(problem.row) + ", " + problem.field + ": " + problem.message)
    if len(problems) > 0:
        sys.exit(1)


def show_subscribers(subscribers: list[Subscriber]) -> None:
    print("subscribers:", count_emails(subscribers))

    groups: list[str] = []  # each group name, once
    for subscriber in subscribers:
        if subscriber.group not in groups:
            groups.append(subscriber.group)

    print("groups:", len(groups))
    for group in groups:
        print(group, count_group(subscribers, group))

    print("gave consent:", count_consent(subscribers))


def option(name: str) -> str | None:
    # the word after name in sys.argv, or None if name was not typed
    if name in sys.argv:
        position = sys.argv.index(name)
        if position + 1 < len(sys.argv):
            return sys.argv[position + 1]
    return None


def get_subscribers_path() -> str:
    # the file after --subscribers, or data/subscribers.csv if it was not typed
    if "--subscribers" not in sys.argv:
        return "data/subscribers.csv"
    given = option("--subscribers")
    if given is None or given.startswith("--"):  # no file was typed after it
        print("--subscribers needs a file, like data/subscribers.csv.")
        sys.exit(2)
    return given


def get_run_date() -> date:
    # only the command line reads today's date; the logic gets it passed in
    given = option("--run-date")
    if given is not None:
        try:
            return date.fromisoformat(given)
        except ValueError:  # not a date
            print("The run date must look like 2026-12-20, not " + given + ".")
            sys.exit(2)
    if "--run-date" in sys.argv:  # typed, but with nothing after it
        print("--run-date needs a date, like 2026-12-20.")
        sys.exit(2)
    return date.today()


def show_usage() -> None:
    print("Usage: uv run mailroom subscribers [file] [--strict]")
    print("       uv run mailroom subscribers --since-days N [--run-date YYYY-MM-DD] [--strict]")
    print("       (subscribers, send and report read data/subscribers.csv, or the file after --subscribers)")
    print("       uv run mailroom import <signups file> [--run-date YYYY-MM-DD] [--strict]")
    print("       uv run mailroom check <issue file>")
    print("       uv run mailroom next-send [--run-date YYYY-MM-DD]")
    print("       uv run mailroom send <issue file> --dry-run [--run-date YYYY-MM-DD]")
    print("       uv run mailroom send <issue file> [--latency 0.3] [--at-once 5] [--run-date YYYY-MM-DD]")
    print("       uv run mailroom send-one <issue file> --to delivered@resend.dev")
    print("       uv run mailroom report [sent file]")
    print("       uv run mailroom guard < tool-call.json")


def send_one(path: str) -> None:
    to = option("--to")
    if to is None:
        print("send-one needs --to and an address, like --to delivered@resend.dev.")
        sys.exit(2)
    issue = read_issue(path)
    problems = check_issue(issue)
    if len(problems) > 0:  # a failing issue is never sent
        for problem in problems:
            print(problem)
        sys.exit(1)

    # the address and the key come from the environment, never from the code
    url = os.environ.get("RESEND_API_URL", "http://localhost:4000")
    key = os.environ.get("RESEND_API_KEY", "re_practice")
    with httpx.Client() as client:
        deliver(client, url, key, issue, to)


def deliver(client: httpx.Client, url: str, key: str, issue: Issue, to: str) -> None:
    # the client comes in, so a test can hand it a fake server
    email_id = ""  # set once the server gives one, so the 404 message can name it
    try:
        reply = send_issue(client, url, key, issue, to)
        print("status code:", reply.status_code)
        # each refusal on purpose; a 4xx is never retried, the same request would fail the same way
        if reply.status_code == 401:
            print("The server did not accept the key (401).")
            sys.exit(1)
        if reply.id is None:  # for example a 422: the email itself is wrong
            print("the server refused the email:", reply.message)
            sys.exit(1)
        email_id = reply.id
        print("id:", email_id)
        email = get_email(client, url, key, email_id)
        print("status:", email.last_event)
    # ConnectError and HTTPStatusError are both kinds of HTTPError, so they come first
    except httpx.ConnectError:  # nothing listens at that address
        not_running(url)
    except httpx.HTTPStatusError as error:  # the server answered 4xx or 5xx to the GET
        if error.response.status_code == 404:
            print("The server does not know an email with id " + email_id + ".")
        else:
            print("The mail server answered", error.response.status_code, "when asked for the email.")
        sys.exit(1)
    except httpx.HTTPError:  # any other trouble reaching the server, such as a timeout
        print("Cannot get an answer from the mail server at " + url + ".")
        sys.exit(2)
    except ValueError as error:  # a guard said no
        print(error)
        sys.exit(2)


def not_running(url: str) -> NoReturn:
    # NoReturn tells pyright this function always ends the program
    print("The practice server is not running at " + url + ". Start it in its own terminal, then try again.")
    sys.exit(2)


def get_latency() -> float:
    # seconds to wait before each request; 0 when --latency is not typed
    if "--latency" not in sys.argv:
        return 0
    given = option("--latency")
    try:
        if given is not None and float(given) >= 0:
            return float(given)
    except ValueError:  # not a number
        pass
    print("--latency needs a number of seconds, like 0.3.")
    sys.exit(2)


def get_at_once() -> int | None:
    # how many requests may run together; None means one by one
    if "--at-once" not in sys.argv:
        return None
    given = option("--at-once")
    try:
        if given is not None and int(given) >= 1:
            return int(given)
    except ValueError:  # not a whole number
        pass
    print("--at-once needs a whole number of 1 or more, like 5.")
    sys.exit(2)


def send_whole_plan(entries: list[Entry], latency: float, at_once: int | None) -> None:
    # the address and the key come from the environment, never from the code
    url = os.environ.get("RESEND_API_URL", "http://localhost:4000")
    key = os.environ.get("RESEND_API_KEY", "re_practice")
    start = time.perf_counter()
    try:
        if at_once is None:
            with httpx.Client() as client:
                results = send_plan(client, url, key, entries, latency)
        else:
            results = asyncio.run(send_plan_at_once_with_new_client(url, key, entries, latency, at_once))
    except httpx.ConnectError:  # nothing listens at that address
        not_running(url)
    except httpx.HTTPError:  # any other trouble reaching the server, such as a timeout
        print("Cannot get an answer from the mail server at " + url + ".")
        sys.exit(2)
    except ValueError as error:  # a guard said no, before any request
        print(error)
        sys.exit(2)
    seconds = time.perf_counter() - start
    write_sent(results)  # outbox/sent.json, for the report

    refused = 0
    for result in results:  # in the plan's order, however they finished
        if result.id is None:  # refused, or still failing after 3 tries
            print(result.to + ":", result.status_code, result.message)
            refused = refused + 1
        else:
            print(result.to + ":", result.status_code, result.id)
    print("sent", len(results), "emails in", round(seconds, 1), "seconds")
    if refused > 0:
        sys.exit(1)


def show_report(path: str) -> None:
    # how many emails each group got, then every failure; exits 1 if any failed
    try:
        records = read_sent(path)
    except ValueError:  # not JSON, not a list, or a record with the wrong shape
        print("The file " + path + " is not a list of sent emails.")
        sys.exit(2)
    subscribers = load_subscribers(get_subscribers_path(), False).subscribers
    counts = count_by_group(records, subscribers)
    for group in sorted(counts):
        print(group + ":", counts[group])
    failed = failures(records)
    if len(failed) == 0:
        print("failures: none")
        return
    for record in failed:
        print("failed:", record.to, record.status)
    sys.exit(1)


def guard() -> NoReturn:
    # a Claude Code hook: the tool call comes in as JSON on standard input
    # exit 2 blocks the tool, and what goes to standard error tells Claude why
    try:
        call = ToolCall.model_validate_json(sys.stdin.read())
        reasons = blocked_reasons(call)
    except ValidationError:  # not JSON, or not the shape we expect: block to be safe
        print("Mailroom guard could not read the tool call, so it is blocked.", file=sys.stderr)
        sys.exit(2)
    if len(reasons) > 0:
        for reason in reasons:
            print(reason, file=sys.stderr)
        sys.exit(2)
    sys.exit(0)


def run_command(words: list[str], strict: bool) -> None:
    # words holds what was typed: program, command, path
    if len(words) > 1 and words[1] == "subscribers" and "--since-days" in words:
        given_days = option("--since-days")
        if given_days is None:  # no number was typed after --since-days
            print("--since-days needs a whole number, like 30.")
            sys.exit(2)
        try:
            days = int(given_days)
        except ValueError:  # not a whole number
            print("--since-days needs a whole number, not " + given_days + ".")
            sys.exit(2)
        run_date = get_run_date()
        result = load_subscribers(get_subscribers_path(), strict)
        if not strict or len(result.problems) == 0:  # a strict stop has no full count
            print("joined in the last", days, "days:", count_recent(result.subscribers, run_date, days))
        show_problems(result.problems)
    elif len(words) > 1 and words[1] == "subscribers":
        path = get_subscribers_path()
        if len(words) > 2 and not words[2].startswith("--"):  # a file typed straight after
            path = words[2]
        result = load_subscribers(path, strict)
        if not strict or len(result.problems) == 0:
            show_subscribers(result.subscribers)
        show_problems(result.problems)
    elif len(words) > 1 and words[1] == "guard":
        guard()
    elif len(words) > 1 and words[1] == "next-send":
        print("next send:", next_send(get_run_date()))
    elif len(words) == 2 and words[1] == "import":  # no file was typed
        print("import needs a file, like data/new-signups.csv.")
        sys.exit(2)
    elif len(words) > 2 and words[1] == "import":
        result = load_signups(words[2], get_run_date(), strict)
        if not strict or len(result.problems) == 0:
            for subscriber in result.subscribers:
                print("accepted", subscriber.first_name)
        show_problems(result.problems)
    elif len(words) > 2 and words[1] == "send":
        latency = get_latency()  # badly typed options stop before anything else
        at_once = get_at_once()
        run_date = get_run_date()
        issue = read_issue(words[2])
        problems = check_issue(issue)
        if len(problems) > 0:  # a failing issue writes no plan and sends nothing
            for problem in problems:
                print(problem)
            sys.exit(1)
        result = load_subscribers(get_subscribers_path(), strict)
        show_problems(result.problems)  # bad rows stop here, before any plan
        if "--dry-run" in words:
            plan = make_plan(issue, result.subscribers, run_date)
            write_plan(plan)
            print("wrote", PLAN_PATH + ":", len(result.subscribers), "entries")
        else:
            send_whole_plan(make_entries(issue, result.subscribers), latency, at_once)
    elif len(words) == 2 and words[1] == "send-one":  # no file was typed
        print("send-one needs an issue file, like issues/issue-01.md.")
        sys.exit(2)
    elif len(words) > 2 and words[1] == "send-one":
        send_one(words[2])
    elif len(words) > 1 and words[1] == "report":
        path = SENT_PATH
        if len(words) > 2 and not words[2].startswith("--"):
            path = words[2]
        show_report(path)
    elif len(words) > 2 and words[1] == "check":
        problems = check_issue(read_issue(words[2]))
        if len(problems) == 0:
            print("OK")
        else:
            for problem in problems:
                print(problem)
            sys.exit(1)  # exit code 1 tells the shell that the check failed
    else:
        show_usage()


def main() -> None:
    words: list[str] = []  # everything typed except --strict, so it can go anywhere
    for word in sys.argv:
        if word != "--strict":
            words.append(word)

    # a mistake that stops everything: one plain sentence and exit code 2
    try:
        run_command(words, "--strict" in sys.argv)
    except OSError as error:  # no such file, or it is a folder
        print("Cannot find or open the file " + str(error.filename) + ".")
        sys.exit(2)
    except UnicodeDecodeError:  # for example a spreadsheet instead of a CSV
        print("The file is not a plain text file.")
        sys.exit(2)
