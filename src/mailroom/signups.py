from dataclasses import dataclass

from pydantic import ValidationError

from mailroom.subscribers import parse_subscriber


@dataclass
class Signup:
    first_name: str
    accepted: bool
    reason: str  # why the row was rejected; empty if it was accepted


def check_signup(line: str) -> Signup:
    first_name = line.split(",")[0]  # only to say which row this is
    try:
        parse_subscriber(line)
    except ValidationError as error:  # the model found one or more bad values
        reasons: list[str] = []
        for problem in error.errors():
            reasons.append(str(problem["loc"][0]) + ": " + problem["msg"])
        return Signup(first_name, False, "; ".join(reasons))
    except ValueError as error:  # the wrong number of columns
        return Signup(first_name, False, str(error))
    return Signup(first_name, True, "")


def check_signups(path: str) -> list[Signup]:
    with open(path) as file:
        contents: str = file.read()
    signups: list[Signup] = []
    for line in contents.splitlines()[1:]:  # [1:] skips the header
        signups.append(check_signup(line))
    return signups
