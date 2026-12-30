# SupportOrbit status

Last updated: 2026-12-30 (planning session)

## Where we are

**Phase:** planning finished.
**Plan approved:** not yet. Building must not start until Vinayak approves [PLAN.md](PLAN.md); write the approval date here when he does.
**App code:** none.

## Done

- Read the spec in full: `requirements.md`, all 32 tasks in `tasks.md`, and the cohort README.
- Asked Vinayak one round of questions; his answers are in PLAN.md section 2.
- Created this folder and a local git repo on branch `main`. Commit email is the GitHub no-reply address, set for this repo only.
- Wrote `CLAUDE.md`, `docs/PLAN.md`, `docs/STATUS.md` and a minimal `.gitignore`.
- Checked that the planned Python packages resolve together for Python 3.12 on Windows (nothing installed).
- A fresh subagent checked the plan against the spec. It found no blockers, 13 things to fix and 7 minor ones. All were applied to PLAN.md and CLAUDE.md. The main changes:
  - Step 1 is not done until Vinayak's "I have read requirements.md" is recorded.
  - The before-and-after eval comparison (Steps 26 to 28) can no longer dead-end or be inflated by scorer fixes.
  - Memory never stores order or account facts; those always come from a fresh tool call.
  - The cached FAQ lane goes through the same output check as every other reply.
  - A formal complaint, a repeated complaint and plain irritation are told apart, and each is tested.
  - How a conversation closes, and where the dashboard's data comes from, are now defined.
  - tau-bench choices (which agent, who plays the customer, which version) and the deployed Space's own key are listed as questions.
  - Eval run cost is measured at Step 25 before any full run.
  - The budget count survives the loss of local files.
- Committed the plan to `main`. Nothing has been pushed; no GitHub repo exists yet.

## Current step

None yet. The first step after approval is **Step 1, Kickoff**.

## Exact next action

1. Wait for Vinayak's approval. Apply any changes he asks for to PLAN.md first, then record the approval date above.
2. If his approval does not say he has read `requirements.md`, ask him once; Step 1 needs it.
3. Start Step 1: `git switch -c step/01-kickoff`, write `docs/team.md` and the six sample-query cases in `evals/cases/`, re-check the product name, and follow the step loop in `CLAUDE.md`.
4. Before Step 3, check that `.env` holds `ANTHROPIC_API_KEY` and a one-token test call works. If not, finish Steps 1, 2 and 2A, then stop and ask.

## Open questions for Vinayak

Full list with my defaults: PLAN.md section 3. The four that need you:

| # | Question | Blocks | State |
|---|---|---|---|
| 1 | Confirm you have read `requirements.md` | Step 1 | Open |
| 2 | Claude API key with about $10 of credit, in `supportorbit/.env` | Step 3 | Open. No key was found on this PC on 2026-12-30. |
| 3 | Hugging Face write token in `.env` as `HF_TOKEN` | Step 32 | Open |
| 4 | A separate key and spend limit for the deployed Space (I suggest $2, 50 messages a day) | Step 32 | Open |

## Spend

| When | Amount | Running total | Cap |
|---|---|---|---|
| Planning | $0.00 | $0.00 | $10.00 |

No paid API call has been made. From Step 3 on, the per-step figures live in `docs/spend-ledger.csv`.

## Step log

| Step | Name | State | Tag | Step note |
|---|---|---|---|---|
| 1 | Kickoff | Not started | | |
| 2 | Repository | Not started | | |
| 2A | Support policy | Not started | | |
| 3 to 33 | See PLAN.md section 8 | Not started | | |

## Facts a new session should know

- Machine: Windows 11, Python 3.12.3, uv 0.12.19, git 2.51, GitHub CLI signed in as `VinayakMokashi`, Docker present, Node 24. The `ant` CLI is not installed.
- The GitHub repo `VinayakMokashi/supportorbit` does not exist yet. Step 2 creates it.
- The spec is at `../class-projects-june-26/SupportOrbit/`. It belongs to a separate git repo and must stay untouched and uncommitted.
- Chosen model: `claude-haiku-5-5` for the agent, `claude-sonnet-5-6` for eval grading only.
- Package versions that resolved on 2026-12-30: anthropic 2.25, mcp 2.4, gradio 6.34, chromadb 1.5, fastembed 0.10, playwright 1.66, pytest 9.2.
