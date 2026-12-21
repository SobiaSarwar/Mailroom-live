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
- [ ] Nobody merges it until the project owner says so. A green merge button
      is not that permission.
- [ ] The description has the headings What changed, Why, Evidence, Risk.
- [ ] **Evidence is real output, pasted**: `uv run pytest`, `uv run pyright`
      and `uv run mailroom check`. "Tests pass" is a claim, not evidence.
- [ ] The evidence names its commit, and that commit **is the pull request's
      head commit**. Compare the two. Output from an older commit proves
      nothing about this one.
- [ ] The Risk section says what was **not** checked. "None" needs a reason.

### What was committed

- [ ] No passwords, keys or tokens anywhere in the diff, the commits or the
      description. `re_practice` is the only key that belongs in the code, as
      the default.
- [ ] Nothing from `notes/` was committed or pushed. That folder is private.
- [ ] `outbox/` stays out of git.
- [ ] `uv.lock` changed only because uv wrote it, never by hand. A dependency
      was added with uv.
- [ ] All names and data are made up. No real person's address appears.

### How the tests were made

- [ ] **No expected answer was changed to make a test pass.** Read every
      changed line in `tests/` with this in mind. A test that was edited to
      match the code has stopped being a test.
- [ ] The test cases and their answers came from the project owner, not from
      the code.
- [ ] The tests were written first and shown failing before the code was
      written.
- [ ] Each test checks one behavior and is named for that behavior.

### How the work was done

- [ ] The code uses only what has been learned so far (lessons up to the one
      named in `AGENTS.md`). Anything new was named and taught before it was
      used.
- [ ] When something broke, the full error was shown before anything was
      changed.
- [ ] `AGENTS.md` still describes the project: "Where we are", the module
      list and the commands match what the code now does.

## Part 2: rules a reviewer reads for in the code

A test checks what the code does, not where the code lives or what it is
allowed to touch. Read the diff for these.

- [ ] **One module per job.** New work goes in the module for that job, or a
      new module, and is listed in `AGENTS.md`.
- [ ] **Only `commands.py` prints.** No `print` anywhere else.
- [ ] **Only `commands.py` reads today's date.** Logic gets the run date
      passed in. Look for `date.today()` and `datetime.now()` outside it.
- [ ] **Only `commands.py` reads the environment**: `RESEND_API_KEY` and
      `RESEND_API_URL`, with defaults `re_practice` and
      `http://localhost:4000`.
- [ ] `Subscriber` and `Issue` objects are passed around, never raw rows or
      raw text.
- [ ] Data from outside goes through its model before any code uses it.
- [ ] Every function has type hints.

## Part 3: rules a test or tool can catch

For each one, check that **a test for it exists** and that it ran. If the
test is missing, that is the finding.

### Checks every pull request runs

- [ ] `uv run pytest` passes.
- [ ] `uv run pyright` is clean.
- [ ] `uv run mailroom check issues/issue-01.md` prints OK and exits 0.

### Checking data

- [ ] Every problem is reported with its row (or line), not only the first
      one, unless `--strict` is given.
- [ ] A user's mistake gives a message, never a traceback.
- [ ] Exit codes: 0 all good, 1 problems found, 2 stopped by a mistake.
- [ ] Subject and preview length count what Python's `len()` counts.
- [ ] A preview that repeats the subject (the same text, capitals aside) is a
      problem: `line 2: preview repeats the subject`. Starting with the
      subject, or sharing some words, is fine.

### Sending

- [ ] No real emails are ever sent.
- [ ] Sending works only against localhost, and only to `@example.com` or
      `@resend.dev` addresses. Both guards run before any request, and every
      guard runs before the first request of a whole send.
- [ ] Each status is handled on purpose.
- [ ] A retry happens only after no connection, a timeout, a 429 or a 5xx.
      Never any other 4xx.
- [ ] At most 3 tries, waiting 1 s then 2 s.
- [ ] Every send has an idempotency key, the issue file name, a slash, then
      the address (`issue-01/ayesha.khan@example.com`), sent as the
      `Idempotency-Key` header, the same on every try.
- [ ] Sending has a limit on how many at once (`--at-once`), and the results
      keep the plan's order.

## Until `main` requires a check

Right now nothing on GitHub runs these checks, and `main` has no protection,
so GitHub lets any pull request be merged. Until a workflow runs the checks
and `main` requires them to pass, the reviewer is the only check. Run the
three commands yourself on the head commit instead of trusting a paste.
