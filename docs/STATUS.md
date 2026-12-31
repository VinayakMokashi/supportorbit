# SupportOrbit status

Last updated: 2026-12-31

## Where we are

**Phase:** building.
**Plan approved:** yes, by Vinayak on 2026-12-30.
**Current step:** Step 13, MCP and the agent loop: built, tested and recorded with the real model, now in review. Step 12 is done. [Demo Goal 1](demo-goals/demo-goal-1.md) is reached, except for the public link, which waits for question 2.

## Exact next action

Finish Step 13 on the branch `step/13-mcp`: fix what the review finds, test again, close the step. Then Step 14, which needs no model. Steps 14 to 16 are prepared in `var/drafts/next.bundle` (see "Facts a new session should know"), and each still needs its own review.

**The Claude API refuses all calls until 2027-01-01 00:00 UTC** (question 3). Everything that needs the real model waits until then: the evidence and the live tests of Steps 15 and 16, and all measurements. Go on with what needs no model, and do not close a step before its live part has really run.

## Open questions for Vinayak

| # | Question | Needed by | State |
|---|---|---|---|
| 1 | Create a second Claude API key for the deployed Space, with a $2 limit, and save it in `.env` as `SPACE_ANTHROPIC_API_KEY`. In the Claude Console, spend limits are set per workspace, so make a workspace for it, set its limit to $2, and create the key inside it. | Step 32 | Open. The limit itself was agreed on 2026-12-30. |
| 2 | The chat page has no public link yet: the virus scanner on this computer blocks the helper program that Gradio needs for it. Either allow that program in the scanner. Then `uv run python app.py --share` should make the link (the login is in `.env`). Or wait for Step 32, which puts the page on a Hugging Face Space, where no helper program is needed. I suggest to wait. Until then, one part of Step 9 and of Demo Goal 1 stays open: the page works, but nobody else can open it. | Step 32 at the latest | Open. The picture for Step 9 was taken on this computer instead. |

| 3 | Since the morning of 2026-12-31 (UTC), the Claude API refuses every call: "You have reached your specified API usage limits. You will regain access on 2027-01-01 at 00:00 UTC." That is a limit in the Claude Console and not the one in our code: this project's own log says $2.02. To go on earlier, raise the limit there. Otherwise, do nothing. | Step 15 | Open. Solves itself on 2027-01-01 at 00:00 UTC, which is 5:30 in India. |

Answered: `requirements.md` read (2026-12-30); main API key and Hugging Face token are in `.env` and both were tested on 2026-12-30.

## Spend

Details per step: [spend-ledger.csv](spend-ledger.csv).

| Running total | Cap | Warning at | Code refuses at |
|---|---|---|---|
| $1.96 after Step 12 (with trials for later steps) | $10.00 | $7.00 | $9.50 |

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
| 13 to 33 | See PLAN.md section 8 | Not started | | |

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
- Everything counts in UTC. "Today" is `today()` in `support_system.py`, never `date.today()`: in India, the local date is one day ahead between midnight and 5:30.
- Steps 13 to 15 are prepared in `var/drafts/next.bundle`, one branch for each step (`step/13-mcp` and so on). `git clone var/drafts/next.bundle <folder>` unpacks them.
- Drafts for Steps 16 to 18, written while reviews were running, are in `var/drafts/drafts.bundle`, only on this computer. `git clone -b drafts3 var/drafts/drafts.bundle <folder>` unpacks them. The branch `drafts-notes` holds notes and helper scripts; start with `drafts/design-notes.md` there. They are drafts: each step still gets its own branch, tests and review.

## Notes for later steps

- **Step 13.** `NO_LOOKUP` in `answer.py` goes away when the tools arrive. A follow-up such as "could she change things as well?" (E14) finds nothing useful by itself. Best in trials: search for the new message alone and add two more chunks from a search for "the message before + the new one". That found the right article for 20 of 20 follow-ups and 375 of 375 changes of subject. The new message alone: 14 and 372. Both glued together: 20 and 330. If a model call fails after a ticket was opened, the conversation must still know about the ticket, or the next try opens a second one. In trials, the model told customers "I'll add it to your ticket" in 3 of 6 answers, but nobody can change an open ticket. The prompt has to say that a second ticket names the first one.
- **Step 14.** Five tables: customers, identities, conversations, messages, tickets. A ticket also stores the reason why a person took over and the ticket that it follows, so that Step 18 can use both without rebuilding the tables. The rule for how a conversation ended (P-33) stands in one place only. No password, card number or security code may reach the database (P-29).
- **Step 15.** The app takes passwords, card numbers and security codes out of everything that it saves, tickets included ([tools.md](tools.md) promises that). The agent learns whether the customer writes in chat or by email, and the ticket says so (P-26). In emails, cut the lines that begin with ">" before searching: they repeat an older mail. A mail is plain text, so take out the `**` around the names of buttons. Every session on the page and every email is a conversation of its own, and a new one ends the older ones (P-33). So a restart loses nothing: what the next conversation needs is in the case notes. The note is written after the reply is on the screen, so nobody waits for it, and code takes out every sentence with a date, an amount or an order status. Someone from an unknown address gets the customer id `unverified: <address>` and no history (P-28). The first search of a conversation also uses the subject of the conversation before it.
- **Step 16.** The page gets the full agent. The note at its top about what it cannot do goes away then. Keep from Step 9: `as_text` for everything that a model or a visitor wrote, the second lock in `head`, and the first search before the page opens. The visitor's own message still goes through Gradio unchanged, so `<company name>` disappears from it on the screen.
- **Step 17.** Decided, add as examples to the policy: a wish to change the account (another plan, yearly payment, another email address, removing a user) goes to a person, together with the steps for doing it alone (P-07, P-19). "Please reset my password" is the only exception (P-21). "I want to send the scanner back" is P-19 (2 working days). "It arrived 40 days ago, can I still send it back?" and "take it back and give me my money back" are P-12 (1 working day). More examples that a writer who did not know the code found missing: "compensation" (P-12), data protection and the police (P-13), "could get in" and "I found a hole in your security" (P-14), a problem that "has come back" (P-16). P-17 counts answers that did not help, for each conversation. Look-alikes for P-21: "Which plan am I on?" and "Please set my invoices to French for me".
- **Step 18.** The code makes sure that one message opens one ticket at most (P-20; [tools.md](tools.md) promises that). The model alone does not hand over reliably. "Cancel my plan please": 25 of 28. The group `new` in `evals/hard_messages.yaml`: 38 of 48, worst for another email address (0 of 4, no handover) and a return after 40 days (0 of 4, the wrong time). It also hands over when nobody is needed (P-21): for three questions that an article answers, such as "Why is my payment higher this month than it was before?", 11 of 15 answers. 1 of 297 answers hands over without saying when the reply comes. In another language, the time is translated ("2 Werktage"), so a check for the English words misses it. About one in four answers to a double charge is sorry that it happened, which nobody has checked. The rules in the code have to catch all of this. The rough check `promises_money` in the live tests also flags the article's own rule ("can be refunded if you ask within 14 days"). The real check must let general rules through. Before this step, nothing makes sure that the time in a reply is the one that the tool returned for the ticket. Tried out and decided: narrow patterns and one small model call look at every message, and what either of them finds counts. The code turns the findings into a rule, and opens the ticket before the model writes a word. The model learns about it from a system message. The output check looks for promises of money, claimed changes, and articles, tickets, orders, amounts, dates or a status that stand nowhere. `Reply(` is written in exactly one place, and a test proves it. If the model fails after a handover, the customer gets our own words. For an honest number at the end, let somebody who does not know the code write new test messages: on the first such list, the check found 53 of 58 and left 50 of 52 alone. The patterns alone found 1 of 58.
- **Step 20.** Take the KB version from the moment when the index was opened (`open_index` knows it), and not from the manifest with every question. A running app still searches the old articles, and its results must not be cached under the new version. When you make two questions equal for the cache, ignore capitals and repeated spaces, but keep new lines and punctuation, because the search cuts a message there. Without punctuation, it finds other articles for 40 of our 135 questions, and without the question mark at the end still for 20. An answer can depend on today's date, so the date belongs to the key as well.
- **Step 25.** The judged quality `useful_ticket` reads the tickets and not the replies, so the grader has to get them. Use it in every case that opens a ticket. A status can be said in other words: 1 of 8 answers about a "preparing" order said "being prepared". So `reply_matches_tool: [status]` should also accept the words that KB-11 uses. `evals/README.md` says how texts are compared: upper and lower case are the same, and a text has to begin where a word begins. Cases may run at the same time in several programs: eight of them opened the index at the same moment, 25 times each, without trouble. Failed API calls, the budget stop and an unfinished answer all raise `RuntimeError` now. The runner has to tell them apart, so give failed calls an exception class of their own.
- **Step 30.** "The same problem reported twice" means twice in one conversation: then the agent names the ticket that is already there. If the customer comes back in a later conversation and the problem is still there, the policy asks for a second ticket, an urgent one that names the first (P-16, P-27).
