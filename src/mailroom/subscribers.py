from datetime import date, timedelta
from typing import Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class Subscriber(BaseModel):
    # Pydantic checks every value when a Subscriber is made
    model_config = ConfigDict(str_strip_whitespace=True)  # only spaces counts as empty

    first_name: str
    last_name: str
    email: EmailStr
    group: Literal["tea-curious", "gift-buyers", "daily-drinkers"]
    joined_on: date
    consent: str = Field(min_length=1)  # how they gave consent; never empty


def parse_subscriber(line: str) -> Subscriber:
    # one line of a subscribers file; raises ValueError if the line is not valid
    fields = line.split(",")
    if len(fields) != 6:
        raise ValueError("expected 6 columns, found " + str(len(fields)))
    group = fields[3].lower().replace(" ", "-")  # "Gift Buyers" becomes "gift-buyers"
    return Subscriber.model_validate(
        {
            "first_name": fields[0],
            "last_name": fields[1],
            "email": fields[2],
            "group": group,
            "joined_on": fields[4],
            "consent": fields[5],
        }
    )


def read_subscribers(path: str) -> list[Subscriber]:
    with open(path) as file:
        contents: str = file.read()
    subscribers: list[Subscriber] = []
    for line in contents.splitlines()[1:]:  # [1:] skips the header
        subscribers.append(parse_subscriber(line))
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
