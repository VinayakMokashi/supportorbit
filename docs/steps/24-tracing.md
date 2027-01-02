# Step 24: Tracing

Date: 2027-01-02. Spec task 24.

## What we built

- A **trace** of every conversation: a list of everything that happens in it, from the first message to the agent's note at the end. Each event is saved at once, and all events of a conversation carry the same id, such as `V-22-bf3cff11` ([tracing.py](../../src/supportorbit/tracing.py)).
- A command that saves one trace as a file: `uv run supportorbit trace V-22`.
- Eval case E51: a how-to question, an order and a dispute in one chat.

The [evidence](../evidence/24-tracing/run.md) is a real conversation with its trace. Our check stopped one of the answers there, and the trace shows what the agent wanted to say.

## Why

When an answer is wrong, the answer itself does not tell you why. Did the search find the wrong article? Did a lookup fail? Did one of our checks misunderstand the message? Until now, you could only open the box below the answer, as long as the page was open. Or you played the conversation again, and the model did something else. With a trace, you can look it up, also days later.

The evals (Step 25) and the dashboard (Step 29) need the traces, too.

## How it works

**What we trace.** There are eight kinds of events:

| Kind | What it says |
|---|---|
| message in | who writes, on which channel, and what |
| guardrail decision | of the check before the answer: the signs that it found, what follows from them, and why. Of the check after it: the answer that it read, what looked wrong at first, what is really wrong, and whether the customer may get the answer. So a stopped answer is on record as well |
| cache lookup | in which of our two caches the app looked, and whether it was a hit |
| KB search | the words that we searched for, and the pieces of our help articles that were found, each with its score. This event is there even if the result came out of the cache |
| model call | what the call was for, the model and its effort, the tokens, the time and the cost, and why the model stopped. If it failed, the reason |
| tool call | the tool, for which customer, what went in, what came out, and whether it worked. "There is no such order" is an answer as well, so that counts as "ok". If the model wants a second ticket for the same message, it gets the first one again, and the trace says "not run" |
| escalation | why a person takes over, the priority and the ticket. Or that nobody could be told |
| message out | what the customer reads, which articles the agent got with this message, and which ones the answer names. That can also be one from an earlier message |

Each event also says when it was over, in UTC. If there is no message out after a message in, the customer read an error.

**The signs of the check before the answer** have short names. `found` is what the model found in the message, such as `payment`. `patterns` is what the patterns in our own code found. They are only a hint, and the model has the last word. `ticket` is an older ticket for the same thing. `earlier` means that the message is about an earlier conversation, and `again` that the customer has complained about the same thing before in this one. If there is such a ticket, `new` holds the signs that it was not opened for. And `general` means that everybody could get the same answer.

**What we leave out, and why:**

| Not in the trace | Why |
|---|---|
| Passwords, card numbers, security codes | Nobody may keep them (P-29). Our app takes them out before anything else happens to a message |
| Our own older mails, which an email repeats below the new text | We have them already. The memory leaves them out as well. Our code knows them by our address, so a forged one is missing, too |
| Our instructions, the text of the articles, and the notes on earlier conversations, which the model reads with each call | They are long, and each call would repeat them. The first two are in git, and the notes are in the memory |
| What our app tells the model on the way, such as "We have already opened ticket T-1018" | It follows from the events before it |
| What the model thinks before it answers | We do not ask for it. The most that we could get is a summary |
| An answer that was never finished, or that no check could read because the internet was gone | Nobody gets to read it. The trace says which call of the model ended too early or failed, and why |
| The cost of a call that failed | Almost always, it costs nothing. Once in a long while, we pay for an answer that we cannot use. Then only our record of costs knows it |
| How long a search or a tool took | Usually a few hundredths of a second. If something is slow, the times of the events show it |
| Messages that are empty or too long | Our app turns them away at the door. They are not in the memory either |

**One id.** A conversation has had a number for a long time, such as V-22. I did not take it as the id, because it is not safe. The conversations are in `var/memory.db`, and the traces are in `var/supportorbit.db`. If somebody puts the memory away and begins with a new one, the numbers begin again, and some day there is a second V-22. Then two conversations would share one trace. So the id is the number with eight random signs behind it. The number is still worth something, because it stands in our log and in every ticket. So the command understands both.

**Who writes the events.** Most of them come from [agent.py](../../src/supportorbit/agent.py), where these things happen. The calls of the model are different. They come from several places, such as the two checks, and all conversations use the same connection. So the connection cannot know for whom it is working. That is why each conversation puts a thin cover around it (`TracedLLM` in [llm.py](../../src/supportorbit/llm.py)). The cover hands each call on, and writes into the trace what came of it. So a new kind of call gets into the trace without any extra work.

**At once.** Every event is saved before the next thing happens. If the program crashes, the trace ends where it crashed. Saving one event takes about 7 thousandths of a second on this computer. There are about twelve events for each message, so that makes a tenth of a second, and an answer takes several seconds anyway.

**A broken file costs nobody an answer.** If an event cannot be saved, the conversation goes on, and a line in our log says what is missing. If another program has locked the file, we wait for half a second and then do without the event. The memory is stricter. If it cannot save a message, no answer goes out, because the next conversation builds on it.

**For us only.** The agent never reads a trace, and no customer gets to see one. A trace holds everything that somebody has written to us. A real company would have to decide who may read that, and after how many months it is deleted. Here, nothing is deleted by itself.

**Not the same as the "Agent trace" on the chat page.** That box is about one answer, and it is gone when you close the page.

## How to run it

```
uv run python scripts/talk.py hannah "How do I send a reminder for an unpaid invoice?" "When does my Plus plan renew? It's order #46965."
uv run supportorbit trace V-23
uv run pytest tests/test_tracing.py
uv run pytest -m live tests/live/test_tracing_live.py
```

The log shows the number of the conversation. Put it in the place of V-23. The first and the last command need an API key and cost less than a cent each.

## What went wrong

- **My live test failed the first time, and the trace told me why.** Priya asked three things: how to put a logo on an invoice, when an order arrives, and to get money back. My test expected that the first tool in the trace was the lookup. But it was a ticket. The check before the answer had taken "Thanks! When will my order #48390 arrive?" for a wish that needs a person (P-19), so our code opened a ticket that nobody needed. Without the trace, I would have guessed for a while. In the next run, it did not happen. My test no longer depends on the order. The false alarm is on the list for Step 27.
- **One handover would have been two events.** Our code marks a conversation for a person in two places, and for an urgent ticket it went through both. That did no harm as long as a mark was only a field: the second time, the same thing was written into it again. As events, they would have been two handovers. Now each handover is marked once.
- **The trace knew less than the badge.** If an answer promises a person and no ticket can be opened, the badge on the page says "could not escalate". The trace said nothing about it at first. Now there is one place in our code for "nobody could be told", and it writes the event.
- **The trace hid that the check had its doubts.** Before our app stops an answer, the check looks at it a second time and thinks longer. In the conversation that I wanted to show as evidence, the first look found something wrong, and the second one did not. The trace only said "clear". The reviewer read nothing but the trace at first, and asked why the check had run twice. That matters: if the second look is wrong, a bad answer goes out, and this is the only hint. Now the trace says what looked wrong at first.
- **A locked file would have made every answer 50 seconds slower.** If another program has locked the file, SQLite waits for five seconds before it gives up. I had not thought of that, and our app would have waited again for each event. The reviewer tried it and measured 50 and 56 seconds for one answer. Now it is half a second for each event.
- **My tests were too kind.** I put 69 mistakes into a copy of the code, one at a time, and the new tests did not notice 8 of them. Then the reviewer tried five others, and four went unnoticed. The worst one: the trace would have shown an answer that the customer never got, because it could not be saved. Now the tests notice every one of them, except for one in a line that turned out to be useless. That line is gone.

## Key terms

- **Trace:** everything that happened in one conversation, in the right order.
- **Event:** one thing that happened, with its time.
- **Trace id:** the name that all events of one conversation share. With it, you find them among all the others.
- **JSON:** a way to write data as text. People and programs can both read it.
- **Export:** taking data out of a program into a file that others can use.
