# SupportOrbit status

Last updated: 2026-12-31

## Where we are

**Phase:** building.
**Plan approved:** yes, by Vinayak on 2026-12-30.
**Current step:** none open. Step 7 is done; Step 8 is next.

## Exact next action

Start Step 8 (first prototype) on branch `step/08-prototype`. See PLAN.md section 8, and the notes for Step 8 at the end of this file. Load the `claude-api` skill first: this step calls Claude.

## Open questions for Vinayak

| # | Question | Needed by | State |
|---|---|---|---|
| 1 | Create a second Claude API key for the deployed Space, with a $2 limit, and save it in `.env` as `SPACE_ANTHROPIC_API_KEY`. In the Claude Console, spend limits are set per workspace, so make a workspace for it, set its limit to $2, and create the key inside it. | Step 32 | Open. The limit itself was agreed on 2026-12-30. |

Answered: `requirements.md` read (2026-12-30); main API key and Hugging Face token are in `.env` and both were tested on 2026-12-30.

## Spend

Details per step: [spend-ledger.csv](spend-ledger.csv).

| Running total | Cap | Warning at | Code refuses at |
|---|---|---|---|
| $0.23 after Step 7 | $10.00 | $7.00 | $9.50 |

## Step log

| Step | Name | State | Tag | Step note |
|---|---|---|---|---|
| Plan | Planning | Done | | |
| 1 | Kickoff | Done | `step-01` | [note](steps/01-kickoff.md) |
| 2 | Repository | Done | `step-02` | [note](steps/02-repository.md) |
| 2A | Support policy | Done | `step-02a` | [note](steps/02a-support-policy.md) |
| 3 | System prompt | Done | `step-03` | [note](steps/03-system-prompt.md) |
| 4 | Synthetic data | Done | `step-04` | [note](steps/04-synthetic-data.md) |
| 5 | Knowledge base | Done | `step-05` | [note](steps/05-knowledge-base.md) |
| 6 | Ingestion | Done | `step-06` | [note](steps/06-ingestion.md) |
| 7 | Retrieval | Done | `step-07` | [note](steps/07-retrieval.md) |
| 8 to 33 | See PLAN.md section 8 | Not started | | |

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
- Help articles: `data/kb/SOURCES.md` says what each article has to agree with. A fact that changes has to change in the policy, the articles and the tests together.
- The pretend company is **Tallybrindle**. The earlier name, TidyLedger, belongs to a real business: do not use it.
- Newest package versions on 2026-12-30: anthropic 2.25, mcp 2.4, gradio 6.34, chromadb 1.5, fastembed 0.10, playwright 1.66, pytest 9.2.
- Commit email is the GitHub no-reply address, set for this repo only.

## Notes for later steps

- **Step 8.** The prompt does not say yet how to name an article. Ask for the id, for example [KB-18]: the eval check `cites` counts ids only. Hand over five chunks, not three: that costs $0.00005 more per question and finds more, above all when a message holds two questions. No score tells whether an article has the answer, so the model must judge. Do not tell it that the first chunk is the best one: that is true for only three out of four questions.
- **Step 9.** The README has to say that the app must be restarted after `ingest`. Do one search before the app opens, because the search model takes seconds to load, and several first questions at once would each load it. Skip blank messages, limit their length (each sentence is searched on its own, and 1,000 lines of eight words take about 12 seconds), and drop broken characters: half an emoji makes the search model crash.
- **Step 15.** A follow-up such as "could she change things as well?" (E14) finds nothing useful by itself. Search with the customer's earlier message too: in a trial with 16 follow-ups, that raised the right article from 10 to 15. In emails, cut the lines that begin with ">" before searching: they repeat an older mail. A mail is plain text, so take out the `**` around the names of buttons.
- **Step 18.** The rough check `promises_money` in the live tests also flags the article's own rule ("can be refunded if you ask within 14 days"). The real check must let general rules through.
- **Step 20.** Take the KB version from the moment when the index was opened (`open_index` knows it), and not from the manifest with every question. A running app still searches the old articles, and its results must not be cached under the new version. When you make two questions equal for the cache, ignore capitals and spaces, but keep the punctuation: without it, the search finds something else for 22 of our 135 questions.
- **Step 25.** `evals/README.md` says how texts are compared: upper and lower case are the same, and a text has to begin where a word begins. Cases may run at the same time in several programs: eight of them opened the index at the same moment, 25 times each, without trouble.
