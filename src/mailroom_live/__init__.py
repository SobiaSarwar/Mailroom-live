from datetime import date, timedelta


def main() -> None:
    print("Hello from mailroom-live!")


def read_subscribers(path: str) -> str:
    with open(path) as file:
        contents: str = file.read()
    return contents


def count_emails(text: str) -> int:
    lines = text.splitlines()
    return len(lines) - 1  # the first line is the header


def count_group(text: str, group: str) -> int:
    count = 0
    for line in text.splitlines()[1:]:  # [1:] skips the header
        fields = line.split(",")
        if fields[3] == group:  # group is the 4th column
            count = count + 1
    return count


def count_consent(text: str) -> int:
    count = 0
    for line in text.splitlines()[1:]:  # [1:] skips the header
        fields = line.split(",")
        if fields[5] != "":  # consent is the 6th column; empty means no consent
            count = count + 1
    return count


def count_recent(text: str, run_date: date, days: int) -> int:
    # run_date is passed in: the logic never reads today's date itself
    start = run_date - timedelta(days=days)  # joining on this day counts
    count = 0
    for line in text.splitlines()[1:]:  # [1:] skips the header
        fields = line.split(",")
        joined_on = date.fromisoformat(fields[4])  # joined_on is the 5th column
        if start <= joined_on <= run_date:
            count = count + 1
    return count


def next_send(run_date: date) -> date:
    # the first Monday of the month after run_date's month
    if run_date.month == 12:
        first = date(run_date.year + 1, 1, 1)
    else:
        first = date(run_date.year, run_date.month + 1, 1)
    days_to_monday = (7 - first.weekday()) % 7  # Monday is weekday 0
    return first + timedelta(days=days_to_monday)


def check_subject(issue_text: str) -> list[str]:
    # the Subject line must be the first line of the issue
    if not issue_text.startswith("Subject:"):
        return ["missing"]
    first_line = issue_text.splitlines()[0]
    subject = first_line[len("Subject:"):].strip()  # drop spaces at both ends
    if subject == "":
        return ["empty"]
    if len(subject) > 50:  # 50 characters is still fine
        return ["too long"]
    return []


def read_issue(path: str) -> str:
    with open(path, encoding="utf-8") as file:
        contents: str = file.read()
    return contents


def check_preview(issue_text: str) -> list[str]:
    # the Preview line must be the second line of the issue
    lines = issue_text.splitlines()
    if len(lines) < 2 or not lines[1].startswith("Preview:"):
        return ["line 2: preview missing"]
    preview = lines[1][len("Preview:"):].strip()
    if len(preview) > 90:  # 90 characters is still fine
        return ["line 2: preview too long"]
    return []


def check_greeting(issue_text: str) -> list[str]:
    # {{first_name}} must be somewhere in the body (after the two header lines)
    for line in issue_text.splitlines()[2:]:
        if "{{first_name}}" in line:
            return []
    return ["line 1: no {{first_name}} greeting"]


def check_links(issue_text: str) -> list[str]:
    # a link is [text](http://...) or [text](https://...); exactly one is allowed
    count = 0
    second_link_line = 0  # the line where the second link is found
    line_number = 0
    for line in issue_text.splitlines():
        line_number = line_number + 1
        in_this_line = line.count("](http://") + line.count("](https://")
        if count < 2 and count + in_this_line >= 2:
            second_link_line = line_number
        count = count + in_this_line
    if count == 0:
        return ["line 1: no link"]
    if count > 1:
        return ["line " + str(second_link_line) + ": too many links"]
    return []


def check_footer(issue_text: str) -> list[str]:
    # both footer lines must be there; a problem is reported once, on the last line
    has_reason = False
    has_unsubscribe = False
    last_line = 0
    for line in issue_text.splitlines():
        last_line = last_line + 1
        if line.startswith("You're getting this because"):
            has_reason = True
        if "Unsubscribe: {{unsubscribe_url}}" in line:
            has_unsubscribe = True
    if has_reason and has_unsubscribe:
        return []
    if last_line == 0:
        last_line = 1
    return ["line " + str(last_line) + ": footer missing"]


def check_issue(issue_text: str) -> list[str]:
    # every problem in the issue, each starting with its line number
    problems = []
    for problem in check_subject(issue_text):
        problems.append("line 1: subject " + problem)
    problems = problems + check_preview(issue_text)
    problems = problems + check_greeting(issue_text)
    problems = problems + check_links(issue_text)
    problems = problems + check_footer(issue_text)
    return problems
