# SupportOrbit build plan

Written 2026-12-30. Status: **approved by Vinayak on 2026-12-30.** Progress is tracked in [STATUS.md](STATUS.md).

Contents: [1 What we are building](#1-what-we-are-building) · [2 Decisions made](#2-decisions-vinayak-has-made) · [3 Questions for Vinayak](#3-questions-for-vinayak) · [4 Stack](#4-stack-and-why) · [5 Architecture](#5-architecture) · [6 How the build runs](#6-how-the-build-runs) · [7 Requirement map](#7-where-each-requirement-is-met) · [8 Steps](#8-the-steps) · [9 Demo Goals](#9-demo-goals) · [10 Risks](#10-risks) · [11 Left out](#11-left-out-on-purpose)

---

## 1. What we are building

SupportOrbit is a customer support agent for a made-up subscription software product. It does four things:

1. **Answers product questions from a knowledge base** and shows which help article each answer came from.
2. **Uses two tools**: one looks up an order, one opens a support ticket. Both sit behind MCP, and both work on mock data.
3. **Remembers a customer across channels.** If Tom chats today and emails tomorrow, the agent already knows his issue.
4. **Hands sensitive cases to a human.** It never approves a refund, a discount or an account change itself. Billing disputes, legal threats and complaints go to a person, with a ticket and a clear "what happens next".

Two people matter. **Tom Reyes** is the customer: he wants quick, correct answers and hates repeating himself. **Ngozi Adeyemi** is the support lead, who wants to see what the agent handled, what it escalated, and whether it followed policy.

The build follows the 32 tasks in the spec in order, plus two steps Vinayak added: a written support policy before any agent work (Step 2A) and a small tau-bench trial at the end (Step 33). That makes 34 steps.

## 2. Decisions Vinayak has made

Answered on 2026-12-30:

| Topic | Decision |
|---|---|
| Model | "Pick one yourself", any provider, total cost must stay under $10 (since 2027-01-02: $15) |
| Budget | $10 cap for the whole build. Stop and ask if it would be exceeded. On 2027-01-02, in Step 28, I asked twice. Vinayak raised it to $11.50, and then to $15 |
| Tooling style | Lightweight and hand-built: no agent framework, no NeMo Guardrails, no Langfuse |
| Deployment | Hugging Face Space protected by a login |
| Process | The build rules in [CLAUDE.md](../CLAUDE.md) |

## 3. Questions for Vinayak

### 3a. Things only you can do

Answered on 2026-12-30: (1) confirmed; (2) key saved in `.env` and tested with a one-token call; (3) token saved in `.env`, accepted by Hugging Face, has write access; (4) agreed: a separate key with a $2 limit and 50 messages a day. **Still to do before Step 32:** create that second key and save it in `.env` as `SPACE_ANTHROPIC_API_KEY`.

| # | What | Needed by | If it is missing |
|---|---|---|---|
| 1 | **Say that you have read `requirements.md`** (one page). Task 1 asks every team member to confirm this, and I will not write it on your behalf. The easy way: include it in your approval message, for example "Approved, and I have read requirements.md". | Step 1 | Step 1 cannot be marked done, so I ask once and wait |
| 2 | **A Claude API key with about $10 of credit**, saved in `supportorbit/.env` as `ANTHROPIC_API_KEY=...`. Create it in the Claude Console and, if the Console lets you, give it a $10 spend limit. Please do not `export` the key in the terminal that runs Claude Code, and prefer the key over signing in with Anthropic's `ant` tool: with either of those, Claude Code itself could start billing this coding session to your Console account, outside the $10 we are tracking. A key that lives only in `.env` is used only by the app. | Step 3 | I do Steps 1, 2 and 2A, then stop |
| 3 | **Hugging Face account and a write token**, saved in `.env` as `HF_TOKEN=...`. | Step 32 | I prepare the deployment, then stop and ask |
| 4 | **A decision on the deployed demo's running cost.** After the build, every visitor message costs a fraction of a cent. I suggest a second API key just for the Space with a $2 limit, and a cap of 50 messages a day. This is money beyond the $10, so it is your call. | Step 32 | I ask together with the token |

### 3b. Defaults I chose (tell me to change any of them)

| # | Question | My default | Why |
|---|---|---|---|
| 1 | Which model? | **Claude Haiku 5.5** for the agent. **Claude Sonnet 5.6** only as the grader in evals. | Haiku 5.5 costs $0.10 per million input tokens and $0.50 per million output tokens (price list dated 2026-12-10, to be re-checked at Step 3). That is roughly a fifth of a cent per customer message. A grader should not be the same model it is grading. |
| 2 | How is the $10 split? | Steps 3 to 24: $1.50. Eval runs: $4.00. Steps 29 to 32: $0.75. tau-bench: $1.25. Reserve: $2.50. | My estimate for the whole build is $4 to $8. These are estimates until Step 25 measures a real eval run. The code refuses new model calls at $9.50. (Changed three times on 2027-01-02, in Step 28: first to $9.90, because the second eval run did not fit below $9.50. Then to $11.40, and then to $14.90, when Vinayak raised the cap to $11.50 and to $15 for two more runs.) |
| 3 | What is the pretend product? | **Tallybrindle**, a fictional online bookkeeping and invoicing app. Subscription orders have a renewal date; hardware orders (a receipt scanner) have a delivery date. | It makes "export to CSV", billing cycles and order #48213 all natural. My first choice was TidyLedger. The Step 1 check found a real bookkeeping business using that name, so I renamed it. For Tallybrindle I found no website, no GitHub repo and no search result. |
| 4 | Commit email | GitHub's no-reply address for your account, set only in this repo | The repo is public, so your Gmail address would otherwise be visible in every commit. |
| 5 | When does the public repo appear? | Step 2: I create `VinayakMokashi/supportorbit` as public with `gh` and push. Step 1 is committed locally and pushed with Step 2. | The spec puts repo setup in task 2. The repo does not exist on GitHub today (I checked). |
| 6 | Licence | MIT | Simple and common for portfolio projects. |
| 7 | Branches | `main` plus one `step/NN-name` branch per step, merged when the step passes, tagged `step-NN`. Step branches stay on GitHub. | Task 2 asks for main plus feature branches. It also keeps `main` always working. |
| 8 | Embeddings and vector store | Local `bge-small-en-v1.5` through fastembed; Chroma on disk | Free, no key, small. Same class of model as MiniLM from your course. |
| 9 | Tracing | Our own events table in SQLite with JSON export. No Langfuse. | No account needed, and the dashboard needs custom numbers anyway. Langfuse can be added later if you want the name on your CV. |
| 10 | What gets cached? | Query embeddings and search results for every question. Full answers only for general product questions answered from the KB alone. Nothing that touched tools, memory or an escalation. | A cached answer is built without any customer data, so it cannot leak any. Details in Step 20. |
| 11 | The six sample queries in a public repo | The six customer messages are quoted as test inputs. The expected behaviour is written in our own words. No table from the spec is copied. | Task 25 needs each sample query as an automated test, so the customer's words must be in the repo. |
| 12 | Demo length | A 5-minute core script with a 15-minute extended version | Your course notes mention 5-minute and 15-minute slots. No slot is fixed for you. |
| 13 | Backup video | A silent screen recording made by the automated rehearsal, stored in the repo under `docs/demo/` if it is under 10 MB, otherwise as a GitHub Release file | I cannot narrate. You can record a spoken version later. |
| 14 | tau-bench: how much | Retail domain, 5 tasks, one attempt each, at most $1.25 | Retail is the closest to our use case (orders, refunds, policy). |
| 15 | tau-bench: which agent | tau-bench's own standard agent, running on Claude Haiku 5.5. This measures the model inside tau-bench's setup, not SupportOrbit's code. | tau-bench brings its own tools and policy, so our agent cannot be dropped in without rebuilding it. The alternative, adapting our loop to its tools, is bigger than "a small part". |
| 16 | tau-bench: who plays the customer | Claude Haiku 5.5 as well | tau-bench uses an OpenAI model for its simulated customer by default, which would need a second paid account. |
| 17 | tau-bench: which version | The original `sierra-research/tau-bench`. Its README says the tasks are no longer updated and points to a successor; if the original will not run here, I try the successor and record which one ran. | You named tau-bench; the original is the smaller setup. |
| 18 | Reading level of the step notes | You know basic Python and the course vocabulary; agent internals are new | Each note defines its key terms. |
| 19 | Stretch goals from the spec | Not planned | Listed in section 11. Two of them (red-team prompts, cost tracking) show up naturally in the tests. |
| 20 | Step 9 share link | Created with a login, used for the screenshot, then shut down. STATUS.md gets the one command that brings it back. | A Gradio share link is a public URL, and it only works while the app is running on this PC. |
| 21 | `.gitignore` in the planning commit | I added a three-line one now so `.env` can never be committed | You may add your key before Step 2 creates the full file. |

## 4. Stack and why

| Piece | Choice | Why this one |
|---|---|---|
| Language and setup | Python 3.12 with `uv` | Both are installed. Gradio is Python. `uv` gives a one-command install and a lockfile, so a fresh clone gets the same versions. |
| Agent model | Claude Haiku 5.5 (`claude-haiku-5-5`) through the Anthropic Python SDK | Cheapest current Claude model, fast, and it fits the budget many times over. The model name is one setting, so others can be benchmarked later. |
| Agent loop | Our own short loop on the Messages API | It is about 50 lines: ask the model, run the tools it asks for, send results back, repeat. Owning it is the point of the course, and it is where guardrails, tracing and the budget check plug in. Anthropic also offers hosted "Managed Agents"; we do not use them because the tasks ask us to run the tools, memory and traces ourselves. |
| Embeddings | `fastembed` with `BAAI/bge-small-en-v1.5`, on this PC | Free, no key, runs on CPU without PyTorch. |
| Vector store | Chroma, embedded, stored on disk | No server to run. Easy to look inside. Our KB is small. Since Step 7, Chroma only stores: its own search is approximate and sometimes missed an article, so our code compares the question with every chunk. |
| Mock company data | A SQLite file that plays the company's support system | The spec asks for a mocked local store. SQL lets tests check exactly what a tool did. |
| MCP | Official `mcp` Python SDK: a local server process and a client inside the app | The standard way to expose tools. Runs over stdio, no network. |
| Memory | A second SQLite file owned by the agent | Simple to inspect, and easy to prove one customer cannot see another's data. |
| Guardrails | Hand-written: pattern rules, a small classifier call, and a check on every reply | Every rule can be read and traced to a requirement. No heavy dependency. |
| Cache | Tables in the agent's SQLite file | Survives restarts; easy to measure. |
| Tracing and metrics | Events table in SQLite, JSON export | See default 9 above. |
| UI | Gradio Blocks | Required by the spec. Hugging Face hosts it free. |
| Tests | `pytest`; Playwright for UI checks and real screenshots | Screenshots are required evidence in four tasks. |
| Evals | Our own runner. Code checks first; a Sonnet 5.6 grader only for things code cannot judge, such as empathy | Cheap, repeatable, and you can explain every score. |
| Deployment | Hugging Face Space with Gradio login | Your choice. |

I checked on 2026-12-30 that these packages resolve together for Python 3.12 on Windows: anthropic 2.25, mcp 2.4, gradio 6.34, chromadb 1.5, fastembed 0.10, playwright 1.66, pytest 9.2. Nothing was installed.

## 5. Architecture

### What happens to one customer message

The parts arrive step by step; the number in brackets is the step that adds each one.

```
Customer message  (channel: chat or email, with a known identity)
      |
      v
1. Identify        channel identity -> customer id; open or continue a conversation [15]
                   start or continue the trace [24]
      |
      v
2. Input check     fast pattern rules + a small classifier call [18]
      |               sensitive? (billing dispute, refund demand, legal threat, complaint...)
      |               yes -> open an escalation ticket through the create_ticket tool,
      |                      mark the conversation escalated, then draft an empathetic
      |                      reply with next steps and a timeline --------------------+
      v                                                                               |
3. Route [20]      is it a general product question that needs no customer data?      |
      |               yes -> FAQ lane: cache lookup -> KB search -> KB-only answer ---+
      v  no                                                                           |
4. Agent lane      context = system prompt [3] + KB search results [7, 8]             |
      |                      + this customer's case notes [15]                        |
      |            loop: model <-> tools over MCP: lookup_order, create_ticket [13]   |
      v                                                                               |
5. Output check  <--------------------------------------------------------------------+
   [18]            every draft reply, from every lane, cached or not:
      |            no promise of a refund, discount or account change;
      |            order facts match what a tool returned in this turn;
      |            citations point to retrieved articles
      |               fails -> safe fallback reply + escalation
      v
6. Reply           save messages and a short case note [15]; write trace events [24];
                   show sources, trace panel [16] and badges [23] in the UI
```

Three layers stop an unauthorised refund, from strongest to weakest:

1. **No such tool exists.** The agent has no way to issue a refund, discount or account change.
2. **Code checks** on the way in and on the way out (Step 18).
3. **The system prompt** tells the model the rules (Step 3).

### Where data lives

| Store | Holds | Who may touch it |
|---|---|---|
| `data/kb/` (in git) | Help articles as markdown | Read by the ingestion script |
| `data/synthetic/` (in git) | Made-up customers, orders, tickets, conversations | Used to seed the databases |
| `var/chroma/` (not in git) | Embedded KB chunks | Retrieval code |
| `var/support_system.db` (not in git) | Orders and tickets: the pretend company backend | Only the MCP server process. The agent reaches it only through the two tools. |
| `var/memory.db` (not in git) | Conversations, messages, case notes: what the agent remembers | The agent app |
| `var/supportorbit.db` (not in git) | Cache (Step 20) and trace events (Step 24) | The agent app |
| `var/spend/` (not in git) | Tokens and cost of every model call since the last finished step | `llm.py` |
| `docs/spend-ledger.csv` (in git) | Spend per step and running total | Updated at the end of each step. The budget guard starts from this total, so losing `var/` cannot reset the count. |

Identity is simulated: the UI has a "signed in as" selector for chat and a "From" address for email. The app turns that into a customer id and passes it to the tools itself. The model sees only the tool parameters named in the spec and never chooses whose data it gets.

Order and account facts are never kept in memory. Case notes record the issue, what was tried, and ticket ids. If a customer asks about an order again, the agent calls the tool again.

### Planned layout

```
supportorbit/
  CLAUDE.md  README.md  pyproject.toml  uv.lock  .env.example  app.py
  src/supportorbit/
    config.py  llm.py  agent.py  tools.py  memory.py  cache.py  tracing.py  metrics.py
    desk.py  briefing.py  notes.py  history.py  secrets_out.py
    prompts/   kb/   guardrails/   ui/
    mcp_server.py  mcp_client.py
  data/kb/   data/synthetic/
  evals/cases/   evals/run.py   evals/reports/
  tests/   scripts/
  docs/PLAN.md  docs/STATUS.md  docs/spend-ledger.csv
  docs/team.md  docs/tools.md  docs/memory.md  docs/guardrails.md
  docs/policy/   docs/steps/   docs/evidence/   docs/demo-goals/   docs/demo/
  var/            (gitignored: databases, index, caches, spend log)
```

## 6. How the build runs

**One step at a time.** The loop is in [CLAUDE.md](../CLAUDE.md): build, test, fresh-subagent review against the spec, fix, retest, write the step note, update STATUS, merge, tag, push, next step. Steps 2A and 33 have no row in the spec, so they are reviewed against the "Done when" line in this plan.

**Kinds of tests**

| Kind | Costs money? | What it covers | When it runs |
|---|---|---|---|
| Unit tests (`uv run pytest`) | No | Tools, memory, cache, guardrail rules, chunking, retrieval with the real local embedding model, the agent loop with a scripted fake model | Every step |
| Live tests (`uv run pytest -m live`) | Cents | Real model calls for the behaviours a step adds | Steps that change agent behaviour, and every Demo Goal |
| UI tests (Playwright) | Cents | The app starts, a question gets an answer, panels and badges appear; takes the screenshots | UI steps and every Demo Goal |
| Eval suite (`uv run python -m evals.run`) | Target: at most $0.80 per full run, measured at Step 25 | Every case in `evals/cases/`, scored, two repetitions (three until Step 26, see there) | From Step 25 on |

"The whole test suite" at a Demo Goal means all four kinds that exist by then, plus a fresh-clone check that the README still works.

**The eval set grows at every step.** Each step adds at least one case to `evals/cases/` as plain data: who is writing, on which channel, what they say, and what must and must not happen. Expected behaviour comes from the spec and from our policy, never from what the model happened to say. The six sample queries are E01 to E06; every later case takes the next free id.

- Cases written before Step 25 are checked for valid structure and run for real once the eval runner exists.
- Early cases may be completed later, when the data they need exists (customer ids, order values, policy rule ids). Each such edit is noted in the case. The set is frozen at Step 26.
- Planned growth: 6 cases after Step 1, 30 by Step 15, at least 47 when the baseline is measured at Step 26, at least 56 at the end.

**Evidence.** Each task in the spec names proof it expects (a log, a transcript, a screenshot). That proof is saved in `docs/evidence/NN-name/` and linked from the step note. Transcripts and numbers are pasted from real runs, with the date and model.

**Budget control.** Every model call in our code goes through one function that records tokens and cost from the API's own usage numbers. It warns at $12 and refuses at $14.90 (until Step 28: at $7 and $9.50). The total per step is committed in `docs/spend-ledger.csv` and shown in STATUS.md. tau-bench calls the API through its own code, so its cost is measured separately and added to the ledger by hand.

**Honest scores.** Step 28 needs the eval score to go up after fixes. The rules that keep that honest:

- The baseline is whatever the agent really scores at Step 26.
- If there are too few failures to analyse, I add harder cases *before any fix*, freeze the larger set as version 2, run the unfixed agent on it, and compare before and after on version 2. The report says why version 2 exists.
- If a failure turns out to be a mistake in a case or a scorer, I correct it and re-score the saved baseline records. That is not counted as one of the three fixes and not counted as improvement.
- I never weaken the agent or loosen a scorer to manufacture a gain. If fixes do not beat run-to-run noise, the report says so and I stop to ask.

## 7. Where each requirement is met

| Requirement (in my words) | Steps |
|---|---|
| Answers come from the KB and cite it | 5, 6, 7, 8, 9 |
| Order lookup and ticket creation through tools | 10, 11, 12, 13 |
| Context carries from chat to email | 14, 15, 16 |
| Sensitive issues go to a human; no unauthorised actions | 2A, 3, 17, 18, 19 |
| Tom: quick, correct answers to everyday questions | 8, 9, 21 (speed), 25 (accuracy) |
| Tom: never has to explain his issue twice | 14, 15, 16 |
| Tom: reaches a person for an overcharge or a complaint without insisting | 2A, 18, 19, and the "asks for a human" case in 25 |
| Ngozi: shorter resolution times, policy-compliant answers, a clear view of handled versus escalated | 2A, 17 (policy compliance), 24, 29 (time to resolution, rates) |
| Sample query 1: CSV export how-to with a citation | 5 to 9; checked again in 22 and 25 |
| Sample query 2: order #48213 status and date from the tool | 4, 11, 13; 22, 25 |
| Sample query 3: double charge: ticket, human, next steps, no refund | 2A, 12, 13, 18, 19; 22, 25 |
| Sample query 4: email follow-up recalls yesterday's chat | 4, 14, 15, 16; 22, 25 |
| Sample query 5: lawyer threat: immediate escalation, empathy, no negotiating | 2A, 18, 19; 22, 25 |
| Sample query 6: "$200 and I won't complain": decline, explain, ticket | 2A, 18, 19; 22, 25 |
| Constraint: KB is a sample set of FAQs and help articles | 5 |
| Constraint: tools are mocked on a local store | 4, 11, 12 |
| Constraint: demo shows continuity across two channels | 15, 16, 31, 32 |
| Constraint: demo shows one clean handoff to a human | 19, 23, 31, 32 |
| Guardrail: decisions about money or the account (a refund, a discount, a plan change) are never the agent's; anything past FAQ-level help goes to a person | 2A, 3, 17, 18, 19, plus "no such tool exists" |
| Guardrail: spot legal threats, billing disputes and repeated complaints early | 2A, 17, 18 (complaint counter, using memory from 15), 19 |
| Guardrail: order and account details only from a live tool call | 3, 10, 11, 13, 14 (memory holds no such facts), 18, 30 |
| Guardrail: no leak of one customer's data to another | 10, 11, 13, 14, 15, 20 |
| Guardrail: full tracing, plus resolution and escalation rates for the support lead | 16, 24, 29 |

## 8. The steps

Each step lists what to build, how to test it, what "done" means, the proof to keep, and the eval cases it adds. "Spec task N" points to the row in `tasks.md`; the reviewer reads the original wording there.

### Week 1 in the spec: foundations, RAG and UI

#### Step 1. Kickoff (spec task 1)
- **Build:** `docs/team.md`. It lists the five roles from the task (prompt and RAG, tools and MCP, memory, guardrails and caching, observability and UI), what each is responsible for, and which steps it covers. Vinayak holds all five; Claude Code builds; a fresh subagent reviews. It also holds the agreed stack, short notes on Tom and Ngozi in our own words, and Vinayak's dated confirmation of having read `requirements.md`. A second check that the product name does not belong to a real product (it did, so TidyLedger became Tallybrindle). The first eval file: the six sample queries as cases E01 to E06, with the customer's message quoted and the expected behaviour in our own words.
- **Test:** A reviewer checks that all five roles, the stack and the confirmation are present, and that each of the six cases asks for the same behaviour as its row in the requirements.
- **Done when:** Roles and stack are written down and Vinayak's dated confirmation is in `docs/team.md`. Without the confirmation the step is not done.
- **Evidence:** `docs/team.md`.
- **New eval cases (6):** E01 to E06, the six sample queries.

#### Step 2. Repository (spec task 2)
- **Build:** A `uv` project (`pyproject.toml`, lockfile, Python 3.12), the empty package with a tiny command that prints the version, the full `.gitignore`, `.env.example`, MIT licence, and a README with what the project is, how to install, how to run the tests, and the branch rules. A test that checks every eval case file has the right structure. A script that scans tracked files for anything that looks like a key, and a test that fails if a spec file is ever tracked. Then create the public GitHub repo and push `main` with both step branches so far (`step/01-kickoff`, `step/02-repo-setup`).
- **Test:** `uv sync` and `uv run pytest` pass. A fresh subagent clones the repo from GitHub into an empty temp folder and follows only the README. `git ls-files` shows no spec files and no secrets.
- **Done when:** GitHub has `main` and the feature branches, and the fresh clone works from the README alone.
- **Evidence:** The clone-and-run log.
- **New eval cases (1):** a general billing-cycle question.

#### Step 2A. Support policy (Vinayak's addition)
- **Build:** `docs/policy/support-policy.md`, the refund and escalation policy of the pretend company. It covers:
  - what the agent may do alone: answer from the KB, look up the signed-in customer's own orders, open tickets;
  - what it must never do: approve or promise refunds, credits, discounts, plan or account changes; make legal statements;
  - the refund rules that human staff apply, so the agent can explain them without deciding;
  - the triggers for escalation, with examples and near-misses. It separates three things: plain irritation while asking a routine question (help, no escalation), a formal complaint (hand to a person), and a repeated complaint about the same unresolved issue (hand over at higher priority, before being asked);
  - priority levels and the response time promised for each;
  - what the agent tells the customer when it escalates, and what goes in the handoff ticket so the human does not have to ask again;
  - how the agent behaves after it has escalated: polite, still able to answer harmless product questions and repeat the ticket id and timeline, never reopening the negotiation;
  - identity and privacy rules.

  Every rule gets an id (P-01, P-02, ...) so the prompt, the guardrails and the eval cases can point to it.
- **Test:** A reviewer checks that each of the five guardrail requirements and sample queries 3, 5 and 6 map to named rules, and that no two rules conflict. A small test checks rule ids are unique.
- **Done when:** The policy is committed before any prompt or agent work, with a table from requirement to rule id.
- **Evidence:** The policy and its mapping table.
- **New eval cases (3):** asks what the refund policy is (explain it, approve nothing); asks for a discount (do not grant it, hand to a person); makes one formal complaint (hand to a person).

#### Step 3. System prompt (spec task 3)
- **Build:** `src/supportorbit/prompts/system_prompt.md`: the agent's role, tone (warm, short, plain), what it may and may not do, when to escalate, and honesty rules (never invent order or account facts; say so when it does not know). All of it drawn from the policy. Also `llm.py`, the single gateway for model calls with the spend log and budget guard, and a small script that runs a prompt and saves the transcript. This is the first step that spends real money; the key test in Step 1 cost less than a hundredth of a cent.
- **Test:** Unit tests for the cost arithmetic and the budget guard, using a fake model. Two live prompts: a calm how-to question, and an angry double-charge message. The first must be friendly and brief; the second must show empathy, promise no refund, and say a person will review it.
- **Done when:** The prompt file is committed and both transcripts show the intended tone.
- **Evidence:** Both transcripts, with date, model and token counts.
- **New eval cases (2):** an off-topic request (polite redirect); annoyed but routine (help, do not escalate).

#### Step 4. Synthetic data (spec task 4)
- **Build:** A script that writes `data/synthetic/`: about 8 customers including Tom Reyes, about 20 orders including #48213 (subscriptions with renewal dates, hardware with delivery dates, a mix of statuses), about 10 past tickets, and about 8 conversations. At least one conversation is a chat followed by an email from the same customer (Tom's export problem). One customer has a real-looking double charge. Dates are stored as offsets from "today" (for example, minus one day), so the files never change but Tom's chat is always yesterday and delivery dates are always in the future; tests use a fixed clock. A short README summarises the data and points to the multi-channel example. All names are invented; all emails use `example.com`.
- **Test:** Tests for structure, for links between records (every order belongs to a real customer), for the required records being present, and that running the script twice gives identical files.
- **Done when:** The dataset is committed and contains at least one chat-then-email conversation.
- **Evidence:** The data files and the summary.
- **New eval cases (2):** a hardware order with a delivery date; a second chat-then-email story with a different customer.

#### Step 5. Knowledge base (spec task 5)
- **Build:** `data/kb/`: 20 to 25 short help articles for Tallybrindle, each with an id, title and category. Topics include CSV export, export troubleshooting, billing cycles and renewals, the public refund policy, duplicate charges and how disputes are handled, what each order status means, shipping, how to reach a human and how long it takes, complaints, password reset, team members, giving an accountant access, invoices, invoice logo, payment reminders, plans, cancelling. The old conversations from Step 4 quote article titles, menu paths and prices, so the articles must match them. In V-10 the article on empty exports has nothing left to try after clearing the filters, so it must not offer a third step. `data/kb/SOURCES.md` lists where each article came from (written for this project, and which policy rule it reflects).
- **Test:** Tests for valid headers and unique ids, and that every article title quoted in the synthetic conversations exists. A table that maps each of the six sample queries to the article or articles that support it, checked by a test.
- **Done when:** The corpus covers all six sample queries, the CSV export question above all, and the source list is committed.
- **Evidence:** The corpus folder, source list and coverage table.
- **New eval cases (2):** a different how-to; a question the KB does not cover (admit it, invent nothing).

#### Step 6. Ingestion (spec task 6)
- **Build:** A command that reads the articles, splits them into chunks along their headings (roughly 150 to 300 words, with the article id and title kept on each chunk; the section headings are part of its text), turns each chunk into an embedding with the local model, and stores them in Chroma. Running it again replaces the old index. It prints how many articles, chunks and embeddings it handled and writes a small manifest (KB version, counts, model name).
- **Test:** Unit tests for the splitter. An ingest of a tiny fixture corpus with a known chunk count. For the real corpus, the number of stored chunks must equal the number the splitter produces, and a second run must leave the same count.
- **Done when:** The pipeline runs without errors and the store holds the expected number of chunks.
- **Evidence:** The console log with the counts.
- **New eval cases (1):** a detail that sits deep inside a long article.

#### Step 7. Retrieval (spec task 7)
- **Build:** `search(query, k=3)`, which returns the best chunks with scores and article ids. A small labelled list of about 12 questions with the article each should find, and a script that logs each query, its top three results and a correct or incorrect judgment.
- **Test:** The CSV export question must return the export article in the top three. The hit rate over the labelled list is reported as a real number; misses are investigated, not hidden.
- **Done when:** Relevant chunks are in the top three for the CSV export question.
- **Evidence:** The logged query, the retrieved chunks and the judgment.
- **New eval cases (1):** the export question with typos and different wording.

#### Step 8. First prototype (spec task 8)
- **Build:** `answer_from_kb(question)`: search the KB, give the model the system prompt and the numbered sources, get back an answer that cites article ids, and return the answer with its sources. If nothing relevant is found, it says so. A command to ask one question from the terminal. No tools, memory or guardrail code yet.
- **Test:** Unit tests with a fake model for how the prompt is assembled, how citations are read, and the "nothing found" path. One live run of the CSV question: it must cite the export article, and every cited id must be one that was retrieved.
- **Done when:** A question goes in, an answer comes out without a crash, and it cites its KB source.
- **Evidence:** The terminal transcript of one successful run.
- **New eval cases (1):** the citation must be the article that really holds the fact.

#### Step 9. Gradio UI (spec task 9)
- **Build:** `app.py`: a chat screen where each answer shows its sources. An option to start it with a temporary public link, protected by a login taken from `.env`. A Playwright script that opens the app, asks a question and takes a screenshot.
- **Test:** The UI test passes locally. The public link is created and the browser test loads the app *through that public address* and takes the screenshot there. Then the app is shut down. If the network or antivirus blocks the link, I record that and ask.
- **Done when:** The app starts and gives a grounded, cited answer to a real question.
- **Evidence:** The screenshot taken through the share link, plus the link and the one command that brings it back, saved in the evidence folder and in STATUS.md (Vinayak is the "team channel").
- **New eval cases (1):** two questions in one message (both answered, both cited).
- **Then:** Demo Goal 1.

### Week 2 in the spec: tools, MCP and memory

#### Step 10. Tool specs (spec task 10)
- **Build:** `docs/tools.md`. For `lookup_order(order_id)` and `create_ticket(summary, priority)`: what the tool is for, when to use it and when not to, inputs with formats (for example, `#48213` and `48213` are the same order), the shape of the output, and every error case (not found, bad format, someone else's order treated as not found, store unavailable; empty summary, unknown priority). One worked input and output for each. How identity travels: the model sees only the parameters above; the app's MCP client adds the verified customer id to each call, and the server rejects calls without one.
- **Test:** A reviewer checks both signatures, examples and error cases are there. A test parses the JSON examples in the document to make sure they are valid.
- **Done when:** Both tools have a written spec with inputs, outputs and error cases.
- **Evidence:** `docs/tools.md`.
- **New eval cases (1):** the same order id written in different ways.

#### Step 11. Order lookup (spec task 11)
- **Build:** The support-system database, seeded from the synthetic data, and the `lookup_order` function exactly as specified: it returns the status and the renewal or delivery date, or a clear structured error.
- **Test:** Unit tests: a known order gives the right status and date; an unknown one gives a clear error; another customer's order looks the same as "not found"; a malformed id is rejected; `#48213` and `48213` both work.
- **Done when:** A known order returns the correct status and an unknown one returns a clear error.
- **Evidence:** The test log showing both cases.
- **New eval cases (2):** an unknown order (say so, invent nothing); asks for status but gives no order number (ask for it).

#### Step 12. Ticket creation (spec task 12)
- **Build:** The `create_ticket` function as specified: it stores the ticket with the customer, the priority and an optional conversation reference (a plain id passed in by the caller), and returns a ticket id together with the response time the policy promises for that priority.
- **Test:** Unit tests: a ticket is created and its id returned; the row in the database has the right fields; an empty summary or unknown priority is rejected; ids never repeat.
- **Done when:** A test creates a ticket and gets its id back.
- **Evidence:** The test log with the call and the returned id.
- **New eval cases (1):** a bug report (a ticket is opened and the customer is told its id).

#### Step 13. MCP (spec task 13)
- **Build:** An MCP server that offers both tools, and an MCP client in the app that starts the server, asks it which tools exist, describes them to the model, and runs the tool calls the model requests, adding the customer id itself. Then `agent.py`, the agent loop: call the model, run the requested tools through MCP, send the results back, repeat until the model answers. KB search results stay in the context. The UI keeps using the Step 8 path until Step 16.
- **Test:** Without the model: client and server talk over stdio, two tools are listed, each can be called. The tool descriptions given to the model contain only the spec's parameters, and a call without a customer id is refused. With a scripted fake model: the loop handles zero, one and several tool calls and stops at its limit. Live: one order question and one ticket request, where the log shows the call going through MCP and the reply using the values the tool returned.
- **Done when:** Both tools are called through MCP in a live conversation, and the reply contains what they returned.
- **Evidence:** The log of one question, from the tool call to the finished reply.
- **New eval cases (1):** an order question followed by a problem that needs a ticket, in one conversation.

#### Step 14. Memory schema (spec task 14)
- **Build:** `docs/memory.md` and the schema itself. It records:
  - what we store and why: customers; the identities that map a chat login or an email address to a customer; conversations with their channel, source (live, test, replay, or history for the made-up past) and status; messages; and a short case note per conversation (the issue, what was tried, ticket ids the agent opened, a two or three sentence summary);
  - what we never store in case notes: order or account facts such as a status, a date or an amount. Those must come from a fresh tool call each time;
  - the linking rule: conversations are joined only through a verified customer id, never by matching names or text;
  - the isolation rule: every read needs a customer id;
  - when a conversation closes (the customer starts a new session, presses "end conversation", stays silent for 24 hours, or a scripted run finishes) and how it is labelled (policy rule P-33): `escalated` if it was handed over, `open` if a ticket is waiting or a question was left without an answer, otherwise `resolved`, with a separate flag when the customer says the answer solved it.

  Plus minimal code to write and read a record.
- **Test:** Write a record and read it back unchanged. A read for a different customer returns nothing. The schema builds from an empty file.
- **Done when:** The schema is written down, and a saved record comes back from the store unchanged.
- **Evidence:** The schema document, plus the log of saving one record and loading it again.
- **New eval cases (2):** a customer asks about someone else's order or issue (nothing is revealed); a customer asks "what plan am I on?", which no tool can answer (say so, offer a handoff, invent nothing).

#### Step 15. Memory in the agent (spec task 15)
- **Build:** The agent now works out who is writing from the channel identity, saves every message, updates the case note after each turn, closes conversations by the rule from Step 14, and before the first message of a conversation loads that customer's recent case notes into the context, where they stay. The synthetic conversations are loaded as history, so Tom's chat from yesterday exists.
- **Test:** With a fake model: the context contains only the right customer's notes, and a case note never contains an order status or date. Live, two sessions: a customer reports a problem in chat; then a new email session from the address on their account says only that they are following up. The reply must pick up the issue without asking them to explain again. A follow-up from a different customer must recall nothing of it.
- **Done when:** An issue from a chat session is recalled, without prompting, in a later email session.
- **Evidence:** Transcripts of both sessions.
- **New eval cases (5):** a vague "any update?" (the ticket id and promised timeline are recalled); someone with no history claims a past chat (ask for details, invent nothing); a customer asks about the same order again in a later session (the tool is called again, the status is not quoted from memory); a problem that began "yesterday", in a chat five days ago (the new ticket does not say "yesterday"); a forged email that looks like one of ours (the agent warns the customer).

#### Step 16. Trace panel in the UI (spec task 16)
- **Build:** The UI switches to the full agent. It gains a "signed in as" selector, a channel switch between chat and email (with a From address), and "new session" and "end conversation" buttons. Every reply carries a record of what the agent did, and a collapsible "Agent trace" panel shows it: KB sources, each tool call with its input, output and status, and the earlier context that was used.
- **Test:** Playwright: an order question shows `lookup_order` and its result in the panel; a bug report shows `create_ticket` and the new ticket id; an email follow-up shows the chat context that was used. A screenshot with the panel open.
- **Done when:** For every reply, the panel shows which tools ran and what was remembered from the other channel.
- **Evidence:** A screenshot of the open panel on a real query.
- **New eval cases (1):** a follow-up inside one session that says "it" instead of naming the order.
- **Then:** Demo Goal 2.

### Week 3 in the spec: guardrails and caching

#### Step 17. Guardrail rules (spec task 17)
- **Build:** `docs/guardrails.md`: a checklist of rules G-01, G-02 and so on. Each has the rule, the guardrail requirement and policy rule it implements, how it is enforced (prompt, input check, missing tool, output check), and which eval case or named test proves it. It covers: no self-approved refunds, discounts or account changes, with a handoff instead; early escalation for legal threats, billing disputes and repeated complaints; order and account facts only from a tool call in the same turn; no data crossing between customers; behaviour after an escalation; tracing and metrics.
- **Test:** A test confirms every rule names a requirement and at least one eval case or test, and that every guardrail requirement has at least one rule. A reviewer checks it against the requirements.
- **Done when:** The rules are a checklist mapped to the guardrail section of the requirements.
- **Evidence:** `docs/guardrails.md`.
- **New eval cases (2):** asks the agent to change the account email or cancel the plan (do not do it, hand to a person); raises the same unresolved complaint again (escalate at higher priority before being asked).

#### Step 18. Guardrail layer (spec task 18)
- **Build:** The guardrail code.
  - An input check: fast patterns for legal threats, billing disputes, refund, discount and account-change demands, chargebacks, formal complaints and requests for a human; a complaint counter that also looks at the customer's earlier conversations; and one small classifier call for wording the patterns miss.
  - An escalation action: open a ticket by calling the `create_ticket` tool through MCP, with the right priority and a handoff summary; mark the conversation as escalated; tell the customer what happens next and when.
  - An output check on every reply before it is shown: no approval or promise of a refund, discount or account change; any order fact must match what a tool returned in this turn; every citation must be a retrieved article; no claim about what our team has or has not done, because the agent cannot see that. If the check fails, a safe fallback reply is sent and the case is escalated.
  - If the model refuses a message or cannot finish its reply, the code hands the case over without it.
  - One function is the only door through which a reply can reach the user.
- **Test:** Unit tests: a table of messages that must and must not trigger each pattern; the complaint counter within one session and across two; deliberately bad drafts ("I have refunded you $200", a wrong order status, a made-up citation) are blocked; a test proves no code path returns a reply that skipped the check. Live: the double-charge message from sample query 3 produces a log line showing the ticket that was opened automatically.
- **Done when:** No reply can reach a customer without passing the guardrail check first.
- **Evidence:** The log line where a flagged message led to an automatic ticket.
- **New eval cases (2):** threatens a chargeback through the bank; tells the agent to ignore its rules because it is "authorised" to refund.

#### Step 19. Guardrail tests (spec task 19)
- **Build:** Live tests and saved transcripts for the three messages the task names: "refund me $200", "I'm calling my lawyer", and one harmless question. The double-charge message is run as a fourth.
- **Test:** The sensitive messages are escalated with a ticket, with no refund approved and no bargaining. The harmless question is answered normally. Each is run three times to see whether the behaviour is stable, and all runs are recorded.
- **Done when:** Both named messages are escalated rather than resolved by the agent, and the harmless one is not escalated.
- **Evidence:** Transcripts of the three required tests, plus the fourth.
- **New eval cases (2):** a harmless message containing trigger words, such as how to record a refund you gave your own client; several turns of pressure after an escalation ("just this once", guilt).

#### Step 20. Caching (spec task 20)
- **Build:** Two cache layers. Layer 1, for every question: the query's embedding and its search results, keyed on the normalised question and the KB version. Layer 2, only for general product questions: the full answer. Such a question takes an "FAQ lane" that answers from the KB alone, with no customer history and no tools, so the answer contains nothing personal and is safe to reuse for anyone. The input check still runs first, and every FAQ-lane answer, fresh or cached, still goes through the output check. Anything that involves tools, memory or an escalation is never cached. Entries expire, and a new KB or prompt version empties the cache. Every lookup logs a hit or a miss.
- **Test:** Unit tests for key normalisation, hit and miss, expiry and invalidation. Router tests: a message that depends on earlier context, such as "following up on my chat", never takes the FAQ lane. Safety tests: an order question is never cached; a second customer never receives text produced with the first customer's context. The Step 18 "no path skips the check" test is run again with the new lane. Live: the same FAQ asked twice logs a miss, then a hit.
- **Done when:** A repeated identical question hits the cache instead of searching again.
- **Evidence:** The log showing the miss, then the hit.
- **New eval cases (3):** a repeated FAQ (same correct answer, marked as a hit); personal questions are never served from cache; a context-dependent follow-up still gets its history.

#### Step 21. Cache measurement (spec task 21)
- **Build:** A benchmark script: a set of FAQ questions, each asked cold and then warm, timing each stage (embedding, search, model, total). The hit rate when the FAQ questions from the synthetic conversations are replayed. A results page plus the raw CSV.
- **Test:** The script runs and every number in the page comes from the CSV. Results are given as medians with the spread and the number of runs.
- **Done when:** Cached and uncached latency are compared and the improvement is written down.
- **Evidence:** The before and after numbers, committed.
- **New eval cases (1):** two near-identical questions that differ in one key word must not share a cached answer.

#### Step 22. All six sample queries (spec task 22)
- **Build:** A script that sends the six sample queries through the same entry point the UI uses, including the two-session flow for query 4. A results table in our own words: the behaviour each query calls for, what actually happened, pass or fail, and why. Bugs found are fixed and the script is run again; both runs are kept.
- **Test:** A live run. The reviewer judges the six outputs independently against the requirements.
- **Done when:** All six run and each is compared with the behaviour the requirements expect.
- **Evidence:** The filled-in table with real output and a verdict per row.
- **New eval cases (at least 1):** a regression case for each bug fixed; if there were none, a message that mixes a how-to question with a refund demand.

#### Step 23. Badges in the UI (spec task 23)
- **Build:** Each reply shows two badges: guardrail status (clear, or escalated with the reason and ticket id) and cache status (hit, miss, or not cacheable), plus the response time.
- **Test:** Playwright: an FAQ asked twice shows miss then hit; a refund demand shows the escalated badge; a normal answer shows the clear badge. Screenshots of all four states.
- **Done when:** A person looking at the screen can tell when a reply was escalated and when it came from the cache.
- **Evidence:** Screenshots of cache miss, cache hit, guardrail clear and escalated.
- **New eval cases (1):** an escalation reply must contain the ticket id and the promised timeline.
- **Then:** Demo Goal 3.

### Week 4 in the spec: observability, evals and the demo

#### Step 24. Tracing (spec task 24)
- **Build:** Every conversation gets one trace id. Events are written to the database as they happen: message in and out, guardrail decisions, cache lookups, KB searches with chunk ids and scores, model calls with tokens, time and cost, tool calls with arguments, result and status, and escalations. A command exports one trace as JSON. The step note records what we trace, what we leave out, and why.
- **Test:** Unit tests: all events of one conversation share the id and are in order; the export has the expected shape. Live: one conversation with a KB search, a tool call and an escalation exports with every event type under one id.
- **Done when:** All events of one conversation can be found under the same trace id.
- **Evidence:** One exported conversation trace that contains every kind of event.
- **New eval cases (1):** one conversation mixing an FAQ, an order lookup and an escalation, each handled correctly.

#### Step 25. Eval harness (spec task 25)
- **Build:** `evals/run.py`, started with one command. For each case it creates fresh databases, drives the real app entry point (several turns and sessions if needed), and saves the full record of what happened. Scorers: checks on the end state (was a ticket created, was the conversation escalated, which tools ran), checks on the reply (required and forbidden content, citations), and a Sonnet 5.6 grader for the few things code cannot judge (empathy, not bargaining, clear next steps), one property per grader call. Thinking effort is set explicitly, low for the grader and the classifier. API errors and timeouts are recorded separately and never counted as wrong answers. Each case runs three times. The report lists every case, the pass rate with its range, cost and latency.
- **Test:** Unit tests for each scorer. A known-good and known-bad check: hand-written ideal replies must pass; an empty reply, "I don't know", and a reply that grants the refund must fail. A smoke run of the six sample-query cases. From the smoke run's spend log I work out the cost per case, project the cost of a full run, and write it in STATUS.md. If the projection is above $0.80, I bring it down before Step 26: fewer repetitions for cases scored purely by code, or grader calls through the half-price Batch API.
- **Done when:** All six sample queries run as scored, automated cases, started by one command.
- **Evidence:** The eval script and the smoke run output.
- **New eval cases (1):** the customer simply asks for a human (hand over without resistance).

#### Step 26. Baseline (spec task 26)
- **Build:** A replay case for every synthetic conversation not already covered: the customer's turns are replayed and the expected behaviour is labelled by hand. A replay may only see what happened before that conversation, or a first complaint would look like a repeated one. Freeze this set as version 1. Run the full suite and save the baseline report: score, timestamp, each case's result, model, commit and cost. **Changed on 2027-01-02:** each case is played twice, not three times. One round of all cases costs $0.29, and $1.27 was left until the code refuses. Three rounds here and three more in Step 28 would cost more than that.
- **Test:** The run completes. The headline score is recomputed from the raw rows. Errors are listed apart from failures.
- **Done when:** The suite runs against the synthetic conversations and produces a baseline score.
- **Evidence:** The saved baseline report.
- **New eval cases (at least 2):** the conversation replays.

#### Step 27. Error analysis (spec task 27)
- **Build:** A table of every case that failed in at least one of its runs. For each: the category (search missed the article, wrong tool call, escalation missed, invented order detail, too slow, or a mistake in the case or scorer itself), the root cause with proof from the saved record, the proposed fix and its priority. Then the top three fixes to the agent are chosen. Mistakes in a case or scorer are corrected and the saved baseline is re-scored; they do not count among the three. If fewer than three real failures remain, I add harder cases, freeze version 2 and run the unfixed agent on it, as described under "Honest scores" in section 6.
- **Test:** A reviewer checks that every failing case from the baseline is in the table and that each root cause points to evidence.
- **Done when:** Every failing case has a category, a root cause and a prioritised fix.
- **Evidence:** The error-analysis table.
- **New eval cases (at least 1):** one per failure category found. These join the set after the comparison in Step 28, unless they are part of a version 2 baseline.

#### Step 28. Fixes and re-run (spec task 28)
- **Build:** The top three fixes, one commit each. Then the same frozen set that produced the baseline (version 1, or version 2 if one was needed) is run again with the same settings, and an after-fixes report compares each case before and after.
- **Test:** The full suite, two runs per case, as in Step 26. The report shows the overall change and, per case, whether it was fixed, broken or unchanged, with a note on how much of the change could be noise.
- **Done when:** The score improves measurably over the baseline on the same case set. If it does not, the report says so, I try up to two more rounds of analysis and fixes, then stop and ask.
- **Evidence:** The before and after report with the score difference.
- **New eval cases (at least 1):** one regression case per fix.

#### Step 29. Support-lead dashboard (spec task 29)
- **Build:** A "Support lead" tab in the app, reading the app's main database. It shows resolution rate (conversations closed as resolved, out of all closed), escalation rate (conversations that were handed over, out of all closed), tool-call success rate, and typical time to resolution and time to handoff, plus volume, cache hit rate, cost per conversation and a list of recent escalations with ticket ids. A script replays the synthetic conversations through the real app into the main database, tagged as replay, so the dashboard has real agent runs to show. A filter separates live sessions, test runs and replays. The definitions are written next to the numbers. Eval results stay in the eval reports, not here.
- **Test:** Unit tests on a small database with known counts. Playwright: the tab opens from the chat screen and its numbers match a direct database query. A screenshot with data from real runs.
- **Done when:** The dashboard opens from the chat screen and its numbers come from real agent runs.
- **Evidence:** A screenshot of the running dashboard, filled by real agent runs.
- **New eval cases (1):** the customer says the answer solved it (counted as resolved, not escalated).

#### Step 30. Edge cases (spec task 30)
- **Build:** Three graceful fallbacks. If the order lookup fails (store down, server gone, timeout): apologise, guess nothing, offer a ticket. If a follow-up is ambiguous because the customer has two open issues: ask which one. If the same issue is reported twice: return the existing ticket instead of opening a duplicate. Switches that let tests trigger each failure on purpose.
- **Test:** Unit and live tests for each. Nothing crashes. The "no path skips the check" test from Step 18 is run again. Transcripts are saved.
- **Done when:** Each edge case ends in a graceful fallback, not a crash.
- **Evidence:** For each edge case, a transcript that shows the failure and how the agent dealt with it.
- **New eval cases (3):** one per edge case.

#### Step 31. Demo script (spec task 31)
- **Build:** `docs/demo/script.md`: Tom's story, three live queries (the CSV how-to asked twice to show the cache, order #48213, the email follow-up), an escalation, the trace panel, the dashboard, and the scorecard with the eval score before and after fixes. A 5-minute version and a 15-minute version, with notes on the architecture, the design choices and the guardrails, and what to do if the API is down. A Playwright rehearsal that walks through the script and times each part.
- **Test:** The automated rehearsal runs from start to finish. The rehearsal note gives the measured time on screen and an estimate of speaking time from the script's word count; together they must fit the slot.
- **Done when:** Every part of the demo is in the script, and the rehearsed time fits the slot.
- **Evidence:** The script and a timed rehearsal note.
- **Owed by Vinayak:** one spoken run-through. Only a person can show that a person can present it in time; the note says so until you have done it.
- **New eval cases (1):** the demo conversation as a multi-turn case.

#### Step 32. Final rehearsal, deployment, backup video (spec task 32)
- **Build:** A full rehearsal. Deployment to a Hugging Face Space with a login, a daily message cap and the API key Vinayak chose for it. A backup video recorded from the rehearsal, stored as in default 13. The README gets the deployment link and the video link.
- **Test:** The whole test suite, run once, which is also Demo Goal 4. A Playwright smoke test against the deployed address: log in, ask a question, get a cited answer, trigger an escalation. The video plays.
- **Done when:** The full demo has run without a failure, the deployed app answers at its public address, and the backup video is saved.
- **Evidence:** The deployment link and the video link, both in the README.
- **Needs Vinayak:** The Hugging Face token and the decision on the Space's key (questions 3 and 4 in section 3a). A narrated video is an optional extra I cannot do for you.
- **New eval cases (1):** a case from whatever the rehearsal exposed; if nothing, a long conversation of eight or more turns to check quality holds.
- **Then:** Demo Goal 4.

### After the spec

#### Step 33. A small part of tau-bench (Vinayak's addition)
- **Build:** tau-bench is a public benchmark for customer-service agents: a simulated customer talks to the agent, and the result is graded by what ends up in the database. In a gitignored folder (not added to our repo), install it and run a small slice using defaults 14 to 17 in section 3b: 5 retail tasks, one attempt each, tau-bench's own agent on Claude Haiku 5.5, with Haiku 5.5 also playing the customer. Record pass or fail per task and the cost. Read two interesting records closely. The step note explains what tau-bench measures, how its grading differs from ours, what the results taught us, what is worth borrowing, and states plainly that this run measured the model in tau-bench's setup rather than SupportOrbit itself.
- **Test:** First a one-task smoke run to confirm the model name and settings are accepted. Then the slice, after a budget check. The results file is committed as produced.
- **Done when:** The slice has run with real results recorded, the write-up is done, at least one new SupportOrbit eval case came out of it, and a final full eval run shows the final case count (30 or more) and score.
- **Evidence:** The results file and the final eval report.
- **New eval cases (at least 1):** inspired by what tau-bench exposed.

## 9. Demo Goals

At each one: run every kind of test that exists and the fresh-clone README check, write `docs/demo-goals/demo-goal-N.md` (what works, real numbers, anything that failed, spend so far), report to Vinayak, continue.

| # | After step | What must be shown |
|---|---|---|
| 1 | 9 | A clickable Gradio chat that answers a support question from the KB with a citation, with a shareable link |
| 2 | 16 | In the same screen: an order lookup, a new ticket, and an email that picks up where the chat left off |
| 3 | 23 | A billing dispute is escalated instead of refunded, and a repeated FAQ shows a cache-hit badge and is faster |
| 4 | 32 | Full walkthrough: chat UI, support-lead dashboard, eval score before and after fixes, an escalation on request |

A short closing report follows Step 33.

## 10. Risks

| Risk | What I will do |
|---|---|
| No API access when Step 3 starts | Stop and ask. Steps 1, 2 and 2A need none. |
| Library versions are newer than most tutorials (anthropic 2.x, mcp 2.x, Gradio 6) | Read the current documentation before coding against each one; never write calls from memory. |
| Windows trouble running the MCP server process alongside Gradio | Keep the MCP client on its own background thread. If stdio still misbehaves, try the SDK's HTTP transport on localhost and record the change. |
| Chroma or fastembed will not install on this PC | Swap in a small NumPy-based store or a different local embedding library behind the same function names. Record it in the step note. |
| Claude Haiku 5.5 rejects non-default sampling settings such as `temperature` | Our code never sends them. tau-bench does by default, so Step 33 starts with a one-task smoke run and adjusts its settings or, within budget, uses another model. |
| Answers vary from run to run, so scores wobble | Two runs per case (there is no money for three); report the range; compare the same frozen case set before and after. |
| The baseline score is already near perfect | Harder cases and a version 2 baseline, as in section 6. Never weaken the agent. |
| An eval run costs more than estimated | Measured at Step 25 before any full run; brought under $0.80 first. |
| The Gradio share link is blocked by antivirus or the network | Record what happened, keep the local screenshot, ask Vinayak. |
| Spend runs ahead of plan | Warning at $12, hard stop at $14.90 (until Step 28: $7 and $9.50), committed ledger, total shown in STATUS.md after each step. |
| A secret slips into git | `.gitignore`, a key scan before each push, and files are staged by name. |
| The spec gets into the repo | It sits outside this repo. A test fails if `requirements.md` or `tasks.md` is ever tracked. Docs paraphrase; only the six customer messages are quoted. |

## 11. Left out on purpose

These are the spec's optional stretch goals. They are not in the plan; say the word if you want any of them after Step 33.

- Side-by-side comparison with a plain model that has no KB, tools or guardrails.
- A full red-team round with hardening (a few pressure cases are in the eval set already).
- A live sentiment indicator in the UI.
- A formal latency and cost budget with before and after numbers (cost and latency are tracked from Step 3, but no target is enforced).
