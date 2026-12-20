from dataclasses import dataclass
from datetime import date, timedelta
from typing import Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field, ValidationError

HEADER = "first_name,last_name,email,group,joined_on,consent"


class Subscriber(BaseModel):
    # Pydantic checks every value when a Subscriber is made
    model_config = ConfigDict(str_strip_whitespace=True)  # only spaces counts as empty

    first_name: str
    last_name: str
    email: EmailStr
    group: Literal["tea-curious", "gift-buyers", "daily-drinkers"]
    joined_on: date
    consent: str = Field(min_length=1)  # how they gave consent; never empty


@dataclass
class Problem:
    row: int  # the line in the file; the header is row 1
    field: str  # the column with the bad value
    message: str


@dataclass
class ReadResult:
    subscribers: list[Subscriber]  # the good ones
    problems: list[Problem]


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


def check_row(line: str, row: int) -> ReadResult:
    # one good subscriber, or every problem the model finds in this row
    try:
        subscriber = parse_subscriber(line)
    except ValidationError as error:  # the model found one or more bad values
        problems: list[Problem] = []
        for found in error.errors():
            problems.append(Problem(row, str(found["loc"][0]), found["msg"]))
        return ReadResult([], problems)
    except ValueError as error:  # the wrong number of columns in this row
        return ReadResult([], [Problem(row, "columns", str(error))])
    return ReadResult([subscriber], [])


def read_lines(path: str) -> list[str]:
    # the lines after the header; raises ValueError if the header is wrong
    with open(path, encoding="utf-8") as file:
        lines = file.read().splitlines()
    if len(lines) == 0 or lines[0] != HEADER:
        raise ValueError("The file " + path + " has the wrong columns; expected " + HEADER + ".")
    return lines[1:]


def read_subscribers(path: str, strict: bool = False) -> ReadResult:
    # strict stops at the first problem; otherwise every row is read
    result = ReadResult([], [])
    row = 1  # the header is row 1
    for line in read_lines(path):
        row = row + 1
        checked = check_row(line, row)
        result.subscribers = result.subscribers + checked.subscribers
        result.problems = result.problems + checked.problems
        if strict and len(result.problems) > 0:
            result.problems = result.problems[:1]  # one row can have several
            return result
    return result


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
