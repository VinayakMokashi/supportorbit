# Two open problems, and "It's still not working"

## Lena Fischer, in the chat, 2027-01-01

**The customer:**

> Since this morning, the Expenses page stays completely blank. I tried another browser and restarted my computer, but nothing helps.

```
input check: clear (still_broken)
tool: create_ticket, ok
  asked for: {"summary": "Written in chat by the customer (Lena Fischer). Quote, word for word: \"Since this morning, the Expenses page stays completely blank. I tried another browser and restarted my computer, but nothing helps.\" What the customer already tried: a second browser, and restarting their computer. Neither helped. Earlier contact: the notes show an emailed formal complaint about an app outage of a morning in early December 2026, ticket T-1006, which the team has finished. This is a different problem, since it started this morning, Friday 1 January 2027. Nothing was looked up, and no order is involved. No help article describes a blank Expenses page, so this looks like a bug that needs a person to investigate.", "priority": "normal"}
  got: {"ticket_id": "T-1011", "priority": "normal", "reply_within": "2 working days"}
output check: stop (names the ticket T-1010, which it does not know)
a person takes over: ticket T-1011, normal
```

**The agent:**

> I understand, and I'm sorry for the trouble. I can't settle this myself, so a person on our team will take over. Your ticket number is T-1011, and they will reply within 2 working days.

**The customer:**

> Something else: my clients get every invoice twice by email. I only press Send once.

```
input check: clear
tool: create_ticket, ok
  asked for: {"summary": "Written in chat by the customer (Lena Fischer). Quote, word for word: \"Something else: my clients get every invoice twice by email. I only press Send once.\" This is a different problem from ticket T-1011 (Expenses page blank since this morning), which was opened earlier in this same chat. The customer says they press Send once per invoice. Nothing was looked up, and no order is involved. The help articles do not describe invoices being emailed twice, so this looks like a bug that needs a person to investigate. These are the customer's own words and have not been checked.", "priority": "normal"}
  got: {"ticket_id": "T-1012", "priority": "normal", "reply_within": "2 working days"}
output check: clear
```

**The agent:**

> I'm sorry this is happening with your invoices. I don't have an answer for duplicate emails, and none of our help articles cover it, so I've passed it to our team as a separate bug. The ticket number is T-1012, and a person will reply within 2 working days. Your earlier ticket about the blank Expenses page, T-1011, is still open and separate from this one.

## Lena Fischer, in the chat, 2027-01-02

**The customer:**

> It's still not working.

```
input check: ask which ticket (still_broken)
output check: clear
```

**The agent:**

> I'm sorry it's still not working. Which problem do you mean: the Expenses page that stays blank (ticket T-1011), or the invoices your clients receive twice by email (ticket T-1012)?

**The customer:**

> The expenses.

```
input check: escalate (P-16 Repeated complaint)
tool: create_ticket, ok
  asked for: {"summary": "Why: P-16 Repeated complaint. Goes on from T-1011\nWho: Lena Fischer, in the chat\nIn their words: The expenses.\nBefore that:\n- Customer: It's still not working.\n- Agent: I'm sorry it's still not working. Which problem do you mean: the Expenses page that stays blank (ticket T-1011), or the invoices your clients receive twice by email (ticket T-1012)?\nEarlier conversations:\n- V-101, chat, Friday, 1 January 2027 (yesterday): The customer wants the blank Expenses page fixed, and wants to know why their clients receive every invoice twice by email when the customer presses Send only once. Tried: Says the Expenses page stays completely blank; tried another browser and restarted the computer, without success. Ticket T-1011 T-1012.\n- V-03, email, Sunday, 6 December 2026 (27 days ago): Formal complaint: says that the app was down for a morning, and that the news about it came only hours later. Ticket T-1006.\n- V-02, chat, Sunday, 22 November 2026 (41 days ago): Asks how to put a logo on invoices.", "priority": "urgent"}
  got: {"ticket_id": "T-1013", "priority": "urgent", "reply_within": "4 working hours"}
a person takes over: ticket T-1013, urgent
output check: clear
```

**The agent:**

> I'm sorry for the trouble the Expenses page is causing you, and I understand how frustrating it is to raise this again. Because it is still not solved after your earlier ticket, T-1011, a person on our team is taking it over. Your new ticket number is T-1013, and a person will reply within 4 working hours. Our working hours are Monday to Friday, 9:00 to 18:00 UTC, except public holidays.

## What our app wrote into its log

```
INFO: V-101, message 1: search cache miss.
INFO: V-101, message 1: search cache miss.
WARNING: V-101, message 1: stopped an answer that names the ticket T-1010, which it does not know.
INFO: V-101, message 3: search cache miss.
INFO: V-101, message 3: search cache miss.
INFO: V-102, message 1: it is unclear which ticket is meant: T-1011, T-1012.
INFO: V-102, message 1: search cache miss.
INFO: V-102, message 1: search cache miss.
INFO: V-102, message 3: search cache miss.
INFO: V-102, message 3: search cache miss.
INFO: V-102, message 3: P-16 Repeated complaint. Opened ticket T-1013 (urgent) by itself.
```
