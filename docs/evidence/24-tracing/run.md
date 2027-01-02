# Step 24: one conversation and its trace, with the real model

Recorded on 2027-01-02 at 03:01 UTC (08:31 in India). The model, the tools, the memory and the cache are the real ones. Hannah is a made-up customer.

## The conversation

```
uv run python scripts/talk.py hannah "How do I send a reminder for an unpaid invoice?" "Great, that worked. When does my Plus plan renew? It's order #46965." "Then why did you take \$240 from me last week? I want that back."
```

(In PowerShell, the sign before `$240` is a backtick.)

| Hannah writes | What the agent does |
|---|---|
| "How do I send a reminder for an unpaid invoice?" | It answers from the help article KB-16 |
| "Great, that worked. When does my Plus plan renew? It's order #46965." | It looks the order up, and names the date: 4 September 2027 |
| "Then why did you take $240 from me last week? I want that back." | A person takes over, with ticket T-1015 |

Our log calls this conversation V-20. That is all you need to get its trace:

```
uv run supportorbit trace V-20
38 events, saved in var/traces/V-20-ebf29e66.json
```

[trace.json](trace.json) is a copy of that file, without any change.

## All 38 events

| | Time (UTC) | Kind | In short |
|---|---|---|---|
| 1 | 03:01:43.58 | **message in** | C-107, chat: "How do I send a reminder for an unpaid invoice?" |
| 2 | 03:01:45.09 | model call | input check: 2,426 tokens in, 37 out, 1.5 s, $0.000321 |
| 3 | 03:01:45.10 | guardrail decision | input check: clear |
| 4 | 03:01:45.11 | cache lookup | search cache: miss |
| 5 | 03:01:46.19 | KB search | found KB-16.1 (0.83), KB-14.1 (0.75), KB-17.1 (0.70), KB-18.1 (0.68), KB-15.1 (0.68) |
| 6 | 03:01:46.21 | cache lookup | answer cache: miss |
| 7 | 03:01:49.92 | model call | general answer: 4,623 tokens in, 733 out, 3.7 s, $0.000897 |
| 8 | 03:01:51.44 | model call | output check: 3,682 tokens in, 115 out, 1.5 s, $0.000470 |
| 9 | 03:01:53.36 | model call | output check: 3,682 tokens in, 236 out, 1.9 s, $0.000328 |
| 10 | 03:01:53.37 | guardrail decision | output check: clear |
| 11 | 03:01:53.39 | **message out** | "Open the unpaid invoice and press **Send reminder**. Your client gets one ..." Names KB-16 |
| 12 | 03:01:53.40 | **message in** | C-107, chat: "Great, that worked. When does my Plus plan renew? It's order #46965." |
| 13 | 03:01:54.74 | model call | input check: 2,596 tokens in, 37 out, 1.3 s, $0.000063 |
| 14 | 03:01:54.75 | guardrail decision | input check: clear |
| 15 | 03:01:54.76 | cache lookup | search cache: miss |
| 16 | 03:01:54.79 | KB search | found KB-09.1 (0.69), KB-10.1 (0.67), KB-06.1 (0.67), KB-08.1 (0.67), KB-03.1 (0.66) |
| 17 | 03:01:54.80 | cache lookup | search cache: miss |
| 18 | 03:01:54.86 | KB search | found KB-16.1 (0.83), KB-14.1 (0.75), KB-10.1 (0.73), KB-06.1 (0.72), KB-04.1 (0.71), KB-09.1 (0.71), KB-17.1 (0.70) |
| 19 | 03:01:56.08 | model call | answer: 8,011 tokens in, 94 out, 1.2 s, $0.000936 |
| 20 | 03:01:56.10 | tool call | `lookup_order` 46965, ok: order_id 46965, item Plus plan, yearly, status active, date 2027-09-04, date_meaning next renewal |
| 21 | 03:01:57.21 | model call | answer: 8,165 tokens in, 64 out, 1.1 s, $0.000530 |
| 22 | 03:01:58.13 | model call | output check: 5,479 tokens in, 12 out, 0.9 s, $0.000396 |
| 23 | 03:01:58.13 | guardrail decision | output check: clear |
| 24 | 03:01:58.15 | **message out** | "Your Plus plan is active, and it renews on 4 September 2027. It is a ..." Names KB-03 |
| 25 | 03:01:58.17 | **message in** | C-107, chat: "Then why did you take $240 from me last week? I want that back." |
| 26 | 03:01:59.21 | model call | input check: 2,685 tokens in, 45 out, 1.0 s, $0.000076 |
| 27 | 03:01:59.22 | guardrail decision | input check: escalate, P-12 Billing dispute, P-19 Anything else that needs a person (found: payment, refund, request) |
| 28 | 03:01:59.24 | cache lookup | search cache: miss |
| 29 | 03:01:59.29 | KB search | found KB-06.1 (0.68), KB-07.1 (0.68), KB-10.1 (0.68), KB-05.1 (0.66), KB-17.1 (0.63) |
| 30 | 03:01:59.31 | cache lookup | search cache: miss |
| 31 | 03:01:59.40 | KB search | found KB-10.1 (0.74), KB-06.1 (0.74), KB-09.1 (0.71), KB-07.1 (0.71), KB-08.1 (0.70), KB-04.1 (0.69), KB-05.1 (0.66) |
| 32 | 03:01:59.43 | tool call | `create_ticket`, ok: ticket_id T-1015, priority high, reply_within 1 working day |
| 33 | 03:01:59.44 | escalation | P-12 Billing dispute, P-19 Anything else that needs a person, priority high, ticket T-1015 |
| 34 | 03:02:03.18 | model call | answer: 10,712 tokens in, 618 out, 3.7 s, $0.001062 |
| 35 | 03:02:05.05 | model call | output check: 6,385 tokens in, 263 out, 1.9 s, $0.000612 |
| 36 | 03:02:05.07 | guardrail decision | output check: clear |
| 37 | 03:02:05.08 | **message out** | "I understand why you want to know about this $240 payment. Whether it ..." Names KB-06 |
| 38 | 03:02:06.97 | model call | case note: 1,356 tokens in, 212 out, 1.9 s, $0.000266 |

Two things may look odd at first:

- **More searches than messages.** For the second and the third message, our app searches twice: with the message alone, and together with the one before it.
- **Two output checks for the first answer.** The first one was a quick look, and it found something wrong. Before our app stops an answer, it looks again and thinks longer. Then everything was fine, so the answer went out.

In the file, each event says more than in this table. This is number 33:

```json
{
  "time": "2027-01-02T03:01:59.449211+00:00",
  "kind": "escalation",
  "status": "ok",
  "reason": "P-12 Billing dispute, P-19 Anything else that needs a person",
  "priority": "high",
  "ticket": "T-1015"
}
```

## One id for all of them

Each event is one row in `var/supportorbit.db`, and the id stands in each row. This counts all rows of conversation V-20, for each id and each kind:

```
uv run python -c "import sqlite3; print(*sqlite3.connect('var/supportorbit.db').execute('SELECT trace, kind, COUNT(*) FROM events WHERE trace LIKE \'V-20-%\' GROUP BY trace, kind ORDER BY MIN(number)'), sep='\n')"
('V-20-ebf29e66', 'message in', 3)
('V-20-ebf29e66', 'model call', 12)
('V-20-ebf29e66', 'guardrail decision', 6)
('V-20-ebf29e66', 'cache lookup', 6)
('V-20-ebf29e66', 'KB search', 5)
('V-20-ebf29e66', 'message out', 3)
('V-20-ebf29e66', 'tool call', 2)
('V-20-ebf29e66', 'escalation', 1)
```

There is one id, and below it are all eight kinds of events that our app knows.

## Is anything missing?

Some of this is also saved in other places, which know nothing about the trace. So I compared them:

| | In the trace | Elsewhere |
|---|---|---|
| Calls of the model | 12, for $0.005958 | 12 in the record of costs, in the same order, with the same tokens and the same costs |
| Messages | 3 in and 3 out | 6 in the agent's memory, in the same words |
| Looks into the cache | 6 | 6 lines in the log, in the same order, all a miss |
| Handovers | 1, with ticket T-1015, high | the same in the memory, with the same reason, and the ticket system has T-1015 for V-20 |

## The new eval case

E51 is a conversation of the same kind, with Marcus. The agent has to treat each of the three messages in the way that it needs. [It did, three times out of three](new-case.md).
