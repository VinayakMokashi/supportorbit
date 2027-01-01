# Demo Goal 2: the agent looks up orders, opens tickets and remembers

Date: 2027-01-01. Code: tag `step-16`.

**Goal:** on the chat page from Demo Goal 1, the agent looks up an order and opens a ticket. When the same customer writes an email afterwards, the agent goes on where the chat ended.

**Result:** reached. Both pictures come from a fresh copy of the project from GitHub, with the real model.

## In the chat: an order, then a new ticket

Tom asks about order #48213. The agent looks it up and answers with the status and the date from the lookup. Then Tom reports that clients get every invoice twice. No help article explains that, so the agent opens ticket T-1011 and says when a person will reply.

![The chat page with two questions from Tom. The open trace below the second answer shows the call that opened the ticket](02-order-and-ticket.png)

## By email: where the chat ended

For the second picture, the same chat was played again. Then Tom writes an email that only says "following up on our chat". The agent knows what it is about, names the ticket from that chat and the one from the day before, and does not ask Tom to explain anything again. The trace shows the two notes that it read.

![Tom's email and the answer to it. The open trace shows the two earlier conversations that the agent knew about](02-email.png)

## What does not work yet

- **Handovers are still not reliable.** Nothing has changed here since Demo Goal 1: only the instructions tell the model when a person has to take over, and it does not always follow them. Steps 17 to 19 put these rules into code. They are next.
- **No public link.** The page works on this computer only. The link comes with the deployment in Step 32, see question 2 in [STATUS.md](../STATUS.md).
- **The test cases have no score yet.** There are 35 of them. The program that runs and scores them comes in Step 25.

## Numbers

| What | Result |
|---|---|
| Free tests, in a browser as well | 1,405 of 1,405 pass |
| Free tests in the fresh copy | 1,404 pass, 1 skipped: it guards the class folder, which exists only on this computer |
| Paid tests with the real model | 8 of 8 pass, here and in the fresh copy |
| Commands from the README, in the fresh copy | All work. Two were not tried: the public link, which is blocked on this computer, and `measure_answers.py`, because it costs $0.20 |
| Test cases written for the final evaluation | 35 |
| Time for an answer | 2.5 to 8.2 seconds, in the 8 answers of this demo. A lookup is the fastest, a ticket the slowest |
| Cost of an answer | $0.0008 to $0.0020, in the same 8 answers |
| Spent so far | $5.51 of $10 |

## Try it

```
uv run supportorbit ingest
uv run python app.py
```

Write something as Tom in the chat, press "New session", choose "Email", and ask if there is any news. It needs the API key in `.env`.
