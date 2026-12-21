from dataclasses import dataclass
from urllib.parse import urlparse

import httpx
from pydantic import BaseModel

from mailroom.issue import Issue
from mailroom.plan import fill_text

FROM_ADDRESS = "onboarding@resend.dev"
ALLOWED_ENDINGS = ["@example.com", "@resend.dev"]  # made-up or test inboxes only
ONE_OFF_NAME = "there"  # a one-off email has no subscriber, so it says "Hi there,"


class SentEmail(BaseModel):
    # the server's answer to a POST; checked before any code uses it
    id: str


class EmailStatus(BaseModel):
    # the server's answer to a GET; checked before any code uses it
    id: str
    last_event: str  # for example "delivered"


class ServerError(BaseModel):
    # the server's answer to a refused request; it also has statusCode and name
    message: str


@dataclass
class SendReply:
    status_code: int
    id: str | None  # None when the server did not accept the email
    message: str  # the server's own words, for a refused email


def is_localhost(url: str) -> bool:
    # the host part only, so "http://localhost.evil.com" is not localhost
    return urlparse(url).hostname == "localhost"


def is_allowed_recipient(to: str) -> bool:
    address = to.lower()  # domains ignore capital letters
    for ending in ALLOWED_ENDINGS:
        if address.endswith(ending):
            return True
    return False


def server_message(response: httpx.Response) -> str:
    # only the message field; the whole body when it is not the usual error shape
    try:
        return ServerError.model_validate(response.json()).message
    except ValueError:  # not JSON, or no message field
        return response.text


def auth_header(key: str) -> dict[str, str]:
    return {"Authorization": "Bearer " + key}


def check_guards(url: str, to: str) -> None:
    # both guards; call before any request leaves the computer
    if not is_localhost(url):
        raise ValueError("Sending works only against localhost, not " + url + ".")
    if not is_allowed_recipient(to):
        raise ValueError("Mailroom sends only to @example.com or @resend.dev, not " + to + ".")


def reply_from(response: httpx.Response) -> SendReply:
    # the server's answer to a POST, checked before any code uses it
    if response.is_success:  # a 2xx status code
        sent = SentEmail.model_validate(response.json())
        return SendReply(response.status_code, sent.id, "")
    return SendReply(response.status_code, None, server_message(response))


def send_issue(client: httpx.Client, url: str, key: str, issue: Issue, to: str) -> SendReply:
    check_guards(url, to)
    subject = ""
    if issue.subject is not None:  # a checked issue always has one
        subject = issue.subject
    email = {"from": FROM_ADDRESS, "to": to, "subject": subject, "text": fill_text(issue, ONE_OFF_NAME)}
    response = client.post(url + "/emails", json=email, headers=auth_header(key))
    return reply_from(response)


def get_email(client: httpx.Client, url: str, key: str, email_id: str) -> EmailStatus:
    if not is_localhost(url):
        raise ValueError("Sending works only against localhost, not " + url + ".")
    response = client.get(url + "/emails/" + email_id, headers=auth_header(key))
    response.raise_for_status()  # a 4xx or 5xx becomes an httpx error
    return EmailStatus.model_validate(response.json())
