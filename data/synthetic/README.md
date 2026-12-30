# Synthetic data

Everything here is made up: the company, the customers, the orders and the conversations. All email addresses end in `example.com`, which can never belong to a real person.

| File | Records | What it holds |
|---|---|---|
| `customers.json` | 8 | Name, business, chat login, email address |
| `orders.json` | 20 | Plans with a renewal date, and hardware with a delivery date |
| `tickets.json` | 10 | Past support tickets. Two are still open |
| `conversations.json` | 10 | Chats and emails, with how each one ended |

## Two stories that move from chat to email

| Customer | Chat | Email | What happens |
|---|---|---|---|
| Tom Reyes | V-09, yesterday | V-10, today | His CSV export comes out empty. The agent opens ticket T-1010. Today he writes that he is following up, and does not explain anything again. **Nobody has answered yet: this is what our agent has to do** |
| Priya Nair | V-05, nine days ago | V-06, eight days ago | Payment reminders were switched off. The next day they go out twice, so a ticket is opened. A finished example |

## Other records worth knowing

- Order 48213 is Tom's Plus plan. Order 48377 is the same plan again, paid on the same day: a real double charge, for the refund stories.
- Aisha's order 48240 is an older double charge that people have already sorted out (V-01, T-1003).
- Order 48390 is a receipt scanner on its way to Priya. Order 48261 is a plan whose payment failed.

## How the days work

A fixed date would soon be out of date: Tom's chat has to be "yesterday" on every day you run the project. So the files count days from today. `-1` is yesterday, `0` is today and `3` is three days from now.

Plans have no renewal day in the file. It is worked out from `charged_day`, the latest payment: the next payment is due on the same day of the next month, or of the next year for a yearly plan. `renewals` says how often the plan has renewed since it started.

`supportorbit.synthetic.load(today)` reads the files and turns all of this into real dates.

## How to change it

Do not edit the JSON files. Change `scripts/make_synthetic_data.py` and run it:

```
uv run python scripts/make_synthetic_data.py
```

A test fails if the files and the script no longer match.
