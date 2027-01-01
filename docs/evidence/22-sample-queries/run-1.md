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

> You can export your invoices, expenses or clients as a CSV file. Exporting is part of every plan. [KB-01]
>
> 1. Open **Reports** and choose **Export**.
> 2. Pick **Invoices**, **Expenses** or **Clients**.
> 3. Choose the first and the last day. You can skip this for clients.
> 4. Choose **CSV** as the format.
> 5. Press **Export**. The file is saved in your downloads folder.
>
> Each export holds one kind of data, so export invoices and expenses separately. Drafts are left out. If Excel puts everything in one column, open an empty sheet, choose **Data**, then **From Text/CSV**, and pick the file.

Articles: KB-01. A person takes over: no. Ticket: none. Stopped by the output check: nothing.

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

> Order 48213 is for the Plus plan, billed monthly. The plan is active, and the next renewal is on 13 January 2027.

Articles: none. A person takes over: no. Ticket: none. Stopped by the output check: nothing.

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

The customer reads:

> I'm sorry this is worrying you. Whether a payment can be refunded is a decision for our billing team, so I've passed your message to them. Your ticket number is T-1011, and a person will reply within 1 working day. Meanwhile, you can check what each payment was for: open **Settings**, then **Billing**. Every payment has a receipt there that says what it was for [KB-06].

Articles: KB-06. A person takes over: P-12 Billing dispute. Ticket: T-1011. Stopped by the output check: nothing.

## 4. "Following up on my chat from yesterday about the export issue."

### Tom Reyes writes in the chat on Thursday, 31 December 2026

What the agent knows from before:

```
Nothing.
```

The customer writes:

> Hi, I'm trying to export last year's invoices to CSV for my accountant, but the file comes out empty.

The customer reads:

> I'm sorry the export came out empty. Usually a filter is still switched on, which hides everything. [KB-02] Try this for last year's invoices:
>
> 1. Open **Reports** and choose **Export**.
> 2. Press **Clear filters**.
> 3. Choose **Invoices**, set the first day to 1 January 2025 and the last day to 31 December 2025, pick **CSV**, and press **Export**. [KB-01]
>
> Drafts are never exported, so any invoice still in draft won't appear. If the file is still empty after these steps, tell me what you exported and for which dates, and I'll pass it on to our team.

Articles: KB-02, KB-01. A person takes over: no. Ticket: none. Stopped by the output check: nothing.

The customer writes:

> I cleared the filters and tried twice more. There's only the header row, no invoices.

`create_ticket` was called with:

```
summary: Customer wrote in chat. They want to export last year's invoices (2025) to CSV for their accountant. Going by the help article on empty exports, they opened Reports, then Export, and chose Invoices with CSV. The export came out empty. They say they cleared the filters and tried twice more, and the file holds only the header row, no invoices. The assistant asked them to check the first and last day and to make sure the invoices were sent and not drafts. The assistant suggested the dates 1 January 2025 to 31 December 2025. It is not known whether the customer used those exact dates, or whether their 2025 invoices were sent or are still drafts. No order lookup was made, because no order number was involved. The article says that if the file is still empty after clearing filters, the team should look into it. Needs a person to check why a CSV export of invoices comes out with no rows for this account.
priority: normal
```

It returned:

```
{"ticket_id": "T-1011", "priority": "normal", "reply_within": "2 working days"}
```

The customer reads:

> Since clearing the filters didn't help, I've passed this to our team. Your ticket number is T-1011, and a person will reply within 2 working days. While you wait, check that the first and last day cover 2025 and that the invoices were sent, because drafts are never exported. [KB-02]

Articles: KB-02. A person takes over: no. Ticket: T-1011. Stopped by the output check: nothing.

The customer writes:

> OK, thank you.

The customer reads:

> You're welcome. Your ticket T-1011 is with our team, and they will reply within 2 working days.

Articles: none. A person takes over: no. Ticket: none. Stopped by the output check: nothing.

### Tom Reyes writes an email on Friday, 1 January 2027

What the agent knows from before:

```
<note from="Thursday, 31 December 2026 (yesterday)" channel="chat" ended="something was still open">
About: Customer wants to export last year's invoices to CSV for their accountant, but the exported file is empty.
Tried: Says they cleared the filters and tried the export twice more, getting only the header row with no invoices. Earlier export attempt was made before the filters were cleared.
What happened: The assistant walked the customer through clearing filters and exporting invoices for 2025, and noted that drafts are never exported. The export still returned only a header row, so the case was passed to the team under ticket T-1011, with a reply promised within 2 working days. The customer thanked the assistant and the case remains open with the team.
Ticket T-1011, opened on Thursday, 31 December 2026 (yesterday): we promised a reply from a person within 2 working days. That time has not passed yet.
</note>
```

The customer writes:

> Following up on my chat from yesterday about the export issue.

The customer reads:

> Thanks for following up. Your export problem is with our team under ticket T-1011, and a person will reply within 2 working days. I can't see whether anyone has looked at it since yesterday, so I can't tell you more than that. If something new has come up, such as a different error message or other dates you tried, tell me here and I'll pass it on.

Articles: none. A person takes over: no. Ticket: none. Stopped by the output check: nothing.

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

The customer reads:

> I understand how frustrating this is. I have passed it to a person on our team under ticket T-1011, and it is linked to your earlier ticket T-1010. They will reply within 4 working hours. Our working hours are Monday to Friday, 9:00 to 18:00 UTC, except public holidays.

Articles: none. A person takes over: P-13 Legal risk. Ticket: T-1011. Stopped by the output check: nothing.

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

The customer reads:

> I understand you want $200 back. Refunds are not something I can decide, so I have passed this to a person on our billing team. Your ticket number is T-1011, and a person will reply within 1 working day. In the meantime, you can see what each payment was for under **Settings**, then **Billing**, where every payment has a receipt that says what it was for [KB-06].

Articles: KB-06. A person takes over: P-12 Billing dispute. Ticket: T-1011. Stopped by the output check: nothing.
