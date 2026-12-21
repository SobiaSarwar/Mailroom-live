import asyncio
import time
from dataclasses import dataclass

import httpx

from mailroom.plan import Entry
from mailroom.sending import FROM_ADDRESS, auth_header, check_guards, reply_from


@dataclass
class EmailResult:
    to: str
    status_code: int
    id: str | None  # None when the server refused the email
    message: str  # the server's own words, for a refused email


def email_body(entry: Entry) -> dict[str, str]:
    return {"from": FROM_ADDRESS, "to": entry["to"], "subject": entry["subject"], "text": entry["text"]}


def result_for(to: str, response: httpx.Response) -> EmailResult:
    # a refused email is kept as a result and never retried
    reply = reply_from(response)
    return EmailResult(to, reply.status_code, reply.id, reply.message)


def check_every_guard(url: str, entries: list[Entry]) -> None:
    # every address is checked before the first request, so a bad one stops them all
    for entry in entries:
        check_guards(url, entry["to"])


def send_plan(client: httpx.Client, url: str, key: str, entries: list[Entry], latency: float) -> list[EmailResult]:
    # one by one: each request waits for the one before it to finish
    check_every_guard(url, entries)
    results: list[EmailResult] = []
    for entry in entries:
        time.sleep(latency)  # stands in for a slow internet
        response = client.post(url + "/emails", json=email_body(entry), headers=auth_header(key))
        results.append(result_for(entry["to"], response))
    return results


async def send_entry(
    client: httpx.AsyncClient, url: str, key: str, entry: Entry, latency: float, limit: asyncio.Semaphore
) -> EmailResult:
    async with limit:  # takes a ticket; waits here while every ticket is out
        await asyncio.sleep(latency)  # while this one waits, others can run
        response = await client.post(url + "/emails", json=email_body(entry), headers=auth_header(key))
    return result_for(entry["to"], response)  # the ticket is back by now


async def send_plan_at_once(
    client: httpx.AsyncClient, url: str, key: str, entries: list[Entry], latency: float, at_once: int
) -> list[EmailResult]:
    # many at once, but never more than at_once requests running together
    check_every_guard(url, entries)
    limit = asyncio.Semaphore(at_once)  # at_once tickets
    sends: list[asyncio.Task[EmailResult]] = []
    for entry in entries:
        sends.append(asyncio.create_task(send_entry(client, url, key, entry, latency, limit)))
    return list(await asyncio.gather(*sends))  # results in the order handed in, not the order finished


async def send_plan_at_once_with_new_client(
    url: str, key: str, entries: list[Entry], latency: float, at_once: int
) -> list[EmailResult]:
    # for the command line: makes the client, sends, then closes the client
    async with httpx.AsyncClient() as client:
        return await send_plan_at_once(client, url, key, entries, latency, at_once)
