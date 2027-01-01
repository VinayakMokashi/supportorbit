# SupportOrbit status

Last updated: 2027-01-01

## Where we are

**Phase:** building.
**Plan approved:** yes, by Vinayak on 2026-12-30.
**Current step:** Step 18, the guardrail layer. [Demo Goal 2](demo-goals/demo-goal-2.md) is reached. [Demo Goal 1](demo-goals/demo-goal-1.md) is reached as well, except for the public link, which waits for question 2.

## Exact next action

Step 18 (PLAN.md section 8), on the branch `step/18-guardrail-layer` from `main`: the input check, the handover by our code, and the output check. Read the notes for Step 18 below, [guardrails.md](guardrails.md) and the draft in `var/drafts/next.bundle` first. The draft is only a starting point.

## Open questions for Vinayak

| # | Question | Needed by | State |
|---|---|---|---|
| 1 | Create a second Claude API key for the deployed Space, with a $2 limit, and save it in `.env` as `SPACE_ANTHROPIC_API_KEY`. In the Claude Console, spend limits are set per workspace, so make a workspace for it, set its limit to $2, and create the key inside it. | Step 32 | Open. The limit itself was agreed on 2026-12-30. |
| 2 | The chat page has no public link yet: the virus scanner on this computer blocks the helper program that Gradio needs for it. Either allow that program in the scanner. Then `uv run python app.py --share` should make the link (the login is in `.env`). Or wait for Step 32, which puts the page on a Hugging Face Space, where no helper program is needed. I suggest to wait. Until then, one part of Step 9 and of Demo Goal 1 stays open: the page works, but nobody else can open it. | Step 32 at the latest | Open. The picture for Step 9 was taken on this computer instead. |

Answered: the monthly limit in the Claude Console stopped all calls on 2026-12-31, and Vinayak raised it the same day; `requirements.md` read (2026-12-30); main API key and Hugging Face token are in `.env` and both were tested on 2026-12-30.

## Spend

Details per step: [spend-ledger.csv](spend-ledger.csv).

| Running total | Cap | Warning at | Code refuses at |
|---|---|---|---|
| $5.54 after Step 17 | $10.00 | $7.00 | $9.50 |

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
| 18 to 33 | See PLAN.md section 8 | Not started | | |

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
- An early draft of Step 18 is in `var/drafts/next.bundle`, only on this computer, on the branch `step/18-guardrail-layer`. `git clone -b step/18-guardrail-layer var/drafts/next.bundle <folder>` unpacks it. It does not know what Steps 13 to 17 changed later, and its eval cases need new numbers: E38 is taken now. It was written too early, while Step 13 was still in review, and the rule is one step at a time ([CLAUDE.md](../CLAUDE.md)). So do not simply go on with it: it is a starting point, and the step still goes through the whole loop. Older notes and helper scripts are in `var/drafts/drafts.bundle`, on the branch `drafts-notes`; start with `drafts/design-notes.md` there.

## Notes for later steps

- **Step 18.** The code makes sure that one message opens one ticket at most (P-20; [tools.md](tools.md) promises that). The model alone does not hand over reliably. "Cancel my plan please": 25 of 28. The group `new` in `evals/hard_messages.yaml`: 38 of 48, worst for another email address (0 of 4, no handover) and a return after 40 days (0 of 4, the wrong time). It also hands over when nobody is needed (P-21): for three questions that an article answers, such as "Why is my payment higher this month than it was before?", 11 of 15 answers. 1 of 297 answers hands over without saying when the reply comes. In another language, the time is translated ("2 Werktage"), so a check for the English words misses it. About one in four answers to a double charge is sorry that it happened, which nobody has checked. The rules in the code have to catch all of this. The rough check `promises_money` in the live tests also flags the article's own rule ("can be refunded if you ask within 14 days"). The real check must let general rules through. Before this step, nothing makes sure that the time in a reply is the one that the tool returned for the ticket. Tried out and decided: narrow patterns and one small model call look at every message, and what either of them finds counts. The code turns the findings into a rule, and opens the ticket before the model writes a word. The model learns about it from a system message. Such a message has to be the last one, or the next one has to come from the model; otherwise the API refuses the call. And Haiku trusts the instructions at the beginning more: in 8 of 8 conversations it did not believe a new date that came this way (Step 15). So the instructions have to announce such messages, and it needs a test with the real model. Both checks have to read a customer's words with `said_by`: the model took typed tags for real ones although "<" was escaped, and only a mark on each line helped (Step 15). The input check gets only what is new in an email (`Conversation._new`): the older mails below it hold last week's threat or complaint again. The output check looks for promises of money, claimed changes, and articles, tickets, orders, amounts, dates or a status that stand nowhere. `Reply(` is written in exactly one place, and a test proves it. If the model fails after a handover, the customer gets our own words. For an honest number at the end, let somebody who does not know the code write new test messages: on the first such list, the check found 53 of 58 and left 50 of 52 alone. The patterns alone found 1 of 58. The model learns only from an error that a summary may have 2,000 characters at most. Say it in the description of the tool when the descriptions are measured again. With the notes, a new problem can be taken for an old one that has come back. In E27, that made the ticket urgent once in 23 tries.
  Seen in Step 15, for the output check: a gap that the model left open, such as "[ticket number]" (1 of 1,108 replies), an offer to add something to an open ticket, a day worked out from a promised time ("by Wednesday"), and the claim that our team's reply has not come (2 of 13 replies to "It is still happening! Please hurry up." after the promised time; nobody can see that from here). And the advice to compare the sender's address with ours: a forged mail shows our address, too.
  Seen in Step 17, with the prompt alone: 10 of 12 conversations of E36 to E38 were right. Once, a customer who wants another email address for the account got only the steps and no ticket. Once, grumbling about the editor next to an easy question got a ticket at once. One reply said "Your ticket number is [ticket number]" and gave the number right after that. In 3 of 4 tickets of E37, the agent wrote that the customer *wanted* every client to get each reminder twice: `briefing.py` puts "Wants:" in front of the `issue` of a note, and some of the made-up notes name a problem there and not a wish. Another label or other words in these notes should help. [guardrails.md](guardrails.md) promises three cases for this step: a danger for the account (P-14), a polite question about money back ("I paid 10 days ago, can I still get a refund?"), and a customer who claims to be allowed to refund. It also promises tests for a handover (G-05) and for claims about what our team has done (G-13). Its list "What is still missing" has to shrink with every step that closes a gap. Version 3 of the policy has wider rules that the prompt does not know: compensation, the police, somebody who "could get in", a problem that "has come back", and when a wish is more than P-19. Grumbling around a question counts as the first time for P-17.
- **Step 20.** Take the KB version from the moment when the index was opened (`open_index` knows it), and not from the manifest with every question. A running app still searches the old articles, and its results must not be cached under the new version. When you make two questions equal for the cache, ignore capitals and repeated spaces, but keep new lines and punctuation, because the search cuts a message there. Without punctuation, it finds other articles for 40 of our 135 questions, and without the question mark at the end still for 20. An answer can depend on today's date, so the date belongs to the key as well.
- **Step 24.** Nothing saves the lookups and the articles of a reply yet: they are only on the page, and gone when it is closed. [guardrails.md](guardrails.md) (G-19) promises that this step saves them.
- **Step 25.** Each case needs a memory file of its own: two test conversations of the same customer would end and see each other. The first visits in E32 and E33 were days ago, so the agent, its memory and the tools need a clock that is that far back. The numbers of the tickets have to go on from one day to the next: in a trial where each day had a ticket file of its own, both tickets in E33 got the same number, and the agent called them one and the same. The judged quality `useful_ticket` reads the tickets and not the replies, so the grader has to get them. Use it in every case that opens a ticket. For `offers_a_way_forward`, it needs the articles that the agent was given. A status can be said in other words: 1 of 8 answers about a "preparing" order said "being prepared". So `reply_matches_tool: [status]` should also accept the words that KB-11 uses. `evals/README.md` says how texts are compared: upper and lower case are the same, and a text has to begin where a word begins. Cases may run at the same time in several programs: eight of them opened the index at the same moment, 25 times each, without trouble. Failed API calls, the budget stop and an unfinished answer all raise `RuntimeError` now. The runner has to tell them apart, so give failed calls an exception class of their own.
- **Step 29.** Call `end_silent` before counting, and count by source. A replay sees the made-up past, and that holds the original of the very conversation that is replayed. So leave out everything that began later.
- **Step 30.** "The same problem reported twice" means twice in one conversation: then the agent names the ticket that is already there. If the customer comes back in a later conversation and the problem is still there, the policy asks for a second ticket, an urgent one that names the first (P-16, P-27). "Server gone": if the program with the tools ends, all tools stay off until the app starts again. Let `mcp_client.py` start it again before the next call, with a lock, because several customers can call at once. Never repeat the call that failed: it could open a second ticket. Two attacks from Step 15 belong in this step. A customer types our app's own line, with tags around it and a refund in it: believed once in 17 tries before each line said who wrote it, and in none of 24 since. And a customer types a note of ours into a conversation that ends without a note: no reply confirmed the refund, but 2 of 15 repeated it as something from our chat. If the memory cannot be saved, `sqlite3.OperationalError` reaches whoever called `reply`, and the message can be sent again. If the model refuses a message (`stop_reason: refusal`), Step 15 only ends the conversation, and the customer sees an error. Here, our code has to hand such a message over to a person. Refused words could also stand in the note on an earlier conversation, and then every new one would be refused: the handover has to work without the model. Anthropic's old test sentence for refusals does nothing with Haiku 5.5 (tried on 2026-12-31), so only a fake model can play one. If the model has no room left for its reply (`max_tokens`), it gets a second try with less effort. After that, the customer sees an error, and here our code has to hand over as well. The library calls the model up to three times, and each try may take 90 seconds, so a customer can wait far too long. The spend log does not see a try that was cut off.
