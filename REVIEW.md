# Reviewing a Mailroom pull request

What a reviewer checks before saying a pull request is ready. Every rule here
comes from `AGENTS.md`. If the two ever disagree, `AGENTS.md` wins: fix this file.

The order matters. Part 1 is the rules no test can catch, because they are
about the change itself, not about what the code does. Only a person reading
the pull request can see whether they were kept. Check them first.

## Part 1: rules no test can catch

### The pull request

- [ ] The change is on a branch and arrives as a pull request. Nothing was
      committed straight to `main`.
- [ ] Nothing is merged until the project owner says so.

### What was committed

- [ ] No passwords, keys or tokens.
- [ ] Nothing from `notes/` was committed or pushed. That folder is private.
- [ ] `outbox/` is kept out of git.
- [ ] `uv.lock` was not edited by hand: uv writes it. Dependencies were added
      with uv.
- [ ] All names and data are made up.

### How the tests were made

- [ ] **No expected answer was changed to make a test pass.**
- [ ] The project owner decided the test cases and their answers.
- [ ] Behaviors came first: the tests were written and shown failing, then
      the code was written.
- [ ] One test per behavior, named for the behavior it checks.

### How the work was done

- [ ] The code uses only what the project owner has learned. Anything new was
      named and taught before it was used.
- [ ] When something broke, the full error was shown before anything was
      changed.

## Part 2: rules a reviewer reads for in the code

A test checks what the code does, not where the code lives or what it is
allowed to touch. Read the diff for these.

- [ ] One module per job.
- [ ] Only the commands module (`commands.py`) prints.
- [ ] Today's date is never read inside the logic: the run date is passed in.
      Only `commands.py` may read today's date.
- [ ] Only `commands.py` reads the key and the address from the environment:
      `RESEND_API_KEY` and `RESEND_API_URL` (defaults: `re_practice` and
      `http://localhost:4000`).
- [ ] `Subscriber` and `Issue` objects are passed around, never raw rows or
      raw text.
- [ ] Data from outside goes through the model before any code uses it.
- [ ] Every function has type hints.

## Part 3: rules a test or tool can catch

For each one, check that a test or tool covers it and that it ran.

### Types

- [ ] `uv run pyright` is clean.

### Checking data

- [ ] Every problem is reported with its row.
- [ ] No traceback for a user's mistake.
- [ ] Exit codes: 0 all good, 1 problems found, 2 stopped by a mistake (no
      file, wrong columns, a badly typed option).
- [ ] Subject and preview length count what Python's `len()` counts.

### Sending

- [ ] No real emails are ever sent.
- [ ] Sending works only against localhost, and only to `@example.com` or
      `@resend.dev` addresses. Both guards run before any request. When the
      whole plan is sent, every guard runs before the first request.
- [ ] Each status is handled on purpose.
- [ ] A retry happens only after no connection, a timeout, a 429 or a 5xx.
      No other 4xx is ever retried.
- [ ] At most 3 tries, waiting 1 s then 2 s.
- [ ] Every send has an idempotency key: the issue file name, a slash, then
      the address (`issue-01/ayesha.khan@example.com`), sent as the
      `Idempotency-Key` header, the same on every try.
- [ ] Sending has a limit on how many at once, and the results keep the
      plan's order.
