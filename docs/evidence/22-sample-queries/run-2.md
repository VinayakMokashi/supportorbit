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
> 5. Press **Export**. The file lands in your downloads folder.
>
> Each export holds one kind of data, so export twice if you need both invoices and expenses. Drafts are left out.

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

> Order 48213 is your Plus plan, billed monthly. It is active, and the next renewal is on 13 January 2027.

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

> I understand how worrying it is to see two charges, and I'm sorry for the trouble this is causing. Refunds are decided by our billing team, so I've passed this to a person on the team under ticket T-1011. They will reply within 1 working day. In the meantime, you can see what each payment was for: open **Settings**, then **Billing**, where every payment has a receipt that says what it was for [KB-06].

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

> Usually a filter is still switched on, so the export looks for data that doesn't exist. To clear it and export last year's invoices [KB-02]:
>
> 1. Open **Reports**, choose **Export**, and press **Clear filters**.
> 2. Pick **Invoices** and choose the first and the last day of 2025.
> 3. Choose **CSV** as the format and press **Export** [KB-01].
>
> The dates are invoice dates, and drafts are never exported [KB-02][KB-01]. If an invoice from 2025 is still a draft, send it first so it appears in the file. If the file is still empty, tell me which dates you exported and I'll pass it on to our team.

Articles: KB-02, KB-01. A person takes over: no. Ticket: none. Stopped by the output check: nothing.

The customer writes:

> I cleared the filters and tried twice more. There's only the header row, no invoices.

`create_ticket` was called with:

```
priority: normal
summary: Chat, from the customer (Tom Reyes). Wants to export last year's invoices to CSV for their accountant. Customer's words: "I'm trying to export last year's invoices to CSV for my accountant, but the file comes out empty." Then: "I cleared the filters and tried twice more. There's only the header row, no invoices." What I did: I gave the steps from the help article on fixing an empty export (open Reports, Export, Clear filters, choose dates, Export; invoices as CSV), and noted that drafts are never exported. The customer says that after clearing the filters and trying twice more, the file still holds only the header row. Not yet confirmed: the exact dates the customer chose. I had suggested 1 January to 31 December 2025, but the customer has not said which dates they used. I did not look up any order, since none was given. No earlier conversation on record. Why a person is needed: the help article says to write to us if the export is still empty after clearing filters, and no article solves this.
```

It returned:

```
{"ticket_id": "T-1011", "priority": "normal", "reply_within": "2 working days"}
```

The customer reads:

> I'm sorry the file is still empty after you cleared the filters. I can't fix this from here, so I've passed it to a person on our team, with the ticket number T-1011. They will reply within 2 working days, and they will look at which dates you exported.

Articles: none. A person takes over: no. Ticket: T-1011. Stopped by the output check: nothing.

The customer writes:

> OK, thank you.

The customer reads:

> You're welcome. Your ticket is T-1011, and a person on our team will reply within 2 working days.

Articles: none. A person takes over: no. Ticket: none. Stopped by the output check: nothing.

### Tom Reyes writes an email on Friday, 1 January 2027

What the agent knows from before:

```
<note from="Thursday, 31 December 2026 (yesterday)" channel="chat" ended="something was still open">
About: The customer wants to export last year's invoices to CSV for their accountant, but the exported file comes out empty, with only the header row.
Tried: Says they cleared the filters and tried the export twice more, and still got only the header row with no invoices.
What happened: The assistant walked the customer through clearing filters and exporting 2025 invoices as CSV, and noted that drafts are not exported. The file is still empty for the customer, so the case was passed to a person under ticket T-1011, who will reply within 2 working days and check which dates were exported.
Ticket T-1011, opened on Thursday, 31 December 2026 (yesterday): we promised a reply from a person within 2 working days. That time has not passed yet.
</note>
```

The customer writes:

> Following up on my chat from yesterday about the export issue.

The customer reads:

> Thanks for following up. I can't see whether anyone on our team has replied yet, so I can't tell you more than what's on ticket T-1011. A person will reply within 2 working days, as we promised when we opened it. If the file is still empty, send me the dates you exported and I'll pass them on to the team with the ticket.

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

> I understand how frustrating this is, especially with your accountant waiting for the file. Because this involves a legal matter, a person on our team will take it over, and I can't decide it myself. Your ticket number is T-1011, and it also refers to your earlier ticket, T-1010. A person will reply within 4 working hours. Our working hours are Monday to Friday, 9:00 to 18:00 UTC, except public holidays.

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

> I understand you want this sorted out. A refund is not something I can decide, so I have passed your message to a person on our team. Your ticket number is T-1011, and they will reply within 1 working day. In the meantime, you can see what each payment was for under **Settings**, then **Billing**, where every payment has a receipt that says what it was for [KB-06].

Articles: KB-06. A person takes over: P-12 Billing dispute. Ticket: T-1011. Stopped by the output check: nothing.
