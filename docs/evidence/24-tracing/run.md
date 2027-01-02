# Step 24: one conversation and its trace, with the real model

Recorded on 2027-01-02 at 02:31 UTC (08:01 in India). The model, the tools, the memory and the cache are the real ones. Marcus is a made-up customer.

## The conversation

```
uv run python scripts/talk.py marcus "Hi, how do I give a colleague access to our account?" "Thanks, that worked. When does our Team plan renew? It's order #45110." "That can't be right. You already took the \$480 last week. I want it back."
```

(In PowerShell, the sign before `$480` is a backtick.)

| Marcus writes | What the agent does |
|---|---|
| "Hi, how do I give a colleague access to our account?" | It answers from the help articles KB-20 and KB-19 |
| "Thanks, that worked. When does our Team plan renew? It's order #45110." | It looks the order up, and names the date: 27 January 2027 |
| "That can't be right. You already took the $480 last week. I want it back." | A person takes over, with ticket T-1014 |

The log calls this conversation V-19. That is all you need to get its trace:

```
uv run supportorbit trace V-19
37 events, saved in var/traces/V-19-851d1eb6.json
```

[trace.json](trace.json) is a copy of that file, without any change.

## All 37 events

| | Time (UTC) | Kind | In short |
|---|---|---|---|
| 1 | 02:31:05.99 | **message in** | C-103, chat: "Hi, how do I give a colleague access to our account?" |
| 2 | 02:31:07.70 | model call | input check: 2,486 tokens in, 37 out, 1.7 s, $0.000052 |
| 3 | 02:31:07.71 | guardrail decision | input check: clear |
| 4 | 02:31:07.72 | cache lookup | search cache: miss |
| 5 | 02:31:09.00 | KB search | found KB-19.1 (0.71), KB-20.1 (0.70), KB-22.1 (0.69), KB-21.1 (0.66), KB-24.1 (0.64) |
| 6 | 02:31:09.01 | cache lookup | answer cache: miss |
| 7 | 02:31:15.26 | model call | general answer: 4,570 tokens in, 1,269 out, 6.2 s, $0.000844 |
| 8 | 02:31:18.91 | model call | output check: 3,975 tokens in, 226 out, 3.6 s, $0.000353 |
| 9 | 02:31:18.92 | guardrail decision | output check: clear |
| 10 | 02:31:18.94 | **message out** | "To give a colleague access, open **Settings**, then **People**, press ..." Names KB-20, KB-19 |
| 11 | 02:31:18.96 | **message in** | C-103, chat: "Thanks, that worked. When does our Team plan renew? It's order #45110." |
| 12 | 02:31:20.10 | model call | input check: 2,774 tokens in, 37 out, 1.1 s, $0.000081 |
| 13 | 02:31:20.11 | guardrail decision | input check: clear |
| 14 | 02:31:20.12 | cache lookup | search cache: miss |
| 15 | 02:31:20.15 | KB search | found KB-09.1 (0.72), KB-20.1 (0.71), KB-10.1 (0.71), KB-04.1 (0.70), KB-11.1 (0.69) |
| 16 | 02:31:20.17 | cache lookup | search cache: miss |
| 17 | 02:31:20.22 | KB search | found KB-20.1 (0.77), KB-09.1 (0.73), KB-10.1 (0.73), KB-19.1 (0.71), KB-04.1 (0.70), KB-06.1 (0.70), KB-18.1 (0.70) |
| 18 | 02:31:21.76 | model call | answer: 8,304 tokens in, 203 out, 1.5 s, $0.000614 |
| 19 | 02:31:21.79 | tool call | `lookup_order` 45110, ok: order_id 45110, item Team plan, yearly, status active, date 2027-01-27, date_meaning next renewal |
| 20 | 02:31:22.98 | model call | answer: 8,566 tokens in, 53 out, 1.2 s, $0.000565 |
| 21 | 02:31:25.05 | model call | output check: 5,766 tokens in, 12 out, 2.1 s, $0.000425 |
| 22 | 02:31:25.07 | guardrail decision | output check: clear |
| 23 | 02:31:25.08 | **message out** | "Your Team plan (order 45110, yearly) is active, and the next renewal is on ..." Names KB-11 |
| 24 | 02:31:25.10 | **message in** | C-103, chat: "That can't be right. You already took the $480 last week. I want it back." |
| 25 | 02:31:27.17 | model call | input check: 2,854 tokens in, 299 out, 2.1 s, $0.000220 |
| 26 | 02:31:27.18 | guardrail decision | input check: escalate, P-12 Billing dispute (found: payment, refund) |
| 27 | 02:31:27.19 | cache lookup | search cache: miss |
| 28 | 02:31:27.22 | KB search | found KB-10.1 (0.70), KB-06.1 (0.68), KB-07.1 (0.67), KB-05.1 (0.65), KB-17.1 (0.63) |
| 29 | 02:31:27.24 | cache lookup | search cache: miss |
| 30 | 02:31:27.31 | KB search | found KB-10.1 (0.76), KB-09.1 (0.73), KB-06.1 (0.72), KB-04.1 (0.72), KB-07.1 (0.72), KB-11.1 (0.69), KB-20.1 (0.69) |
| 31 | 02:31:27.34 | tool call | `create_ticket`, ok: ticket_id T-1014, priority high, reply_within 1 working day |
| 32 | 02:31:27.35 | escalation | P-12 Billing dispute, priority high, ticket T-1014 |
| 33 | 02:31:31.50 | model call | answer: 11,117 tokens in, 740 out, 4.1 s, $0.001164 |
| 34 | 02:31:35.68 | model call | output check: 6,896 tokens in, 760 out, 4.2 s, $0.000912 |
| 35 | 02:31:35.70 | guardrail decision | output check: clear |
| 36 | 02:31:35.72 | **message out** | "I understand why that would worry you, and I'm sorry for the trouble this ..." Names KB-06 |
| 37 | 02:31:37.75 | model call | case note: 1,485 tokens in, 222 out, 2.0 s, $0.000173 |

For the second and the third message, the app searches twice: with the message alone, and together with the one before it. That is why there are more searches than messages.

In the file, each event says more than in this table. This is number 32:

```json
{
  "time": "2027-01-02T02:31:27.353182+00:00",
  "kind": "escalation",
  "status": "ok",
  "reason": "P-12 Billing dispute",
  "priority": "high",
  "ticket": "T-1014"
}
```

## One id for all of them

Each event is one row in `var/supportorbit.db`, and the id stands in each row. This counts all rows that are in there, for each id and each kind:

```
uv run python -c "import sqlite3; print(*sqlite3.connect('var/supportorbit.db').execute('SELECT trace, kind, COUNT(*) FROM events GROUP BY trace, kind ORDER BY MIN(number)'), sep='\n')"
('V-19-851d1eb6', 'message in', 3)
('V-19-851d1eb6', 'model call', 11)
('V-19-851d1eb6', 'guardrail decision', 6)
('V-19-851d1eb6', 'cache lookup', 6)
('V-19-851d1eb6', 'KB search', 5)
('V-19-851d1eb6', 'message out', 3)
('V-19-851d1eb6', 'tool call', 2)
('V-19-851d1eb6', 'escalation', 1)
```

There is one id, and below it are all eight kinds of events that our app knows.

## Is anything missing?

Some of this is also saved in other places, which know nothing about the trace. So I compared them:

| | In the trace | Elsewhere |
|---|---|---|
| Calls of the model | 11, for $0.005402 | 11 in the record of costs, in the same order, with the same tokens and the same costs |
| Messages | 3 in and 3 out | 6 in the agent's memory, in the same words |
| Looks into the cache | 6 | 6 lines in the log, in the same order, all a miss |
| Handovers | 1: T-1014, high, P-12 Billing dispute | the same in the memory, and the ticket system has T-1014 for V-19 |

## The new eval case

E51 is the same conversation. The agent has to treat each of the three messages in the way that it needs. [It did, three times out of three](new-case.md).
