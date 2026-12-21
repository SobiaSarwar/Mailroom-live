import io
import json
import sys

import pytest

from mailroom.commands import main


def guard_exit_code(call: dict[str, object]) -> int | str | None:
    # run `mailroom guard` with this tool call as JSON on standard input, like a hook does
    words_before = sys.argv
    stdin_before = sys.stdin
    sys.argv = ["mailroom", "guard"]
    sys.stdin = io.StringIO(json.dumps(call))
    try:
        main()
    except SystemExit as stop:
        return stop.code
    finally:
        sys.argv = words_before
        sys.stdin = stdin_before
    return 0


def send_email_call(to: str) -> dict[str, object]:
    return {
        "tool_name": "send-email",
        "tool_input": {"to": to, "subject": "Hello", "text": "Hi"},
    }


def test_guard_blocks_a_gmail_address_with_a_reason(
    capsys: pytest.CaptureFixture[str],
) -> None:
    assert guard_exit_code(send_email_call("sara.ali@gmail.com")) == 2
    assert "sara.ali@gmail.com" in capsys.readouterr().err


def test_guard_allows_delivered_at_resend_dev() -> None:
    assert guard_exit_code(send_email_call("delivered@resend.dev")) == 0


def test_guard_allows_another_tool() -> None:
    call: dict[str, object] = {"tool_name": "Read", "tool_input": {"file_path": "README.md"}}
    assert guard_exit_code(call) == 0
