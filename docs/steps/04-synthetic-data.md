# Step 4: Synthetic data

Date: 2026-12-30. Spec task 4.

## What we built

- [data/synthetic/](../../data/synthetic/README.md): 8 customers, 20 orders, 10 past tickets and 11 conversations, all invented. The README there is the summary, and it points out the two stories that move from chat to email.
- [make_synthetic_data.py](../../scripts/make_synthetic_data.py): the script that writes those files.
- [synthetic.py](../../src/supportorbit/synthetic.py): reads the files and gives the rest of the code real dates.
- Two eval cases: a hardware order with a delivery date (E13), and a question that goes on by email the next day (E14). The follow-up case E04 now checks that the agent can name yesterday's ticket.

## Why

An agent needs a world to work in. "What is the status of my order?" only means something if there is an order. Real customer data would be a privacy problem in a public repo, so we make up our own. That has a second advantage: we know every right answer, so we can check the agent.

The records are stories, not random rows. Tom's empty export, Aisha's old double charge and Priya's reminders each exist because a later step needs them. Random data would give us a lot of rows and no situations.

## How it works

**Days are counted from today.** The files hold numbers such as `-1` (yesterday) or `3` (in three days). `load(today)` turns them into dates:

```python
company = load(date(2026, 12, 30))
```

If the file held a real date for Tom's chat, it would be "yesterday" for one day only. A demo next week would then start with "I see you wrote to us eight days ago". With counted days, the story fits whenever you run it.

**`today` is an argument.** The function never asks the computer for the date itself. The caller passes it in, so a test can pretend that it is 29 February.

**Renewal dates are worked out.** A plan paid on 15 January renews on 15 February: the same day of the next month. That can be 28, 29, 30 or 31 days later, so one fixed number in the file would often be a day off. The file stores the latest payment, and `add_months` finds the next one. When the month is too short, it takes the last day: 31 January becomes 28 February.

**The files come from a script.** Someone who edits the JSON by hand can easily break a link without noticing. So the records live in the script, and a test runs it again and compares the files byte by byte.

**The tests check the links.** Every order needs a real customer, every ticket and its conversation must point at each other, and the old replies must promise the times that the policy gives. Those replies will be the agent's memory later, and a model tends to copy the examples it sees.

## How to run it

```
uv run python scripts/make_synthetic_data.py
uv run pytest tests/test_synthetic.py
```

## What went wrong

- **Two stories did not fit the records.** Lena complained about a price rise, but every plan cost the same before and after it. Marcus asked whether paying yearly is cheaper, although he had always paid yearly. Each record looked fine alone. The reviewer found both by reading them together, the way a support person would.
- **History can change the right answer.** In E01, Tom asked how to export his data. In the records he already has an open ticket about a broken export, so "our team is on it" would be a fair reply, and the case would have marked it wrong. Hannah, who has no earlier conversation, now asks that question.
- **My tests were too friendly.** The reviewer broke the data and the code in 31 ways, and 20 went unnoticed: for example two customers with one email address, which would have mixed up their histories. Most tests checked that the data had the right shape. Now they also check exact values. I repeated 19 breakages, and all of them are caught.
- **Random data was more trouble than it saved.** The plan asked for a random generator with a fixed start number. It gave Tom a second scanner after 25 days, and order numbers that ran backwards in time. Writing those five orders by hand was shorter.

## Key terms

- **Synthetic data:** invented data that behaves like real data.
- **Relative date:** a date given as a distance from today, not as a day in the calendar.
- **Fixed clock:** a test decides what "today" is, so its result does not depend on when it runs.
- **Referential integrity:** every link between records points to something that exists.
