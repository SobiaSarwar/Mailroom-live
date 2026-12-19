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
