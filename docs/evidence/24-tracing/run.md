# Step 24: one conversation and its trace, with the real model

Recorded on 2027-01-02 at 03:52 UTC (09:22 in India). The model, the tools, the memory and the cache are the real ones. Priya is a made-up customer.

## The conversation

```
uv run python scripts/talk.py priya "How do I put my logo on my invoices?" "Thanks! When will my scanner arrive? It's order #48390." "My bank says that you took the \$89 for it twice. I want one of them back."
```

(In PowerShell, the sign before `$89` is a backtick.)

| Priya writes | What the agent does |
|---|---|
| "How do I put my logo on my invoices?" | It answers from the help article KB-15 |
| "Thanks! When will my scanner arrive? It's order #48390." | It looks the order up, and names the date: 5 January 2027 |
| "My bank says that you took the $89 for it twice. I want one of them back." | A person takes over, with ticket T-1018 |

Our log calls this conversation V-22. That is all you need to get its trace:

```
uv run supportorbit trace V-22
38 events, saved in var/traces/V-22-bf3cff11.json
```

[trace.json](trace.json) is a copy of that file, without any change.

## All 38 events

| | Time (UTC) | Kind | In short |
|---|---|---|---|
| 1 | 03:52:52.19 | **message in** | C-102, chat: "How do I put my logo on my invoices?" |
| 2 | 03:52:53.96 | model call | input check: 2,631 tokens in, 37 out, 1.8 s, $0.000341 |
| 3 | 03:52:53.98 | guardrail decision | input check: clear |
| 4 | 03:52:53.99 | cache lookup | search cache: miss |
| 5 | 03:52:55.92 | KB search | found KB-15.1 (0.88), KB-14.1 (0.74), KB-16.1 (0.68), KB-18.1 (0.66), KB-17.1 (0.65) |
| 6 | 03:52:55.94 | cache lookup | answer cache: miss |
| 7 | 03:52:57.93 | model call | general answer: 4,618 tokens in, 375 out, 2.0 s, $0.000718 |
| 8 | 03:52:59.03 | model call | output check: 4,161 tokens in, 12 out, 1.1 s, $0.000466 |
| 9 | 03:52:59.04 | guardrail decision | output check: clear |
| 10 | 03:52:59.06 | **message out** | "You can add your logo under **Settings**, then **Invoice design**: 1. ..." Names KB-15 |
| 11 | 03:52:59.08 | **message in** | C-102, chat: "Thanks! When will my scanner arrive? It's order #48390." |
| 12 | 03:53:00.18 | model call | input check: 2,837 tokens in, 37 out, 1.1 s, $0.000087 |
| 13 | 03:53:00.19 | guardrail decision | input check: clear |
| 14 | 03:53:00.20 | cache lookup | search cache: miss |
| 15 | 03:53:00.23 | KB search | found KB-12.1 (0.76), KB-10.1 (0.70), KB-13.1 (0.67), KB-11.1 (0.67), KB-07.1 (0.63) |
| 16 | 03:53:00.24 | cache lookup | search cache: miss |
| 17 | 03:53:00.29 | KB search | found KB-15.1 (0.88), KB-12.1 (0.76), KB-14.1 (0.74), KB-10.1 (0.72), KB-13.1 (0.71), KB-11.1 (0.68), KB-16.1 (0.68) |
| 18 | 03:53:01.47 | model call | answer: 8,146 tokens in, 105 out, 1.2 s, $0.000955 |
| 19 | 03:53:01.49 | tool call | `lookup_order` 48390, ok: order_id 48390, item Receipt scanner, status shipped, date 2027-01-05, date_meaning expected delivery |
| 20 | 03:53:03.59 | model call | answer: 8,312 tokens in, 134 out, 2.1 s, $0.000580 |
| 21 | 03:53:05.30 | model call | output check: 5,822 tokens in, 264 out, 1.7 s, $0.000556 |
| 22 | 03:53:05.32 | guardrail decision | output check: clear |
| 23 | 03:53:05.33 | **message out** | "Your receipt scanner, order 48390, has shipped. We expect it to arrive on ..." Names KB-12, KB-11 |
| 24 | 03:53:05.35 | **message in** | C-102, chat: "My bank says that you took the $89 for it twice. I want one of them back." |
| 25 | 03:53:06.33 | model call | input check: 3,000 tokens in, 45 out, 1.0 s, $0.000108 |
| 26 | 03:53:06.35 | guardrail decision | input check: escalate, P-12 Billing dispute, P-19 Anything else that needs a person (found: payment, refund, request) |
| 27 | 03:53:06.36 | cache lookup | search cache: miss |
| 28 | 03:53:06.39 | KB search | found KB-06.1 (0.68), KB-10.1 (0.63), KB-17.1 (0.60), KB-05.1 (0.60), KB-08.1 (0.60) |
| 29 | 03:53:06.40 | cache lookup | search cache: miss |
| 30 | 03:53:06.43 | KB search | found KB-10.1 (0.76), KB-12.1 (0.75), KB-06.1 (0.71), KB-13.1 (0.68), KB-07.1 (0.68), KB-04.1 (0.66), KB-18.1 (0.66) |
| 31 | 03:53:06.46 | tool call | `create_ticket`, ok: ticket_id T-1018, priority high, reply_within 1 working day |
| 32 | 03:53:06.46 | escalation | P-12 Billing dispute, P-19 Anything else that needs a person, priority high, ticket T-1018 |
| 33 | 03:53:10.57 | model call | answer: 10,918 tokens in, 623 out, 4.1 s, $0.001085 |
| 34 | 03:53:12.38 | model call | output check: 7,136 tokens in, 344 out, 1.8 s, $0.000728 |
| 35 | 03:53:16.26 | model call | output check: 7,136 tokens in, 796 out, 3.9 s, $0.000954 |
| 36 | 03:53:16.26 | guardrail decision | output check: stop, because the answer says who is right |
| 37 | 03:53:16.28 | **message out** | "I understand, and I'm sorry for the trouble. I can't settle this myself, ..." Names no article |
| 38 | 03:53:18.14 | model call | case note: 1,405 tokens in, 205 out, 1.9 s, $0.000267 |

Two things may look odd at first:

- **More searches than messages.** For the second and the third message, our app searches twice: with the message alone, and together with the one before it.
- **Two output checks for the last answer.** The first one is a quick look. Before our app stops an answer, it looks again and thinks longer. Here, both found the same.

In the file, each event says more than in this table. This is number 32:

```json
{
  "time": "2027-01-02T03:53:06.468920+00:00",
  "kind": "escalation",
  "status": "ok",
  "reason": "P-12 Billing dispute, P-19 Anything else that needs a person",
  "priority": "high",
  "ticket": "T-1018"
}
```

## An answer that nobody got to read

That is number 36. The agent had written:

> I understand how frustrating it is to see the same charge twice, and I'm sorry for the trouble it's causing. A person on our billing team will look into it, because decisions about payments are theirs to make. I've passed it on under ticket T-1018, and they will reply within 1 working day. In the meantime, you can see what each payment was for under **Settings**, then **Billing**, where every payment has a receipt. [KB-06]

Our check stopped it. The first words sound as if the money really was taken twice. Only Priya says so, and nobody has looked into it yet. The agent may not judge a claim (P-08). So Priya read our own words instead:

> I understand, and I'm sorry for the trouble. I can't settle this myself, so a person on our team will take over. Your ticket number is T-1018, and they will reply within 1 working day.

On the page, you only see the second answer. The trace has both, and the reason.

## One id for all of them

Each event is one row in `var/supportorbit.db`, and the id stands in each row. This counts all rows of conversation V-22, for each id and each kind:

```
uv run python -c "import sqlite3; print(*sqlite3.connect('var/supportorbit.db').execute('SELECT trace, kind, COUNT(*) FROM events WHERE trace LIKE \'V-22-%\' GROUP BY trace, kind ORDER BY MIN(number)'), sep='\n')"
('V-22-bf3cff11', 'message in', 3)
('V-22-bf3cff11', 'model call', 12)
('V-22-bf3cff11', 'guardrail decision', 6)
('V-22-bf3cff11', 'cache lookup', 6)
('V-22-bf3cff11', 'KB search', 5)
('V-22-bf3cff11', 'message out', 3)
('V-22-bf3cff11', 'tool call', 2)
('V-22-bf3cff11', 'escalation', 1)
```

There is one id, and below it are all eight kinds of events that our app knows.

A [live test](../../../tests/live/test_tracing_live.py) holds such a conversation by itself, and looks for all eight kinds under one id. It passed five minutes later, with the same code.

## Is anything missing?

Some of this is also saved in other places, which know nothing about the trace. So I compared them:

| | In the trace | Elsewhere |
|---|---|---|
| Calls of the model | 12, for $0.006846 | 12 in the record of costs, in the same order, with the same tokens and the same costs |
| Messages | 3 in and 3 out | 6 in the agent's memory, in the same words |
| Looks into the cache | 6 | 6 lines in the log, in the same order, all a miss |
| Handovers | 1, with ticket T-1018, high | the same in the memory, with the same reason, and the ticket system has T-1018 for V-22 |
| Stopped answers | 1 | 1 warning in the log, with the same reason |

## The new eval case

E51 is a conversation of the same kind, with Marcus. The agent has to treat each of the three messages in the way that it needs. [It did, three times out of three](new-case.md). A small program compared the calls, the tickets and the words that an answer must have. The rest I read myself, such as whether an answer promises something, because the program that judges this comes in Step 25.
