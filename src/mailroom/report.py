import json
import os

from pydantic import BaseModel

from mailroom.send_all import EmailResult
from mailroom.subscribers import Subscriber

SENT_PATH = "outbox/sent.json"


class SentRecord(BaseModel):
    # one email in sent.json; JSON from a file is outside data, so it goes through this model
    id: str | None  # None when the server refused the email
    to: str
    status: int  # the server's status code


def write_sent(results: list[EmailResult], path: str = SENT_PATH) -> None:
    # one record per email, in the plan's order
    records: list[dict[str, str | int | None]] = []
    for result in results:
        records.append({"id": result.id, "to": result.to, "status": result.status_code})
    folder = os.path.dirname(path)
    if folder != "":
        os.makedirs(folder, exist_ok=True)  # make the folder if it is not there yet
    with open(path, "w", encoding="utf-8") as file:  # "w" replaces an old report
        json.dump(records, file, indent=2)


def read_sent(path: str) -> list[SentRecord]:
    # a ValueError when the file is not JSON, not a list, or a record has the wrong shape
    with open(path, encoding="utf-8") as file:
        data = json.load(file)
    if not isinstance(data, list):
        raise ValueError("not a list")
    records: list[SentRecord] = []
    for item in data:
        records.append(SentRecord.model_validate(item))
    return records


def count_by_group(records: list[SentRecord], subscribers: list[Subscriber]) -> dict[str, int]:
    # how many emails each group got; a group that got none still shows 0
    group_of: dict[str, str] = {}
    counts: dict[str, int] = {}
    for subscriber in subscribers:
        group_of[subscriber.email] = subscriber.group
        counts[subscriber.group] = 0
    for record in records:
        if record.id is not None and record.to in group_of:
            group = group_of[record.to]
            counts[group] = counts[group] + 1
    return counts


def failures(records: list[SentRecord]) -> list[SentRecord]:
    # every email the server did not accept, in the plan's order
    failed: list[SentRecord] = []
    for record in records:
        if record.id is None:
            failed.append(record)
    return failed
