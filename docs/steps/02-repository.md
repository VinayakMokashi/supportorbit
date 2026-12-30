# Step 2: Repository

Date: 2026-12-30. Spec task 2.

## What we built

- A Python project that installs with one command: [pyproject.toml](../../pyproject.toml) and the lockfile `uv.lock`.
- A first tiny command, `supportorbit --version`, to prove the install works.
- The public repo, https://github.com/VinayakMokashi/supportorbit, with `main` and one branch per step.
- A [README](../../README.md) that takes a stranger from nothing to a passing test run.
- A strict definition of an eval case in [evals/schema.py](../../evals/schema.py), and tests that every case file follows it.
- A key scan in [scripts/scan_secrets.py](../../scripts/scan_secrets.py) that runs before every push.
- Tests that fail if the course spec or an `.env` file ever gets into the repo.
- Eval case E07, a general question about billing cycles.

## Why

A project only you can run is hard to share and hard to trust. The real test of a README is a person who has never seen the project, so a fresh subagent cloned the repo and followed only the README.

The safety checks come before any app code because a mistake here cannot be undone. Once a key is pushed to a public repo, deleting it does not help: bots copy new commits within minutes, and git keeps the old version anyway.

## How it works

**The lockfile.** `pyproject.toml` says which libraries we need, for example "pytest 9.2 or newer". `uv.lock` records the exact version of every library that was installed. `uv sync` installs from the lockfile, so everyone gets the same versions.

**Branches.** Work happens on `step/NN-name`. When the step is reviewed and its tests pass, it is merged into `main` and tagged. `main` therefore always works, and you can go back to the state after any step with `git switch --detach step-02`.

**Strict eval cases.** Imagine typing `esclated: true` instead of `escalated: true`. A forgiving loader would ignore the unknown word, the check would never run, and the case would pass for the wrong reason. Ours refuses any field it does not know. It also refuses contradictions, such as requiring a ticket while forbidding the tool that creates one.

**The key scan.** It looks for three things: text shaped like a known kind of key, an exact copy of any secret in your own `.env`, and email addresses that are not on `example.com`. It reads the current files and also every object git has ever stored: each version of each file, and each commit with its author and message. A git hook, a script git runs by itself at a certain moment, starts it before each push.

**Tests for the safety checks.** A scan that finds nothing looks the same whether everything is fine or the scan is broken. So the tests build a small throwaway repo, plant fake keys in it, and require the scan to find them.

## How to run it

```
uv sync
uv run supportorbit --version
uv run pytest
uv run pytest -n 4          # the same tests, four at a time
uv run python scripts/scan_secrets.py
```

Turn the hook on once per clone: `git config core.hooksPath .githooks`.

## What went wrong

- **The key scan cried wolf.** Git shows added lines with a `+` in front, so a line of Python that starts with `@pytest.mark...` looked like an email address and blocked a harmless push. The first fix added a comment explaining the problem, and the comment itself set off the scan. The real fix was a stricter rule for what an email address looks like, plus a test for this exact text.
- **The first key scan had holes, and its tests did not notice.** The reviewer planted keys and got three past it: one in the second line of a commit message, one in a log saved by PowerShell (which writes a different text encoding, UTF-16), and one in a merge. A second look found one more: a log that starts in one encoding and continues in the other. Then the reviewer made the scan always answer "clean", and all 46 tests still passed. The scan now reads git's stored objects directly, which covers all of these with one simple rule, and breaking it on purpose makes tests fail.
- **Checks could disappear without a word.** YAML keeps the last of two equal keys and drops the first. Forgetting one dash before a second session would have deleted the first session from the test. The loader now refuses repeated keys and empty checks.
- **A commit went in with a failing test.** I had joined the commands so that the commit ran whatever the tests said. Commits are now only made if the tests pass first.

## Key terms

- **Lockfile:** a file that records the exact version of every library, so installs are repeatable.
- **Virtual environment:** a private folder of libraries for one project (here `.venv`), kept apart from the rest of your computer.
- **Tag:** a permanent name for one commit, such as `step-02`.
- **Mutation testing:** breaking the code on purpose to see whether a test notices. If none does, the tests are not protecting that code.
- **Git hook:** a script git runs automatically at a certain moment, for example before a push.
- **Schema:** a precise description of what a piece of data must look like.
