from mailroom.issue import Issue, links_in


def check_subject(issue: Issue) -> list[str]:
    # the Subject line must be the first line of the issue
    if issue.subject is None:
        return ["missing"]
    if issue.subject == "":
        return ["empty"]
    if len(issue.subject) > 50:  # 50 characters is still fine
        return ["too long"]
    return []


def check_preview(issue: Issue) -> list[str]:
    # the Preview line must be the second line of the issue
    if issue.preview is None:
        return ["line 2: preview missing"]
    if len(issue.preview) > 90:  # 90 characters is still fine
        return ["line 2: preview too long"]
    # the same text as the subject, capitals aside; a missing or empty subject is the subject rule's problem
    if issue.subject is None or issue.subject == "":
        return []
    if issue.preview.lower() == issue.subject.lower():
        return ["line 2: preview repeats the subject"]
    return []


def check_greeting(issue: Issue) -> list[str]:
    # {{first_name}} must be somewhere in the body (after the two header lines)
    if "{{first_name}}" in issue.body:
        return []
    return ["line 1: no {{first_name}} greeting"]


def check_links(issue: Issue) -> list[str]:
    # a link is [text](http://...) or [text](https://...); exactly one is allowed
    if len(issue.links) == 0:
        return ["line 1: no link"]
    if len(issue.links) == 1:
        return []
    count = 0
    second_link_line = 0  # the line where the second link is found
    line_number = 0
    for line in issue.lines:
        line_number = line_number + 1
        in_this_line = len(links_in(line))
        if count < 2 and count + in_this_line >= 2:
            second_link_line = line_number
        count = count + in_this_line
    return ["line " + str(second_link_line) + ": too many links"]


def check_https(issue: Issue) -> list[str]:
    # every link must start with https://; one problem per http:// link, on its line
    problems: list[str] = []
    line_number = 0
    for line in issue.lines:
        line_number = line_number + 1
        for link in links_in(line):
            if not link.startswith("https://"):
                problems.append("line " + str(line_number) + ": link must start with https://")
    return problems


def check_footer(issue: Issue) -> list[str]:
    # both footer lines must be there; a problem is reported once, on the last line
    has_reason = False
    has_unsubscribe = False
    last_line = 0
    for line in issue.lines:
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


def check_issue(issue: Issue) -> list[str]:
    # every problem in the issue, each starting with its line number
    problems = []
    for problem in check_subject(issue):
        problems.append("line 1: subject " + problem)
    problems = problems + check_preview(issue)
    problems = problems + check_greeting(issue)
    problems = problems + check_links(issue)
    problems = problems + check_https(issue)
    problems = problems + check_footer(issue)
    return problems
