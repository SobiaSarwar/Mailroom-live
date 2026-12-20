from datetime import date

from mailroom.subscribers import Problem, ReadResult, check_row, read_lines


def check_signup(line: str, row: int, run_date: date) -> ReadResult:
    # the model's checks first, then two rules that are only for new signups
    result = check_row(line, row)
    for subscriber in result.subscribers:  # empty if the model found a problem
        if not subscriber.email.endswith("@example.com"):  # our list only takes these
            result.problems.append(Problem(row, "email", "address is not at @example.com"))
        if subscriber.joined_on > run_date:  # joining on the run date itself is fine
            result.problems.append(Problem(row, "joined_on", "date is after the run date"))
    if len(result.problems) > 0:
        return ReadResult([], result.problems)
    return result


def read_signups(path: str, run_date: date, strict: bool = False) -> ReadResult:
    # strict stops at the first problem; otherwise every row is read
    result = ReadResult([], [])
    row = 1  # the header is row 1
    for line in read_lines(path):
        row = row + 1
        checked = check_signup(line, row, run_date)
        result.subscribers = result.subscribers + checked.subscribers
        result.problems = result.problems + checked.problems
        if strict and len(result.problems) > 0:
            result.problems = result.problems[:1]  # one row can have several
            return result
    return result
