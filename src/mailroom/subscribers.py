from dataclasses import dataclass
from datetime import date, timedelta


@dataclass
class Subscriber:
    first_name: str
    last_name: str
    email: str
    group: str
    joined_on: date
    consent: str  # how they gave consent; empty means no consent


def read_subscribers(path: str) -> list[Subscriber]:
    with open(path) as file:
        contents: str = file.read()
    subscribers: list[Subscriber] = []
    for line in contents.splitlines()[1:]:  # [1:] skips the header
        fields = line.split(",")
        subscribers.append(
            Subscriber(
                first_name=fields[0],
                last_name=fields[1],
                email=fields[2],
                group=fields[3],
                joined_on=date.fromisoformat(fields[4]),
                consent=fields[5],
            )
        )
    return subscribers


def count_emails(subscribers: list[Subscriber]) -> int:
    return len(subscribers)


def count_group(subscribers: list[Subscriber], group: str) -> int:
    count = 0
    for subscriber in subscribers:
        if subscriber.group == group:
            count = count + 1
    return count


def count_consent(subscribers: list[Subscriber]) -> int:
    count = 0
    for subscriber in subscribers:
        if subscriber.consent != "":
            count = count + 1
    return count


def count_recent(subscribers: list[Subscriber], run_date: date, days: int) -> int:
    # run_date is passed in: the logic never reads today's date itself
    start = run_date - timedelta(days=days)  # joining on this day counts
    count = 0
    for subscriber in subscribers:
        if start <= subscriber.joined_on <= run_date:
            count = count + 1
    return count
