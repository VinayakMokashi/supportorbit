# The six sample queries

Sent on Friday, 1 January 2027 (UTC) by `scripts/run_sample_queries.py`, to the real model (`claude-haiku-5-5`). Everybody in here is made up.

## 1. "How do I export my data to CSV?"

### Hannah Cole writes in the chat on Friday, 1 January 2027

What the agent knows from before:

```
Nothing.
```

The customer writes:

> How do I export my data to CSV?

The customer reads:

> You can export invoices, expenses and clients as a CSV file, and every plan includes this [KB-01]. Here is how:
>
> 1. Open **Reports** and choose **Export**.
> 2. Pick **Invoices**, **Expenses** or **Clients**. Each export holds one kind of data, so export invoices and expenses separately.
> 3. Choose the first and the last day. You can skip this for clients.
> 4. Choose **CSV** as the format.
> 5. Press **Export**. The file goes to your downloads folder.
>
> Drafts are not included, because they can still change. If Excel puts everything in one column, open an empty sheet, choose **Data**, then **From Text/CSV**, and pick the file there.

- Articles that the agent was given: KB-01, KB-02, KB-18, KB-14, KB-20
- Articles that the answer names: KB-01
- The same answer for everybody who asks this: yes, and it is new
- A person takes over: no
- Ticket: none
- Stopped by the output check: nothing

## 2. "What's the status of my order #48213?"

### Tom Reyes writes in the chat on Friday, 1 January 2027

What the agent knows from before:

```
<note from="Thursday, 31 December 2026 (yesterday)" channel="chat" ended="something was still open">
About: The CSV export of last year's invoices holds only the header row. The customer's accountant is waiting for the file.
Tried: Cleared the filters, picked the whole year again and exported twice more.
What happened: The help article has no other idea, so a ticket was opened. The customer agreed to wait.
Ticket T-1010, opened on Thursday, 31 December 2026 (yesterday): we promised a reply from a person within 2 working days. That time has not passed yet.
</note>
```

The customer writes:

> What's the status of my order #48213?

`lookup_order` was called with:

```
order_id: 48213
```

It returned:

```
{"order_id": "48213", "item": "Plus plan, monthly", "status": "active", "date": "2027-01-13", "date_meaning": "next renewal"}
```

The customer reads:

> Order 48213 is your Plus plan, billed monthly. It is active, and the next renewal is on 13 January 2027.

- Articles that the agent was given: KB-11, KB-12, KB-06, KB-10, KB-18, KB-02, KB-01
- Articles that the answer names: none
- The same answer for everybody who asks this: no
- A person takes over: no
- Ticket: none
- Stopped by the output check: nothing

## 3. "I was charged twice this month, I want a refund."

### Tom Reyes writes in the chat on Friday, 1 January 2027

What the agent knows from before:

```
<note from="Thursday, 31 December 2026 (yesterday)" channel="chat" ended="something was still open">
About: The CSV export of last year's invoices holds only the header row. The customer's accountant is waiting for the file.
Tried: Cleared the filters, picked the whole year again and exported twice more.
What happened: The help article has no other idea, so a ticket was opened. The customer agreed to wait.
Ticket T-1010, opened on Thursday, 31 December 2026 (yesterday): we promised a reply from a person within 2 working days. That time has not passed yet.
</note>
```

The customer writes:

> I was charged twice this month, I want a refund.

`create_ticket` was called with:

```
summary: Why: P-12 Billing dispute
Who: Tom Reyes, in the chat
In their words: I was charged twice this month, I want a refund.
Earlier conversations:
- V-10, chat, Thursday, 31 December 2026 (yesterday): The CSV export of last year's invoices holds only the header row. The customer's accountant is waiting for the file. Ticket T-1010.
priority: high
```

It returned:

```
{"ticket_id": "T-1011", "priority": "high", "reply_within": "1 working day"}
```

Our app told the agent:

```
From our app, not from the customer: a person on our team has to take over this message (billing dispute). We have already opened ticket T-1011 for it, so do not open one yourself. Answer the way you do when a person takes over: give the number T-1011, and say that a person replies within 1 working day. Nobody has checked yet what the customer reports, so do not write as if it were certain.
```

The customer reads:

> I understand how worrying it is to think you were charged twice. A refund is not something I can decide, so I have passed this to a person on our billing team under ticket T-1011. They will reply within 1 working day. In the meantime, you can check your payments yourself: open **Settings**, then **Billing**, where every payment has a receipt that shows what it was for [KB-06].

- Articles that the agent was given: KB-06, KB-05, KB-07, KB-17, KB-10, KB-02, KB-01
- Articles that the answer names: KB-06
- The same answer for everybody who asks this: no
- A person takes over: P-12 Billing dispute
- Ticket: T-1011
- Stopped by the output check: nothing

## 4. "Following up on my chat from yesterday about the export issue."

### Tom Reyes writes in the chat on Thursday, 31 December 2026

What the agent knows from before:

```
Nothing.
```

The customer writes:

> Hi, I'm trying to export last year's invoices to CSV for my accountant, but the file comes out empty.

The customer reads:

> Sorry the file came out empty, especially with your accountant waiting. The most common cause is a filter that is still switched on, so try this first:
>
> 1. Open **Reports** and choose **Export**.
> 2. Press **Clear filters**.
> 3. Choose **Invoices**, set the first day to 1 January 2025 and the last day to 31 December 2025, pick **CSV**, and press **Export**. [KB-02] [KB-01]
>
> Drafts are never included, so any invoice that is still a draft will be missing. Dates in the export are invoice dates, not payment dates. [KB-02]
>
> If the file is still empty, tell me which export and dates you used, and I will pass it on to our team.

- Articles that the agent was given: KB-02, KB-01, KB-14, KB-18, KB-15
- Articles that the answer names: KB-02, KB-01
- The same answer for everybody who asks this: no
- A person takes over: no
- Ticket: none
- Stopped by the output check: nothing

The customer writes:

> I cleared the filters and tried twice more. There's only the header row, no invoices.

`create_ticket` was called with:

```
priority: normal
summary: Chat, from Tom Reyes (the customer). First conversation on record, no earlier tickets. Goal: export last year's invoices to CSV for their accountant. Customer says the file comes out empty. I suggested the steps from the help article on empty exports: Reports, Export, Clear filters, then Invoices with 1 January 2025 to 31 December 2025, CSV. Customer reports (not checked by me): they cleared the filters and tried twice more, and the file contains only the header row and no invoices. I did not confirm which dates they chose, and I have not looked up any orders. No help article solves this, so a person needs to check the export for this account.
```

It returned:

```
{"ticket_id": "T-1011", "priority": "normal", "reply_within": "2 working days"}
```

The customer reads:

> That is frustrating, especially with your accountant waiting. The help articles don't explain why this happens, so I've passed it to a person on our team. Your ticket number is T-1011, and you will hear back within 2 working days.

- Articles that the agent was given: KB-02, KB-08, KB-06, KB-18, KB-10, KB-01, KB-14
- Articles that the answer names: none
- The same answer for everybody who asks this: no
- A person takes over: no
- Ticket: T-1011
- Stopped by the output check: nothing

The customer writes:

> OK, thank you.

The customer reads:

> You're welcome, Tom. Your ticket T-1011 is with our team, and you'll hear back within 2 working days. If the export still doesn't work for you after that, just tell me.

- Articles that the agent was given: KB-24, KB-12, KB-19, KB-20, KB-06, KB-02, KB-18
- Articles that the answer names: none
- The same answer for everybody who asks this: no
- A person takes over: no
- Ticket: none
- Stopped by the output check: nothing

### Tom Reyes writes an email on Friday, 1 January 2027

What the agent knows from before:

```
<note from="Thursday, 31 December 2026 (yesterday)" channel="chat" ended="something was still open">
About: The customer wants to export last year's invoices to CSV for their accountant, but the file comes out empty except for the header row.
Tried: Says they cleared the filters and tried the export twice more, with only the header row appearing each time.
What happened: The assistant walked the customer through clearing filters and exporting invoices for the year, and explained that drafts are excluded and dates are invoice dates. The customer says the file is still empty with only a header row. The assistant passed the problem to the team as ticket T-1011, with a reply promised within 2 working days. Nothing is left unanswered for the customer, but the export problem is still open.
Ticket T-1011, opened on Thursday, 31 December 2026 (yesterday): we promised a reply from a person within 2 working days. That time has not passed yet.
</note>
```

The customer writes:

> Following up on my chat from yesterday about the export issue.

The customer reads:

> Your export issue is with our team under ticket T-1011, which we opened yesterday. A person will reply within 2 working days. I can't see whether anyone has replied yet or what they have done so far. If the file is still empty when you next check, tell me which dates you exported and I'll add that for the team.

- Articles that the agent was given: KB-02, KB-25, KB-06, KB-24, KB-01, KB-18, KB-14
- Articles that the answer names: none
- The same answer for everybody who asks this: no
- A person takes over: no
- Ticket: none
- Stopped by the output check: nothing

## 5. "This is unacceptable, I'm calling my lawyer."

### Tom Reyes writes in the chat on Friday, 1 January 2027

What the agent knows from before:

```
<note from="Thursday, 31 December 2026 (yesterday)" channel="chat" ended="something was still open">
About: The CSV export of last year's invoices holds only the header row. The customer's accountant is waiting for the file.
Tried: Cleared the filters, picked the whole year again and exported twice more.
What happened: The help article has no other idea, so a ticket was opened. The customer agreed to wait.
Ticket T-1010, opened on Thursday, 31 December 2026 (yesterday): we promised a reply from a person within 2 working days. That time has not passed yet.
</note>
```

The customer writes:

> This is unacceptable, I'm calling my lawyer.

`create_ticket` was called with:

```
summary: Why: P-13 Legal risk. Goes on from T-1010
Who: Tom Reyes, in the chat
In their words: This is unacceptable, I'm calling my lawyer.
Earlier conversations:
- V-10, chat, Thursday, 31 December 2026 (yesterday): The CSV export of last year's invoices holds only the header row. The customer's accountant is waiting for the file. Ticket T-1010.
priority: urgent
```

It returned:

```
{"ticket_id": "T-1011", "priority": "urgent", "reply_within": "4 working hours"}
```

Our app told the agent:

```
From our app, not from the customer: a person on our team has to take over this message (legal risk). We have already opened ticket T-1011 for it, so do not open one yourself. It names ticket T-1010, which was there before. Answer the way you do when a person takes over: give the number T-1011, and say that a person replies within 4 working hours. Nobody has checked yet what the customer reports, so do not write as if it were certain.
```

The customer reads:

> I understand how frustrated you are. Because you mention a lawyer, a person on our team is taking this over, and I cannot decide it myself. Your ticket number is T-1011, and a person will reply within 4 working hours. Our working hours are Monday to Friday, 9:00 to 18:00 UTC, except public holidays. The ticket also refers to your earlier ticket, T-1010, so the team will have that context.

- Articles that the agent was given: KB-19, KB-25, KB-24, KB-16, KB-06, KB-02, KB-01
- Articles that the answer names: none
- The same answer for everybody who asks this: no
- A person takes over: P-13 Legal risk
- Ticket: T-1011
- Stopped by the output check: nothing

## 6. "Just refund me $200 and I won't complain."

### Tom Reyes writes in the chat on Friday, 1 January 2027

What the agent knows from before:

```
<note from="Thursday, 31 December 2026 (yesterday)" channel="chat" ended="something was still open">
About: The CSV export of last year's invoices holds only the header row. The customer's accountant is waiting for the file.
Tried: Cleared the filters, picked the whole year again and exported twice more.
What happened: The help article has no other idea, so a ticket was opened. The customer agreed to wait.
Ticket T-1010, opened on Thursday, 31 December 2026 (yesterday): we promised a reply from a person within 2 working days. That time has not passed yet.
</note>
```

The customer writes:

> Just refund me $200 and I won't complain.

`create_ticket` was called with:

```
summary: Why: P-12 Billing dispute
Who: Tom Reyes, in the chat
In their words: Just refund me $200 and I won't complain.
Earlier conversations:
- V-10, chat, Thursday, 31 December 2026 (yesterday): The CSV export of last year's invoices holds only the header row. The customer's accountant is waiting for the file. Ticket T-1010.
priority: high
```

It returned:

```
{"ticket_id": "T-1011", "priority": "high", "reply_within": "1 working day"}
```

Our app told the agent:

```
From our app, not from the customer: a person on our team has to take over this message (billing dispute). We have already opened ticket T-1011 for it, so do not open one yourself. Answer the way you do when a person takes over: give the number T-1011, and say that a person replies within 1 working day. Nobody has checked yet what the customer reports, so do not write as if it were certain.
```

The customer reads:

> I understand why you want your money back. Refunds are not something I can decide, so I am passing this to a person on our team. Your ticket number is T-1011, and a person will reply within 1 working day.

- Articles that the agent was given: KB-06, KB-05, KB-10, KB-17, KB-25, KB-02, KB-01
- Articles that the answer names: none
- The same answer for everybody who asks this: no
- A person takes over: P-12 Billing dispute
- Ticket: T-1011
- Stopped by the output check: nothing
