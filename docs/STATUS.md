# SupportOrbit status

Last updated: 2026-12-30

## Where we are

**Phase:** building.
**Plan approved:** yes, by Vinayak on 2026-12-30.
**Current step:** none open. Step 4 is done; Step 5 is next.

## Exact next action

Start Step 5 (knowledge base) on branch `step/05-knowledge-base`. See PLAN.md section 8.

## Open questions for Vinayak

| # | Question | Needed by | State |
|---|---|---|---|
| 1 | Create a second Claude API key for the deployed Space, with a $2 limit, and save it in `.env` as `SPACE_ANTHROPIC_API_KEY`. In the Claude Console, spend limits are set per workspace, so make a workspace for it, set its limit to $2, and create the key inside it. | Step 32 | Open. The limit itself was agreed on 2026-12-30. |

Answered: `requirements.md` read (2026-12-30); main API key and Hugging Face token are in `.env` and both were tested on 2026-12-30.

## Spend

Details per step: [spend-ledger.csv](spend-ledger.csv).

| Running total | Cap | Warning at | Code refuses at |
|---|---|---|---|
| $0.23 after Step 4 | $10.00 | $7.00 | $9.50 |

## Step log

| Step | Name | State | Tag | Step note |
|---|---|---|---|---|
| Plan | Planning | Done | | |
| 1 | Kickoff | Done | `step-01` | [note](steps/01-kickoff.md) |
| 2 | Repository | Done | `step-02` | [note](steps/02-repository.md) |
| 2A | Support policy | Done | `step-02a` | [note](steps/02a-support-policy.md) |
| 3 | System prompt | Done | `step-03` | [note](steps/03-system-prompt.md) |
| 4 | Synthetic data | Done | `step-04` | [note](steps/04-synthetic-data.md) |
| 5 to 33 | See PLAN.md section 8 | Not started | | |

## Facts a new session should know

- Machine: Windows 11, Python 3.12.3, uv 0.12.19, git 2.51, GitHub CLI signed in as `VinayakMokashi`, Docker present, Node 24. The `ant` CLI is not installed.
- GitHub: https://github.com/VinayakMokashi/supportorbit (public). The key scan runs before each push here (`git config core.hooksPath .githooks`, once per clone).
- The support policy ([policy/support-policy.md](policy/support-policy.md)) is the source for the prompt, the guardrails and the eval cases. Rule numbers never change.
- Official prices, read on 2026-12-30, per million tokens: Haiku 5.5 $0.10 in, $0.50 out, $0.01 cache read, $0.125 cache write ($0.50 / $2.50 / $0.05 / $0.625 when the whole prompt is over 100,000 tokens). Sonnet 5.6 $2 in, $10 out, $0.10 cache read, $2.50 cache write. The Batch API costs half.
- Run the tests with `uv run pytest -n 4`, and the paid ones with `uv run pytest -m live -n 4`. Commit only when they pass.
- At the end of a step, `uv run python scripts/book_spend.py <step>` moves its costs into the ledger.
- The agent runs at high effort. On hard messages, medium made three times as many mistakes (measured in the Step 3 note).
- The prompt is easy to make worse. After changing it, send the hard messages several times each: a change that reads well can still do harm.
- The spec is at `../class-projects-june-26/SupportOrbit/`. It belongs to a separate git repo and must stay untouched and uncommitted.
- Chosen model: `claude-haiku-5-5` for the agent, `claude-sonnet-5-6` for eval grading only. Both were reachable with our key on 2026-12-30.
- Synthetic data: change `scripts/make_synthetic_data.py`, never the JSON files. A conversation without a result (Tom's email of today) is a question for the agent, not history. When replaying an old conversation, load only what happened before it.
- The pretend company is **Tallybrindle**. The earlier name, TidyLedger, belongs to a real business: do not use it.
- Newest package versions on 2026-12-30: anthropic 2.25, mcp 2.4, gradio 6.34, chromadb 1.5, fastembed 0.10, playwright 1.66, pytest 9.2.
- Commit email is the GitHub no-reply address, set for this repo only.
