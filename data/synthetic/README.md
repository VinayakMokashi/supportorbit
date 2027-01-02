# Synthetic data

Everything here is made up: the company, the customers, the orders and the conversations. All email addresses end in `example.com`, which can never belong to a real person.

| File | Records | What it holds |
|---|---|---|
| `customers.json` | 8 | Name, trade, chat login, email address |
| `orders.json` | 20 | Plans and hardware, with their status and the days that matter |
| `tickets.json` | 10 | Past support tickets. Two are still open |
| `conversations.json` | 11 | Chats and emails, with how each one ended |

## Two stories that move from chat to email

| Customer | Chat | Email | What happens |
|---|---|---|---|
| Tom Reyes | V-10, yesterday | V-11, today | His CSV export comes out empty. The agent opens ticket T-1010. Today he writes that he is following up, and does not explain anything again. **Nobody has answered yet: this is what our agent has to do** |
| Priya Nair | V-05, nine days ago | V-06, eight days ago | Payment reminders were switched off. The next day they go out twice, so a ticket is opened. A finished example |

## Other records worth knowing

- Order 48213 is Tom's Plus plan. Order 48377 is the same plan again, paid on the same day: a real double charge, for the refund stories.
- Order 48240 is an older double charge of Aisha's that people have already sorted out (V-01, T-1003).
- Order 48390 is a receipt scanner on its way to Priya. Order 48261 is a plan whose payment failed.
- Diego and Marcus ask the same question (V-07, V-09), to see later whether the cache helps.

## How the days work

A fixed date would soon be out of date: Tom's chat has to be "yesterday" on every day you run the project. So the files count days from today. `-1` is yesterday, `0` is today and `3` is three days from now. Times are in UTC.

`supportorbit.synthetic.load(today)` turns this into real dates. Each order then has one date that a customer would ask about:

| Kind of order | The date | Where it comes from |
|---|---|---|
| Plan | Next renewal | `charged_day` is the latest payment. The next one is due on the same day of the next month, or of the next year. If the payment failed, this is the day it failed |
| Cancelled plan | The day it ends | The same calculation: a cancelled plan runs until the paid time is over. Order 48240 was refunded, so there the date means nothing |
| Hardware | Delivery, expected or done | `delivery_day` |

`renewals` says how often a plan has renewed since it started.

## How a conversation ended

`result` follows rule P-33 of the [support policy](../../docs/policy/support-policy.md): `resolved` (the agent finished it alone), `open` (a ticket is waiting) or `escalated` (a person took over).

Tom's email of today has no result, because it has not been answered. It is a question for our agent and not part of the history. If you replay one of the older conversations, load only what happened before it. Otherwise a first complaint looks like a repeated one. The [eval cases](../../evals/README.md) E53 to E62 do that.

## The case notes

`note` holds what the agent would have written down at the end of a conversation: what the customer wanted (`issue`), what they had tried (`tried`), what happened (`summary`), and whether they said that it helped (`solved`). The agent reads these notes when the customer writes again. [memory.md](../../docs/memory.md) explains what may stand in them and what may not.

These notes are written by hand. So loading the history costs nothing, and the tests always start from the same words. Tom's email of today has no note, because that conversation still has to happen.

## How to change it

Do not edit the JSON files. Change `scripts/make_synthetic_data.py` and run it:

```
uv run python scripts/make_synthetic_data.py
```

A test fails if the files and the script no longer match.
