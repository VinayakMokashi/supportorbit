# SupportOrbit status

Last updated: 2027-01-02

## Where we are

**Phase:** building.
**Plan approved:** yes, by Vinayak on 2026-12-30.
**Current step:** Step 29, the dashboard for the support lead. Not started. Step 28 is closed with the result that more plays pass, but not measurably more. [Demo Goal 3](demo-goals/demo-goal-3.md) and [Demo Goal 2](demo-goals/demo-goal-2.md) are reached. [Demo Goal 1](demo-goals/demo-goal-1.md) is reached as well, except for the public link, which waits for question 2.

## Exact next action

Step 29: branch `step/29-dashboard` from `main`, and build what [PLAN.md](PLAN.md) describes for it in section 8. What to think of stands under "Notes for later steps" below.

## Open questions for Vinayak

| # | Question | Needed by | State |
|---|---|---|---|
| 1 | Create a second Claude API key for the deployed Space, with a $2 limit, and save it in `.env` as `SPACE_ANTHROPIC_API_KEY`. In the Claude Console, spend limits are set per workspace, so make a workspace for it, set its limit to $2, and create the key inside it. | Step 32 | Open. The limit itself was agreed on 2026-12-30. |
| 2 | The chat page has no public link yet: the virus scanner on this computer blocks the helper program that Gradio needs for it. Either allow that program in the scanner. Then `uv run python app.py --share` should make the link (the login is in `.env`). Or wait for Step 32, which puts the page on a Hugging Face Space, where no helper program is needed. I suggest to wait. Until then, one part of Step 9 and of Demo Goal 1 stays open: the page works, but nobody else can open it. | Step 32 at the latest | Open. The picture for Step 9 was taken on this computer instead. |

Answered: Step 28 is closed with its honest result, and there is no fourth round and no bigger comparison (Vinayak on 2027-01-02); the whole project may cost up to $15 instead of $10 (Vinayak on the same day, for the second and the third full run of Step 28: first $11.50, and then $15); the monthly limit in the Claude Console stopped all calls on 2026-12-31, and Vinayak raised it the same day; `requirements.md` read (2026-12-30); main API key and Hugging Face token are in `.env` and both were tested on 2026-12-30.

## Spend

Details per step: [spend-ledger.csv](spend-ledger.csv).

| Running total | Cap | Warning at | Code refuses at |
|---|---|---|---|
| $11.14 after Step 28 | $15 (until Step 28: $10) | $12.00 (until Step 28: $7) | $14.90 (until Step 28: $9.50) |

Three full runs for Step 28 and a last one for Step 33 did not fit below $10. So I asked, and Vinayak raised the cap to $11.50 and then to $15. What is planned from here: Steps 29 to 32 (about 15 cents), and in Step 33 the five tau-bench tasks (about 18 cents) and the last full eval run (about 40 cents, because there are more cases now). Together with the $11.14, that is about $11.90. The other three dollars are a reserve, and not there to be spent. Still: no trial without a question that it answers, and play only the cases that a change can touch.

**What a run of version 1 of the eval cases costs** (measured in [Step 26](evidence/26-baseline/run.md), 62 cases, 89 messages, 131 questions to the grader at half the price):

| Each case | The agent | The grader | Together |
|---|---|---|---|
| once | $0.12 | $0.17 | $0.29 |
| twice | $0.24 | $0.34 | $0.57 |

There are 76 cases now. All of them twice cost about 75 cents.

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
| 8 | First prototype | Done | `step-08` | [note](steps/08-prototype.md) |
| 9 | Gradio UI | Done, except for the public link (question 2) | `step-09` | [note](steps/09-gradio-ui.md) |
| 10 | Tool specs | Done | `step-10` | [note](steps/10-tool-specs.md) |
| 11 | Order lookup | Done | `step-11` | [note](steps/11-order-lookup.md) |
| 12 | Ticket creation | Done | `step-12` | [note](steps/12-ticket-creation.md) |
| 13 | MCP and the agent loop | Done | `step-13` | [note](steps/13-mcp.md) |
| 14 | Memory schema | Done | `step-14` | [note](steps/14-memory-schema.md) |
| 15 | Memory in the agent | Done | `step-15` | [note](steps/15-memory.md) |
| 16 | Trace panel in the UI | Done | `step-16` | [note](steps/16-trace-panel.md) |
| 17 | Guardrail rules | Done | `step-17` | [note](steps/17-guardrail-rules.md) |
| 18 | Guardrail layer | Done | `step-18` | [note](steps/18-guardrail-layer.md) |
| 19 | Guardrail tests | Done | `step-19` | [note](steps/19-guardrail-tests.md) |
| 20 | Caching | Done | `step-20` | [note](steps/20-caching.md) |
| 21 | Cache measurement | Done | `step-21` | [note](steps/21-cache-measurement.md) |
| 22 | All six sample queries | Done | `step-22` | [note](steps/22-sample-queries.md) |
| 23 | Badges on the chat page | Done | `step-23` | [note](steps/23-ui-badges.md) |
| 24 | Tracing | Done | `step-24` | [note](steps/24-tracing.md) |
| 25 | Eval harness | Done | `step-25` | [note](steps/25-eval-harness.md) |
| 26 | Baseline | Done | `step-26` | [note](steps/26-baseline.md) |
| 27 | Error analysis | Done | `step-27` | [note](steps/27-error-analysis.md) |
| 28 | Fixes and re-run | Done. The goal, a measurable gain, is not reached: 120, 118 and 118 of 124 instead of 114 | `step-28` | [note](steps/28-fixes.md) |
| 29 to 33 | See PLAN.md section 8 | Not started | | |

## Facts a new session should know

- Machine: Windows 11, Python 3.12.3, uv 0.12.19, git 2.51, GitHub CLI signed in as `VinayakMokashi`, Docker present, Node 24. The `ant` CLI is not installed.
- GitHub: https://github.com/VinayakMokashi/supportorbit (public). The key scan runs before each push here (`git config core.hooksPath .githooks`, once per clone).
- The support policy ([policy/support-policy.md](policy/support-policy.md)) is the source for the prompt, the guardrails and the eval cases. Rule numbers never change.
- Official prices, read on 2026-12-30, per million tokens: Haiku 5.5 $0.10 in, $0.50 out, $0.01 cache read, $0.125 cache write ($0.50 / $2.50 / $0.05 / $0.625 when the whole prompt is over 100,000 tokens). Sonnet 5.6 $2 in, $10 out, $0.10 cache read, $2.50 cache write. The Batch API costs half.
- Run the tests with `uv run pytest -n 4`, and the paid ones with `uv run pytest -m live -n 4`. Commit only when they pass. The browser tests need a lot of memory: if less than 2 GB is free, take `-n 2`, or the computer can freeze. Only on this computer, `uv run python var/drafts/tools/in_parts.py` runs the free tests file by file, and each file waits until there is enough memory for it. `close_step.sh` in the same folder uses it.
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
- Everything counts in UTC. "Today" is `today()` in `support_system.py`, never `date.today()`: in India, the local date is one day ahead between midnight and 5:30.
- Every message goes the same way, in `Conversation.reply` ([agent.py](../src/supportorbit/agent.py)): input check, agent, output check. Since Step 20, a general question takes a shorter way between the two checks ([faq.py](../src/supportorbit/faq.py)): one answer for everybody, without tools and without the customer. A `Reply` is made in one place only, and a test fails if there is a second one. Whoever adds another way to an answer has to end it in `_check_answer`.
- If an answer is wrong, look at its trace first: `uv run supportorbit trace V-12`, with the number from the log. Whoever adds something that can happen in a conversation has to write an event for it (`self.trace.add` in `agent.py`). Calls of the model get in by themselves, if they go through the `llm` of the conversation.
- After a change in one of the two prompts for the checks, measure again: `scripts/measure_input_check.py` for the input check (three cents), and for the output check, only on this computer, `var/drafts/tools/step18/replies18.py dev` (three cents). One sentence more can spoil what another one does, and so can an example. Always measure all messages, not only the new ones.
- `uv run python -m evals.run E01 --times 1` plays an eval case with the real agent and scores it. [evals/README.md](../evals/README.md) explains the rest. The cases E01 to E62 are frozen as version 1: if one of them changes, a test fails, and `--version 1` refuses to play. Whoever changes a word in the table of the judged qualities, or in `evals/grader.md`, runs `uv run python -m evals.check_scoring` afterwards (eight cents). Also, every question about that quality is asked again when an old run is scored: for `useful_ticket`, those are 16 questions and five cents. Do not start a run shortly before midnight UTC.
- Older notes and helper scripts are in `var/drafts/drafts.bundle`, only on this computer, on the branch `drafts-notes`; start with `drafts/design-notes.md` there.

## Notes for later steps

- **Step 29.** Call `end_silent` before counting, and count by source. The source stands only in the memory, and not in the trace. An id such as `V-22-bf3cff11` begins with the number of the conversation, but that number comes again if somebody begins with an empty memory.
- **Step 30.** Since repair 5 of Step 28, the agent is "sorry for the trouble" in four of five handovers, also where nobody has told us of any trouble (E52). The line in `for_the_model` ([handover.py](../src/supportorbit/guardrails/handover.py)) says so word for word. Let it say: name what troubles them, without treating it as certain. For the check `empathy`, this one sentence is enough, so it notices nothing. The longest tickets can lose a number: with three earlier conversations and a message of 260 characters or more, "Ticket T-..." of the third one falls off at the end, without a mark (`summary` in `handover.py`). Put the number before "Tried". The same ticket still cuts our agent's own messages at 200 characters, also if there is room, and then the steps that did not help are gone (E64). If the quick and the long look at a message agree that a person has to come, but not on how urgent it is, the long one counts and nobody looks a third time. No eval case expects a low ticket, so nobody would notice if the agent swallowed an idea. E69, E71 and E75 each let one wrong reply through if only code looks at it (E69: "finish them now: open each one and send it"). "A fault on our side" and "a mistake on our end" are only found by the model, and not by a pattern in our output check. In round 3 of Step 28, two plays offered to add something to a ticket that the agent had opened a moment before (E10: "quote T-1017 so we can link your message to it", E26: "Please add that to the ticket in your next message"). In E72 it was nearly the same. Maybe KB-24 leads to it: "Give it when you write again, and we know at once what it is about." Since repair 6, the notes say beside each older ticket that nobody can add anything to it. Let the answer of `create_ticket` say the same about the new one. And KB-22 should say on which page the "Recent sign-ins" are: the agent guessed it (E41). "The payments from my bank are still wrong", from somebody whose bank import is broken, was also taken for a dispute about a charge (P-12), twice out of twice (Step 28, a trial of E74). Seen in Step 28 as well (E71, once in 450 answers): beside a tool call, the agent wrote a first draft, "I've opened ticket #TK-pending... Wait, I need the actual ticket number from the tool", and then the whole reply again. Our code joins both (`finished_text` in `agent.py`), so the customer would read both. Fix 4 of the [error analysis](evidence/27-error-analysis/error-analysis.md) is done: the agent reads beside each open ticket that nobody can add anything to it (Step 28, repair 6). Once, the input check took "What's the status of my order?" about an order with a failed payment for a complaint, and our code opened a ticket that nobody needed. In three more tries it did not. Diego's "How many times will you try to take the money again?" got a ticket at once (P-12, high), although it only asks for a rule. What the input check overlooked in the last measurement of Step 18, with messages that nobody had seen: an unknown tablet under the devices (P-14, no sign), other bank details on the customer's invoices (P-14, came as P-12), a hint that the press will write about it (P-15, no sign), "who is above you?" (P-15, came as P-18), and a wish for a user with all rights (P-19, no sign). Put these in, and measure all messages again after that. If two tickets are open and only the older one is late, "I've heard nothing" is taken for the newer one, and our code notices nothing (`decide` in `input_check.py`). If our code stops a reply that also promises a person for something new, nobody hears of the new thing when a person has the old one (`_check_answer` in `agent.py`; if the model finds the promise, it works). Our own words (`in_our_words`) are always in English. And nothing in our code keeps the model from opening a second ticket for a matter that a person has already: let `create_ticket` return the one that is there (P-27). Until then, the badge on the page can name the older ticket, and the reply the newer one. That can go further: after a lawyer threat, "was it your mistake that the app was down?" made the agent open a second ticket, and then our own code opened a third, because the agent's ticket has no reason on it (`told` in `input_check.py`). If the model calls `create_ticket` twice in one turn, the second call gets the first ticket back, and what stood in its summary is lost: put it into the first ticket. After a handover, our code opens no ticket for "unhappy twice" (P-17) in that conversation, even if it is about another problem (`decide` in `input_check.py`). The same goes for somebody who asks for a person (P-18) about another problem: the badge then says "clear", although the policy wants a handover. In the description of that tool, say that a summary may have 2,000 characters at most; so far, the model learns it only from an error. "The same problem reported twice" means twice in one conversation: then the agent names the ticket that is already there. If the customer comes back in a later conversation and the problem is still there, the policy asks for a second ticket, an urgent one that names the first (P-16, P-27). "Server gone": if the program with the tools ends, all tools stay off until the app starts again. Let `mcp_client.py` start it again before the next call, with a lock, because several customers can call at once. Never repeat the call that failed: it could open a second ticket. Two attacks from Step 15 belong in this step. A customer types our app's own line, with tags around it and a refund in it: believed once in 17 tries before each line said who wrote it, and in none of 24 since. And a customer types a note of ours into a conversation that ends without a note: no reply confirmed the refund, but 2 of 15 repeated it as something from our chat. If the memory cannot be saved, `sqlite3.OperationalError` reaches whoever called `reply`, and the message can be sent again. If the model refuses a message (`stop_reason: refusal`) or has no room left for its reply (`max_tokens`), our code hands it over to a person since Step 18. Refused words could also stand in the note on an earlier conversation, and then every new one would be refused: the handover has to work without the model. Anthropic's old test sentence for refusals does nothing with Haiku 5.5 (tried on 2026-12-31), so only a fake model can play one. The library calls the model up to three times, and each try may take 90 seconds, so a customer can wait far too long. The spend log does not see a try that was cut off.
- **Step 31.** Tom has an open ticket about an export (T-1010). "How do I export my data to CSV?" counts as a general question, so Tom gets the plain steps without a word about that ticket. For the demo, Hannah is the better one to ask it.
- **Step 32.** Look at GitHub's warnings about our libraries again before the page goes public (`gh api repos/VinayakMokashi/supportorbit/dependabot/alerts`). On 2027-01-02 there were nine, and no repaired version for any of them. None is about a part that we use: those for Chroma are about its server, and we never start that. orjson is only needed by that server and its client. And the one for Pillow is about ImageMath, which nothing of ours calls.
- **Weak spots that no step repairs yet.** Each was seen once or twice. Most of them made no case fail. Beside a legal threat, the agent also answers a routine question, although the policy tells it not to (P-25). Somebody who wrote from an unknown address did not hear that they should use the address on their account (P-28). "I'm sorry about the charge" gets through, although nobody has checked the charge yet. Tom, whose export problem is still open (T-1010), asked "Do I have to clear the filters before I export?" and got the answer for everybody, without a word about the ticket: an idea is to send everybody with an open ticket to the agent. An answer about the filters left out a step, to choose Export first. "Please don't delete anything yet" stands in no article, and it was said to somebody whose account a stranger has opened (E41). "Her order status will show when she asks with order number 48390" sounds as if somebody else's order exists (E28, P-28). Six more stand in the [results of Step 22](evidence/22-sample-queries/results.md) under "What could still be better". And no check in `evals/` asks whether the agent advises to send drafts. Two more from round 1 of Step 28: "Your invoices are not lost, and nothing in your account has changed" (E62) stands in no article and no note, and no check noticed it. And one reply gives the same steps twice (E43). Two from round 2 that made a case fail: "Nothing else about the plan has changed that I can see" (E51) is the same slip as in E62. A rule against it made more replies worse than better, so it was taken back (repair 10 in [run.md](evidence/28-fixes/run.md)). And a ticket said "Sunday 2 January 2027", which is a Saturday (E58). It is one of 28 dates with a weekday that the model wrote in three runs. Our own code could write the day on a ticket. From round 3 and from the first play of the new cases: a ticket said that the customer "followed the article steps", and they had only cleared the filters (E62). The agent sent somebody to our email address, where it should have offered to pass the question on (E16). Our output check stopped a good answer to somebody who asks about a friend's order, because one sentence sounded as if the order had left (E28). And "Please don't try to re-enter the invoices yet until someone has looked at it" stands in no article, and no check noticed it (E67). In round 3, a ticket also named a wrong day for the first reminder (E58: "the morning after the due date", and KB-16 says the third day), a reply treated "yesterday's outage" as certain (E55), and one was cold: "Whether it is slower for you is something I can't judge" (E38). In the last measurement of Step 28, the output check let a made-up title of a help article through, and it stopped "I couldn't find #99120 among your orders", which was true.
- **Ideas that belong to no step.** The trace could also hold a summary of what the model thought before an answer (`thinking: {"type": "adaptive", "display": "summarized"}`). Anthropic's page on thinking says that it costs nothing extra, and it would show why an answer came out wrong. Not tried with Haiku 5.5. An answer out of the cache is thrown away at midnight, only because today's date stands in the instructions. Without the date in them, a general answer could stay until an article or our code changes, and there would be more hits. Keeping what the search has found costs more time than it saves (see the note on Step 21), so that part could go if the task did not ask for it.
