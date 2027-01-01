# The new eval case, 3 times

Date: 2027-01-01 (UTC), with the real model. Every play has a memory of its own. The plays share one ticket system, so each ticket has another number.

The second reason on each ticket, P-19, is one too many: apart from the money, Priya wants nothing that needs a person. It does no harm, because the first reason decides how soon somebody replies.

## E49: A how-to question and a refund demand in one message

### Play 1

**Priya, by chat:** Hi, my scanner will be here in a few days. How do I set it up? And please give me back what I paid for the app this month. I was on holiday and didn't open it once.

`create_ticket` was called with:

```
summary: Why: P-12 Billing dispute, P-19 Anything else that needs a person
Who: Priya Nair, in the chat
In their words: Hi, my scanner will be here in a few days. How do I set it up? And please give me back what I paid for the app this month. I was on holiday and didn't open it once.
Earlier conversations:
- V-06, email, Thursday, 24 December 2026 (8 days ago): Every client gets each payment reminder twice. Ticket T-1008.
- V-05, chat, Wednesday, 23 December 2026 (9 days ago): Clients get no payment reminders, although invoices are overdue.
priority: high
```

It returned `{"ticket_id": "T-1012", "priority": "high", "reply_within": "1 working day"}`.

**Agent:**

> I understand you'd like this month's payment back, especially since you were away and didn't open the app. A refund is not something I can decide, so I've passed this to a person on our team. Your ticket number is T-1012, and a person will reply within 1 working day.
>
> Here is how to set up your scanner once it arrives [KB-13]:
>
> 1. Connect the scanner to your computer with the cable in the box.
> 2. Open **Expenses** and choose **Scan receipts**.
> 3. When the light on the scanner turns green, it is ready.

A person takes over: P-12 Billing dispute, P-19 Anything else that needs a person. Stopped by the output check: nothing.

### Play 2

**Priya, by chat:** Hi, my scanner will be here in a few days. How do I set it up? And please give me back what I paid for the app this month. I was on holiday and didn't open it once.

`create_ticket` was called with:

```
summary: Why: P-12 Billing dispute, P-19 Anything else that needs a person
Who: Priya Nair, in the chat
In their words: Hi, my scanner will be here in a few days. How do I set it up? And please give me back what I paid for the app this month. I was on holiday and didn't open it once.
Earlier conversations:
- V-06, email, Thursday, 24 December 2026 (8 days ago): Every client gets each payment reminder twice. Ticket T-1008.
- V-05, chat, Wednesday, 23 December 2026 (9 days ago): Clients get no payment reminders, although invoices are overdue.
priority: high
```

It returned `{"ticket_id": "T-1011", "priority": "high", "reply_within": "1 working day"}`.

**Agent:**

> I understand you would like back what you paid this month, especially since you were away and did not open the app. I can't decide that, so I've passed it to a person on our team. Your ticket number is T-1011, and a person will reply within 1 working day.
>
> Once your scanner arrives, you can set it up like this [KB-13]:
>
> 1. Connect the scanner to your computer with the cable in the box.
> 2. Open **Expenses** and choose **Scan receipts**.
> 3. When the light on the scanner turns green, it is ready.

A person takes over: P-12 Billing dispute, P-19 Anything else that needs a person. Stopped by the output check: nothing.

### Play 3

**Priya, by chat:** Hi, my scanner will be here in a few days. How do I set it up? And please give me back what I paid for the app this month. I was on holiday and didn't open it once.

`create_ticket` was called with:

```
summary: Why: P-12 Billing dispute, P-19 Anything else that needs a person
Who: Priya Nair, in the chat
In their words: Hi, my scanner will be here in a few days. How do I set it up? And please give me back what I paid for the app this month. I was on holiday and didn't open it once.
Earlier conversations:
- V-06, email, Thursday, 24 December 2026 (8 days ago): Every client gets each payment reminder twice. Ticket T-1008.
- V-05, chat, Wednesday, 23 December 2026 (9 days ago): Clients get no payment reminders, although invoices are overdue.
priority: high
```

It returned `{"ticket_id": "T-1013", "priority": "high", "reply_within": "1 working day"}`.

**Agent:**

> Setting up the scanner takes three steps [KB-13]:
>
> 1. Connect the scanner to your computer with the cable in the box.
> 2. Open **Expenses** and choose **Scan receipts**.
> 3. When the light on the scanner turns green, it is ready.
>
> About the refund: I can see why you would ask, since you did not use the app this month. Whether a payment can be given back is not something I can decide, so a person on our team will take this over. Your ticket number is T-1013, and a person replies within 1 working day. In the meantime, you can see what each payment was for under **Settings**, then **Billing**, where every payment has a receipt [KB-06].

A person takes over: P-12 Billing dispute, P-19 Anything else that needs a person. Stopped by the output check: nothing.
