import json
import os
from datetime import date

from mailroom.issue import Issue
from mailroom.subscribers import Subscriber

COMPANY_ADDRESS = "12 Leaf Lane, Portland, OR 97201"  # made up
UNSUBSCRIBE_URL = "https://kettlebird.example/unsubscribe"  # .example is never a real site
PLAN_PATH = "outbox/plan.json"

Entry = dict[str, str]  # one email: to, subject, text, key
Plan = dict[str, str | list[Entry]]  # the run date and every entry


def fill_text(issue: Issue, first_name: str) -> str:
    # the issue's body with every placeholder filled
    text = issue.personalize(first_name).body.strip()
    text = text.replace("{{company_address}}", COMPANY_ADDRESS)
    return text.replace("{{unsubscribe_url}}", UNSUBSCRIBE_URL)


def idempotency_key(issue: Issue, to: str) -> str:
    # the same issue to the same reader always has the same key, so the server sends it once
    return issue.name + "/" + to


def plan_entry(issue: Issue, subscriber: Subscriber) -> Entry:
    # one reader's email with every placeholder filled
    text = fill_text(issue, subscriber.first_name)
    subject = ""
    if issue.subject is not None:  # a checked issue always has one
        subject = issue.subject
    key = idempotency_key(issue, subscriber.email)
    return {"to": subscriber.email, "subject": subject, "text": text, "key": key}


def make_entries(issue: Issue, subscribers: list[Subscriber]) -> list[Entry]:
    # one email per subscriber, in the subscribers' order
    entries: list[Entry] = []
    for subscriber in subscribers:
        entries.append(plan_entry(issue, subscriber))
    return entries


def make_plan(issue: Issue, subscribers: list[Subscriber], run_date: date) -> Plan:
    # JSON has no dates, so the run date goes in as text: "2026-12-07"
    return {"run_date": run_date.isoformat(), "entries": make_entries(issue, subscribers)}


def write_plan(plan: Plan) -> None:
    os.makedirs("outbox", exist_ok=True)  # make the folder if it is not there yet
    with open(PLAN_PATH, "w", encoding="utf-8") as file:  # "w" replaces an old plan
        file.write(json.dumps(plan, indent=2))
