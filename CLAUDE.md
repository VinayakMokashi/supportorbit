# SupportOrbit: rules for Claude

Vinayak is building a customer support agent alone. Public repo: `VinayakMokashi/supportorbit`.

## Start of every session

1. Read `docs/STATUS.md`, then the current step in `docs/PLAN.md`.
2. Do the "exact next action" written in STATUS.md. Resume from the files, not from chat history.
3. Do not start building until STATUS.md says the plan is approved.

## The spec

- It lives outside this repo: `../class-projects-june-26/SupportOrbit/` (`requirements.md`, `tasks.md`).
- It is read-only. Never edit it, copy it into this repo, or commit it.
- Steps are spec tasks 1 to 32 in order, plus 2A (support policy) and 33 (tau-bench).
- Never skip, merge or reorder steps to go faster. Ignore the 4-week schedule: start the next step as soon as the current one passes.
- Work on one step only. While it waits for a review or for the API, do not start a later one, not even as a draft. If nothing is left to do for it, stop and say what it waits for.

## Loop for each step

1. Branch `step/NN-name` from `main` (Step 2A uses `02a`).
2. Build only what that step in PLAN.md describes. Other ideas go into STATUS.md, not into the step.
3. Add tests: unit tests for new code, and at least one new case in `evals/cases/`.
4. Run the tests. Save the evidence the spec asks for in `docs/evidence/NN-name/`.
5. Start a fresh subagent to review the step against the spec's Definition of Done and Evidence columns. For Steps 2A and 33, which have no spec row, use the "Done when" line in PLAN.md. Give it the files and the spec, not your conclusions.
6. Fix what it finds and retest. After a serious fix, have the reviewer check that part again.
7. Write `docs/steps/NN-name.md` to teach Vinayak later. Headings: What we built, Why, How it works, How to run it, What went wrong, Key terms.
8. Keep the README true: if the step adds or changes a command, update it.
9. Update `docs/STATUS.md` and `docs/spend-ledger.csv`, merge to `main`, tag `step-NN`, push. (Step 1 is committed locally; the remote first exists in Step 2, which pushes both.)
10. Go straight to the next step.

## Stop only when

- Vinayak has to decide something, or
- a step still fails after three fix-and-review rounds, or
- spend would pass the $11.50 cap, or something new would cost money.

Before stopping, write the reason and the question in STATUS.md.

## Demo Goals (after steps 9, 16, 23 and 32)

Run the whole test suite and a fresh-clone check of the README, write a short summary in `docs/demo-goals/`, tell Vinayak, then continue.

## Never lose work

- Commit work in progress often on the step branch and push it.
- Keep STATUS.md current: what is done, current step, exact next action, open questions, spend so far.

## Honesty and safety

- Report only results from tests that really ran. Paste real output. Say plainly when something failed or was skipped.
- Synthetic data only: no real people, customers or company records.
- No secrets in git. Keys live in `.env`, which is gitignored. Stage files by name, check `git status` before every commit, and run the key scan before every push.
- Every model call in our code goes through `src/supportorbit/llm.py`, which records cost and enforces the budget. tau-bench (Step 33) is the one exception: measure its cost and add it to the ledger by hand.
- Write all docs in your own words. Do not paste the spec or other sources.

## Tech notes

- Load the `claude-api` skill before writing or changing code that calls Claude. The API changed a lot in 2025 and 2026; for example, Claude Haiku 5.5 rejects a non-default `temperature`.
- Library versions are recent (anthropic 2.x, mcp 2.x, Gradio 6). Read current docs before coding against them.
- Windows machine. Use `uv run ...` for every Python command.
