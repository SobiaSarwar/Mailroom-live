# Mailroom-live

## What this project is

Mailroom is a small Python tool for a newsletter. We build it step by step to
learn programming fundamentals. When it is finished it will:

- count the newsletter's subscribers,
- check an issue before it goes out,
- send the issue to a practice mail server on this computer.

No real emails are ever sent. All names and data are made up.

## Where we are

Part C: Mailroom is a package with one module per job, with type hints and
pyright. It can count subscribers, check new signups, work out the next send
date and check an issue. It can send one issue to the practice mail server,
handle each failure on purpose, and send the whole plan, with a limit on how
many at once. After a send, `report` shows what each group got and any
failures.

## The road ahead

| Part | Topic |
|---|---|
| Base | Python project, rules file, GitHub repository |
| A | Read files, work with dates, read errors, write tests first |
| B | Modules, types, classes, checking data that comes in |
| C | JSON, a web API, many requests at once, retries |
| D | Branches, pull requests, checks and review |
| E | Move Mailroom into the Email Studio |

## How the project is built

- Python 3.15.2, managed with uv.
- `pyproject.toml`: the project's name, Python version and dependencies.
- `.python-version`: the Python version uv uses here.
- `uv.lock`: the exact versions uv resolved. uv writes it; do not edit it.
- `src/mailroom/`: the code, one module per job:
  - `subscribers.py`: the `Subscriber` Pydantic model; reads and counts
    subscribers. Reading returns the good ones and every `Problem` (row, field, message).
  - `signups.py`: checks each row of a new signups file.
  - `send_date.py`: works out the next send date.
  - `issue.py`: the `Issue` class; reads the issue file.
  - `checks.py`: the issue rules.
  - `plan.py`: builds the send plan (one entry per subscriber) and writes
    `outbox/plan.json`. `outbox/` is kept out of git.
  - `sending.py`: sends one email to the practice server with httpx, and
    reads it back. Both guards (localhost only, safe recipients only) run
    before any request. A refused email gives back the server's `message`
    field. A retry happens only after no connection, a timeout, a 429 or a
    5xx: at most 3 tries, with waits of 1 s then 2 s, and the same
    idempotency key every time.
  - `send_all.py`: sends the whole plan, one by one or with asyncio, at
    most `--at-once` requests together. Results keep the plan's order. Every
    guard runs before the first request.
  - `report.py`: writes `outbox/sent.json` after a send (each email's id,
    recipient and status), reads it back through the `SentRecord` model,
    counts what each group got and lists the failures.
  - `guard.py`: checks a Claude Code hook's tool call. For `send-email` and
    `send-batch-emails` (also with a server prefix, like
    `mcp__resend__send-email`) every to, cc and bcc address must pass the
    recipient rule from `sending.py`.
  - `commands.py`: the command line.
- `tests/`: the checks, now written as pytest tests: one test per behavior,
  named for the behavior it checks.
- `.github/CODEOWNERS`: names who checks the sending code (`sending.py`,
  `send_all.py`). The classmate in this lab, Hina Jutt, is made up and has no
  GitHub account, so the owner is @SobiaSarwar. Main needs a pull request and
  the passing `checks` job, not an approval: this is a solo project.
- `.github/pull_request_template.md`: the headings every pull request
  starts with: What changed, Why, Evidence, Risk.
- `AGENTS.md`: this file. `CLAUDE.md` only imports it.

## Commands

- Run the program: `uv run mailroom`
- Subscribers joined recently: `uv run mailroom subscribers --since-days 30 [--run-date YYYY-MM-DD]`
- Next send (first Monday of next month): `uv run mailroom next-send [--run-date YYYY-MM-DD]`
- Check new signups: `uv run mailroom import <file> [--run-date YYYY-MM-DD]` (prints each accepted name, then every problem with its row and field; saves nothing)
- Check an issue file: `uv run mailroom check <issue file>` (prints each problem with its line number and exits 1, or prints OK and exits 0)
- Plan a send without sending: `uv run mailroom send <issue file> --dry-run [--run-date YYYY-MM-DD]` (checks the issue first; a failing issue writes no plan)
- Send the whole plan to the practice server: `uv run mailroom send <issue file> --run-date 2026-12-07 --latency 0.3 [--at-once 5]` (waits the latency before each request; without `--at-once` one by one; prints each email in the plan's order, then the time it took; a refused email is not retried and exits 1)
- Send one issue to the practice server: `uv run mailroom send-one <issue file> --to delivered@resend.dev` (prints the status code, the id, then the email's status; a 401, a 422 or a 404 prints its own message and exits 1, no server running exits 2)
- Report on the last send: `uv run mailroom report [sent file]` (reads `outbox/sent.json` by default; prints how many emails each group got, then `failures: none` and exits 0, or each failure with its address and status and exits 1)
- Guard a tool call (for a Claude Code hook): `uv run mailroom guard` (reads the call as JSON from standard input; a send to a bad address, or a call it cannot read, prints why to standard error and exits 2; anything else exits 0)
- Add `--strict` to `subscribers` or `import` to stop at the first problem.
- Add `--subscribers <file>` to `subscribers`, `send` or `report` to read
  another subscribers file (default `data/subscribers.csv`), like the studio's.
- Exit codes: 0 all good, 1 problems found, 2 stopped by a mistake (no file, wrong columns, a badly typed option).
- Run the tests: `uv run pytest`
- Check the types: `uv run pyright`
- Check the Python version: `uv run python --version`

## How I learn

- I am learning programming fundamentals by building this project.
- I have completed lessons up to **15.1**.
- Use only what I have learned. If something new is needed, stop, name it,
  and teach me the concept before using it.
- We use PRIMM-AI+ for each step:
  1. **Predict**: I say what I expect before anything runs.
  2. **Make**: I write my own prompt.
  3. **Run**: you run it and we compare with my prediction.
  4. **Investigate**: you ask me to predict each new piece of code, and I ask
     what lines do.
  5. **Modify**: I change one thing, predict again and run again.
  6. **Check**: a fresh session checks the work without changing files.

## Rules

- Use uv to run Python and to add dependencies.
- Behaviors first: I give the expected answers, you write them as pytest tests,
  show them failing, then write the code.
- I decide the test cases and their answers. Never change an expected answer to
  make a test pass.
- Never read today's date inside the logic. Pass the run date in. Only the
  command line (`commands.py`) may read today's date.
- Subject and preview length count what Python's `len()` counts.
- The preview must not repeat the subject: the same text, capitals aside, is
  a problem (`line 2: preview repeats the subject`). Starting with the
  subject, or sharing some words, is fine.
- One module per job. Only the commands module prints.
- Pass `Subscriber` and `Issue` objects around, never raw rows or raw text.
- Data from outside goes through the model before any code uses it.
- Report every problem with its row.
- Every link in an issue must start with `https://`. A bad merge is undone
  with a revert, then a test makes sure it cannot happen again.
- No traceback for a user's mistake.
- Every function has type hints, and pyright must be clean.
- When something breaks, show me the full error before changing anything.
- Never send real emails.
- The key and the address come from the environment: `RESEND_API_KEY` and
  `RESEND_API_URL` (defaults: `re_practice` and `http://localhost:4000`).
  Only `commands.py` reads them.
- Sending works only against localhost, and only to `@example.com` or
  `@resend.dev` addresses.
- Practice sends go only to `@example.com` and `@resend.dev`, and Mailroom's
  guard decides: `.claude/hooks/send-guard.mjs` passes every send tool call to
  `mailroom guard` and blocks it unless the guard says yes.
- After a Write or Edit to an issue under `issues/`, a hook runs
  `mailroom check` on it and shows any problems.
- Handle each status on purpose. Never retry a 4xx other than a 429.
- Retry only what can succeed later: no connection, a timeout, a 429 or a
  5xx. At most 3 tries, waiting 1 s then 2 s. Never retry any other 4xx.
- Every send has an idempotency key: the issue file name, a slash, then the
  address (`issue-01/ayesha.khan@example.com`), sent as the
  `Idempotency-Key` header, the same on every try.
- Send with a limit on how many at once.
- Never commit passwords, keys or tokens.
- The `notes/` folder is private. Do not commit it or push it.
- Every change goes on a branch and arrives as a pull request. Nothing is
  committed straight to main, and nothing is merged until I say so.
- A pull request shows its evidence: the real output of `uv run pytest`,
  `uv run pyright` and `uv run mailroom check`, pasted, with the commit it
  ran on. "Tests pass" is a claim, not evidence. Its Risk section says what
  was not checked.
