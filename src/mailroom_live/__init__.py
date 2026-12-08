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
