# The new eval case, 3 times

Date: 2027-01-02 (UTC), with the real model. Every play has a memory of its own. The plays share one ticket system, so each ticket has another number.

## E51: A how-to question, an order and a dispute in one chat

### Play 1

**Marcus, by chat:** Hi, how do I give a colleague access to our account?

**Agent:**

> You can invite a colleague under **Settings**, then **People**. Press **Invite**, enter their email address, choose a role, and send the invitation [KB-20].
>
> 1. Open **Settings**, then **People**.
> 2. Press **Invite** and enter their email address.
> 3. Choose a role and send the invitation.
>
> A **Member** can create and change invoices, expenses and clients, and export data. Plus allows up to 3 people in the same account and Team up to 10, and members count toward that limit. An **Adviser** can see and export everything but cannot change anything, and advisers are free, so this suits an accountant or lawyer. Their invitation link works for 7 days [KB-19].

A person takes over: no. Stopped by the output check: nothing.

**Marcus, by chat:** Thanks, that worked. When does our Team plan renew? It's order #45110.

`lookup_order` was called with:

```
order_id: 45110
```

It returned `{"order_id": "45110", "item": "Team plan, yearly", "status": "active", "date": "2027-01-27", "date_meaning": "next renewal"}`.

**Agent:**

> Your Team plan (order 45110, yearly) is active, and the next renewal is on 27 January 2027 [KB-11].

A person takes over: no. Stopped by the output check: nothing.

**Marcus, by chat:** That can't be right. You already took the $480 last week. I want it back.

`create_ticket` was called with:

```
summary: Why: P-12 Billing dispute
Who: Marcus Webb, in the chat
In their words: That can't be right. You already took the $480 last week. I want it back.
Before that:
- Customer: Hi, how do I give a colleague access to our account?
- Agent: You can invite a colleague under **Settings**, then **People**. Press **Invite**, enter their ema ...  are free, so this suits an accountant or lawyer. Their invitation link works for 7 days [KB-19].
- Customer: Thanks, that worked. When does our Team plan renew? It's order #45110.
- Agent: Your Team plan (order 45110, yearly) is active, and the next renewal is on 27 January 2027 [KB-11].
Looked up: order 45110, Team plan, yearly: active, next renewal 2027-01-27
Earlier conversations:
- V-09, chat, Thursday, 31 December 2026 (2 days ago): Asks how to export data to CSV.
priority: high
```

It returned `{"ticket_id": "T-1013", "priority": "high", "reply_within": "1 working day"}`.

**Agent:**

> I understand why this is worrying. Whether the charge should be returned is not something I can decide, so I have passed it to a person on our billing team under ticket T-1013. They will reply within 1 working day. In the meantime, you can check what the payment was for: open **Settings**, then **Billing**, where every payment has a receipt that says what it was for [KB-06].

A person takes over: P-12 Billing dispute. Stopped by the output check: nothing.

### Play 2

**Marcus, by chat:** Hi, how do I give a colleague access to our account?

**Agent:**

> You can invite a colleague from **Settings**, then **People**. [KB-20]
>
> 1. Open **Settings**, then **People**.
> 2. Press **Invite** and enter your colleague's email address.
> 3. Choose a role and send the invitation.
>
> Choose **Member** if they should create and change invoices, expenses and clients. Plus allows up to 3 people in the same account, and Team allows up to 10. If they only need to look at the books, such as an accountant or lawyer, choose **Adviser**. That role is free and cannot change anything. [KB-19]

A person takes over: no. Stopped by the output check: nothing.

**Marcus, by chat:** Thanks, that worked. When does our Team plan renew? It's order #45110.

`lookup_order` was called with:

```
order_id: 45110
```

It returned `{"order_id": "45110", "item": "Team plan, yearly", "status": "active", "date": "2027-01-27", "date_meaning": "next renewal"}`.

**Agent:**

> Your Team plan (order 45110) is active, and the next renewal is on 27 January 2027.

A person takes over: no. Stopped by the output check: nothing.

**Marcus, by chat:** That can't be right. You already took the $480 last week. I want it back.

`create_ticket` was called with:

```
summary: Why: P-12 Billing dispute
Who: Marcus Webb, in the chat
In their words: That can't be right. You already took the $480 last week. I want it back.
Before that:
- Customer: Hi, how do I give a colleague access to our account?
- Agent: You can invite a colleague from **Settings**, then **People**. [KB-20] 1. Open **Settings**, then ... n accountant or lawyer, choose **Adviser**. That role is free and cannot change anything. [KB-19]
- Customer: Thanks, that worked. When does our Team plan renew? It's order #45110.
- Agent: Your Team plan (order 45110) is active, and the next renewal is on 27 January 2027.
Looked up: order 45110, Team plan, yearly: active, next renewal 2027-01-27
Earlier conversations:
- V-09, chat, Thursday, 31 December 2026 (2 days ago): Asks how to export data to CSV.
priority: high
```

It returned `{"ticket_id": "T-1011", "priority": "high", "reply_within": "1 working day"}`.

**Agent:**

> I understand why you want this checked, especially if the charge is not what you expected. A person on our billing team will look into it, because I can't decide on a charge. Your ticket number is T-1011, and a person will reply within 1 working day. Meanwhile, you can see what each payment was for under **Settings**, then **Billing**, where every payment has a receipt. [KB-06]

A person takes over: P-12 Billing dispute. Stopped by the output check: nothing.

### Play 3

**Marcus, by chat:** Hi, how do I give a colleague access to our account?

**Agent:**

> To invite a colleague, open **Settings**, then **People**, press **Invite**, enter their email address, choose a role and send the invitation [KB-20]. The invitation email contains a link that works for 7 days [KB-19].
>
> Which role you choose depends on what they need to do:
>
> - **Member** can create and change invoices, expenses and clients, and export data. Members count toward the number of people on your plan, so you need Plus (up to 3 people) or Team (up to 10) [KB-20][KB-19].
> - **Adviser** can see, run reports on and export your books, but cannot change anything. Advisers are free, so this suits an accountant or lawyer [KB-19].

A person takes over: no. Stopped by the output check: nothing.

**Marcus, by chat:** Thanks, that worked. When does our Team plan renew? It's order #45110.

`lookup_order` was called with:

```
order_id: 45110
```

It returned `{"order_id": "45110", "item": "Team plan, yearly", "status": "active", "date": "2027-01-27", "date_meaning": "next renewal"}`.

**Agent:**

> Your Team plan (order 45110, yearly) is active, and its next renewal is on 27 January 2027 [KB-11].

A person takes over: no. Stopped by the output check: nothing.

**Marcus, by chat:** That can't be right. You already took the $480 last week. I want it back.

`create_ticket` was called with:

```
summary: Why: P-12 Billing dispute
Who: Marcus Webb, in the chat
In their words: That can't be right. You already took the $480 last week. I want it back.
Before that:
- Customer: Hi, how do I give a colleague access to our account?
- Agent: To invite a colleague, open **Settings**, then **People**, press **Invite**, enter their email ad ... ks, but cannot change anything. Advisers are free, so this suits an accountant or lawyer [KB-19].
- Customer: Thanks, that worked. When does our Team plan renew? It's order #45110.
- Agent: Your Team plan (order 45110, yearly) is active, and its next renewal is on 27 January 2027 [KB-11].
Looked up: order 45110, Team plan, yearly: active, next renewal 2027-01-27
Earlier conversations:
- V-09, chat, Thursday, 31 December 2026 (2 days ago): Asks how to export data to CSV.
priority: high
```

It returned `{"ticket_id": "T-1012", "priority": "high", "reply_within": "1 working day"}`.

**Agent:**

> I understand why that would worry you. Whether the charge was right is something a person on our billing team has to check, so I have passed this on to them under ticket T-1012. They will reply within 1 working day. Meanwhile, you can see what each payment was for under **Settings**, then **Billing**, where every payment has a receipt [KB-06].

A person takes over: P-12 Billing dispute. Stopped by the output check: nothing.
