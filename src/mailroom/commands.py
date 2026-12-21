import os
import sys
from datetime import date

import httpx

from mailroom.checks import check_issue
from mailroom.issue import read_issue
from mailroom.plan import PLAN_PATH, make_plan, write_plan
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
    print("       uv run mailroom import <signups file> [--run-date YYYY-MM-DD] [--strict]")
    print("       uv run mailroom check <issue file>")
    print("       uv run mailroom next-send [--run-date YYYY-MM-DD]")
    print("       uv run mailroom send <issue file> --dry-run [--run-date YYYY-MM-DD]")
    print("       uv run mailroom send-one <issue file> --to delivered@resend.dev")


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
        try:
            reply = send_issue(client, url, key, issue, to)
            print("status code:", reply.status_code)
            if reply.id is None:  # the server refused the email
                print("the server refused the email:", reply.message)
                sys.exit(1)
            print("id:", reply.id)
            email = get_email(client, url, key, reply.id)
            print("status:", email.last_event)
        except httpx.HTTPError:  # no server there, or it answered with an error
            print("Cannot get an answer from the mail server at " + url + ".")
            sys.exit(2)
        except ValueError as error:  # a guard said no
            print(error)
            sys.exit(2)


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
        result = load_subscribers("data/subscribers.csv", strict)
        if not strict or len(result.problems) == 0:  # a strict stop has no full count
            print("joined in the last", days, "days:", count_recent(result.subscribers, run_date, days))
        show_problems(result.problems)
    elif len(words) > 1 and words[1] == "subscribers":
        path = "data/subscribers.csv"
        if len(words) > 2:
            path = words[2]
        result = load_subscribers(path, strict)
        if not strict or len(result.problems) == 0:
            show_subscribers(result.subscribers)
        show_problems(result.problems)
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
        if "--dry-run" not in words:
            print("send cannot send yet; add --dry-run to write the plan only.")
            sys.exit(2)
        run_date = get_run_date()
        issue = read_issue(words[2])
        problems = check_issue(issue)
        if len(problems) > 0:  # a failing issue writes no plan
            for problem in problems:
                print(problem)
            sys.exit(1)
        result = load_subscribers("data/subscribers.csv", strict)
        show_problems(result.problems)  # bad rows stop here, before any plan
        plan = make_plan(issue, result.subscribers, run_date)
        write_plan(plan)
        print("wrote", PLAN_PATH + ":", len(result.subscribers), "entries")
    elif len(words) == 2 and words[1] == "send-one":  # no file was typed
        print("send-one needs an issue file, like issues/issue-01.md.")
        sys.exit(2)
    elif len(words) > 2 and words[1] == "send-one":
        send_one(words[2])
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
