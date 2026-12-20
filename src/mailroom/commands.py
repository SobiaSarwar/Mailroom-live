import sys
from datetime import date

from mailroom.checks import check_issue
from mailroom.issue import read_issue
from mailroom.send_date import next_send
from mailroom.signups import check_signups
from mailroom.subscribers import (
    count_consent,
    count_emails,
    count_group,
    count_recent,
    read_subscribers,
)


def show_subscribers(path: str) -> None:
    subscribers = read_subscribers(path)
    print("subscribers:", count_emails(subscribers))

    groups: list[str] = []  # each group name, once
    for subscriber in subscribers:
        if subscriber.group not in groups:
            groups.append(subscriber.group)

    print("groups:", len(groups))
    for group in groups:
        print(group, count_group(subscribers, group))

    print("gave consent:", count_consent(subscribers))


def show_import(path: str, run_date: date) -> None:
    for signup in check_signups(path, run_date):
        if signup.accepted:
            print("accepted", signup.first_name)
        else:
            print("rejected", signup.first_name + ":", signup.reason)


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
        return date.fromisoformat(given)
    return date.today()


def show_usage() -> None:
    print("Usage: uv run mailroom subscribers [file]")
    print("       uv run mailroom subscribers --since-days N [--run-date YYYY-MM-DD]")
    print("       uv run mailroom import <signups file> [--run-date YYYY-MM-DD]")
    print("       uv run mailroom check <issue file>")
    print("       uv run mailroom next-send [--run-date YYYY-MM-DD]")


def main() -> None:
    # sys.argv holds the words typed after "uv run": program, command, path
    if len(sys.argv) > 1 and sys.argv[1] == "subscribers" and "--since-days" in sys.argv:
        given_days = option("--since-days")
        if given_days is None:  # no number was typed after --since-days
            show_usage()
            return
        days = int(given_days)
        subscribers = read_subscribers("data/subscribers.csv")
        print("joined in the last", days, "days:", count_recent(subscribers, get_run_date(), days))
    elif len(sys.argv) > 1 and sys.argv[1] == "subscribers":
        if len(sys.argv) > 2:
            show_subscribers(sys.argv[2])
        else:
            show_subscribers("data/subscribers.csv")
    elif len(sys.argv) > 1 and sys.argv[1] == "next-send":
        print("next send:", next_send(get_run_date()))
    elif len(sys.argv) > 2 and sys.argv[1] == "import":
        show_import(sys.argv[2], get_run_date())
    elif len(sys.argv) > 2 and sys.argv[1] == "check":
        problems = check_issue(read_issue(sys.argv[2]))
        if len(problems) == 0:
            print("OK")
        else:
            for problem in problems:
                print(problem)
            sys.exit(1)  # exit code 1 tells the shell that the check failed
    else:
        show_usage()
