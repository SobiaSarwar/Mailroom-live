from pydantic import BaseModel

from mailroom.sending import is_allowed_recipient

SEND_TOOLS = ["send-email", "send-batch-emails"]


class Email(BaseModel):
    # the address fields of one email; each can be one address or a list
    to: str | list[str] = []
    cc: str | list[str] = []
    bcc: str | list[str] = []


class Batch(BaseModel):
    emails: list[Email]


class ToolCall(BaseModel):
    # what a Claude Code hook sends on standard input; other fields are ignored
    tool_name: str
    tool_input: dict[str, object]


def is_send_tool(tool_name: str) -> bool:
    # "send-email", or with a server in front, like "mcp__resend__send-email"
    for name in SEND_TOOLS:
        if tool_name == name or tool_name.endswith("__" + name):
            return True
    return False


def as_list(addresses: str | list[str]) -> list[str]:
    if isinstance(addresses, str):
        return [addresses]
    return addresses


def addresses_in(email: Email) -> list[str]:
    return as_list(email.to) + as_list(email.cc) + as_list(email.bcc)


def blocked_reasons(call: ToolCall) -> list[str]:
    # one reason per address that breaks the recipient rule; empty means allowed
    if not is_send_tool(call.tool_name):
        return []
    if call.tool_name.endswith("send-batch-emails"):
        emails = Batch.model_validate(call.tool_input).emails
    else:
        emails = [Email.model_validate(call.tool_input)]
    reasons: list[str] = []
    for email in emails:
        for address in addresses_in(email):
            if not is_allowed_recipient(address):
                reasons.append("Mailroom sends only to @example.com or @resend.dev, not " + address + ".")
    return reasons
