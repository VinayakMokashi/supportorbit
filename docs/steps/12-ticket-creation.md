# Step 12: Ticket creation

Date: 2026-12-31. Spec task 12.

## What we built

- [tools.py](../../src/supportorbit/tools.py): `create_ticket`, the second and last tool. It saves a ticket and answers with its number and with the time in which a person replies.
- [support_system.py](../../src/supportorbit/support_system.py): the company's database now also holds the tickets, including ten old ones that we made up in Step 4.
- Eval case E26: a customer reports a bug that no help article solves.

The [test log](../evidence/12-ticket-creation/test-log.md) shows a call, the ticket number that came back, and what is in the database afterwards.

No model is involved yet. The agent learns to use this tool in Step 13.

## Why

The agent may not decide about money, accounts or legal matters. But "I can't do that" is a bad answer. A ticket turns it into a good one: "A person takes over, your number is T-1011, and they reply within 1 working day."

So this tool is the bridge between the agent and the people behind it, and three things have to be right:

- **The number is real.** It comes from the database and not from the model.
- **The promise fits the ticket.** Every priority has its own time, taken from the support policy. The customer hears that time, and the team sees the same priority. The model only chooses the priority. It could still choose a wrong one, or write another time into its reply. The checks for that come in Step 18.
- **The ticket is useful.** A person must be able to start without asking the customer to explain everything again. So the summary has to say what the customer wants, what happened, and what the agent looked up.

## How it works

`create_ticket(summary, priority)` checks its input before it does anything else. This is called validation. There must be a customer, a summary with 1 to 2,000 characters, and one of the four priorities. Somebody whose email address we do not know counts as well: their address stands where the customer id would be, and the team sees at once that nobody has checked it. If something is wrong, the function returns an error and saves nothing. Otherwise, it writes one row into the table `tickets`:

| Column | Where it comes from |
|---|---|
| number | The database counts up |
| customer, conversation | Our app. The model does not know about them |
| priority, summary | The model |
| opened | Today's date, in UTC |
| status | "open" |

**First saved, then promised.** The row is written in a transaction: it is saved completely or not at all. Only after that does the function give out the number. If the database is missing, broken or blocked, the answer is `unavailable`, and there is no ticket. Then nobody waits for a reply that never comes.

**Two at once.** If two customers write at the same moment, both want the next number. SQLite lets only one program write at a time, and the other one waits for up to 5 seconds. A test opens 40 tickets from eight threads at once and gets 40 different numbers.

**Never the same number again.** The number is the primary key of the table, the column that identifies a row. So two tickets can never share one. But normally, SQLite gives a new row the highest number plus one. If somebody deletes the newest ticket, the next customer would get its number, and two people would ask about the same ticket. The word `AUTOINCREMENT` in the table prevents that.

**After a restart.** The ten old tickets get fresh dates, just like the orders. From Step 13 on, this happens whenever the program starts. The tickets that the agent opened stay as they are.

## How to run it

```
uv run pytest tests/test_tools.py
```

To open a ticket yourself and see it in the database:

```
uv run python -c "from supportorbit import support_system, tools; support_system.refresh(support_system.today()); print(tools.create_ticket('The export is empty.', 'normal', 'C-101')); print(dict(support_system.connect(support_system.SUPPORT_SYSTEM).execute('SELECT * FROM tickets ORDER BY number DESC').fetchone()))"
```

It is free and needs no API key. Every run opens another ticket. To begin again, delete `var/support_system.db`.

## What went wrong

- **A test that only works on the right day.** I broke the tool in 22 ways to see whether the tests notice. One breakage slipped through: every ticket got the date 2026-12-31. That happened to be the day on which I ran the tests, so everything looked right. On any other day, they would have noticed. Now the test sets its own date and gives the same result every day.
- **The same mistake twice.** In Step 11, I had guarded the order number and forgotten the customer id. Here, I did it again. Many emojis are made of two halves, and a browser can send only one of them, which no database can save. I took care of that in the summary and forgot the address of the sender. A lawyer who writes from such an address would have got a crash instead of a ticket. The review found it. When one input can be bad, look at all the others right away.
- **My tests listened to the promise and never looked at the ticket.** The reviewer changed the tool so that it saved every ticket as `normal`. The customer still heard "4 working hours", the team would have seen a ticket for 2 working days, and all 116 tests passed. Now a test reads the saved ticket as well.
- **Nobody had tested the worst moment.** A ticket can also fail at the very end, when it is saved, for example because another program is reading the file. My code did the right thing. But the reviewer took that part out, and the tool promised a ticket that did not exist, without any test noticing. Now two tests block the database on purpose, once at the beginning and once at the end.

## Key terms

- **Ticket:** a request with a number that the support team works through.
- **Priority:** how urgent a ticket is. Here, it decides how soon a person replies.
- **Primary key:** the column that identifies a row, here the number of the ticket.
- **Autoincrement:** the database picks the next number by itself and never uses one again.
- **Transaction:** a group of changes that are saved together or not at all.
- **Validation:** checking input before doing anything with it.
