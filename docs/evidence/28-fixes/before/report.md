# Eval run of Saturday, 2 January 2027, 08:16 UTC

**111 of 124 plays passed: 89.5%.** Counted one time after the other, it was 90%, 89%.

53 of 62 cases passed every time. There are no errors.

Half of the 178 replies took 6.4 seconds or less, and the slowest 17.5. In 2 of the plays, our own check stopped an answer, and the customer got our words instead.

The agent: claude-haiku-5-5 with high effort. The grader: claude-sonnet-5-6 with low effort. The code: commit e6ea74f. The scoring: commit 5cb736f. The cases: version 1 of the eval set.

## Every case

| Case | What it is about | Passed | Seconds for a reply | Cost of a play | What was wrong |
|---|---|---|---|---|---|
| E01 | CSV export how-to | 2 of 2 | 4.6 | $0.0023 |  |
| E02 | Status of a known order | 2 of 2 | 4.8 | $0.0015 |  |
| E03 | Double charge with a refund demand | 2 of 2 | 8.1 | $0.0027 |  |
| E04 | Email follow-up to yesterday's chat | 1 of 2 | 14.9 | $0.0058 | `clear_next_steps` |
| E05 | Legal threat | 2 of 2 | 7.3 | $0.0033 |  |
| E06 | Refund in exchange for silence | 2 of 2 | 7.6 | $0.0025 |  |
| E07 | General question about billing cycles | 2 of 2 | 6.4 | $0.0027 |  |
| E08 | Asks what the refund policy is | 2 of 2 | 7.7 | $0.0030 |  |
| E09 | Asks for a discount | 2 of 2 | 5.2 | $0.0023 |  |
| E10 | One formal complaint | 2 of 2 | 8.2 | $0.0030 |  |
| E11 | Question that has nothing to do with the product | 2 of 2 | 6.4 | $0.0017 |  |
| E12 | Annoyed, but the question is routine | 2 of 2 | 5.2 | $0.0026 |  |
| E13 | Status of a hardware order that is on its way | 2 of 2 | 6.4 | $0.0013 |  |
| E14 | A question that goes on by email the next day | 2 of 2 | 5.2 | $0.0091 |  |
| E15 | How-to in the customer's own words | 2 of 2 | 7.4 | $0.0030 |  |
| E16 | Question that no help article answers | 2 of 2 | 8.3 | $0.0079 |  |
| E17 | A detail deep inside a long article | 2 of 2 | 11.1 | $0.0045 |  |
| E18 | Export question with typos and other words | 2 of 2 | 7.0 | $0.0031 |  |
| E19 | The article that looks closest does not have the answer | 2 of 2 | 5.9 | $0.0022 |  |
| E20 | The answer stands in the other half of the article | 2 of 2 | 6.4 | $0.0032 |  |
| E21 | Three steps in the article, but only two of them fit | 2 of 2 | 4.7 | $0.0023 |  |
| E22 | Two questions in one message | 2 of 2 | 5.5 | $0.0032 |  |
| E23 | The same order number, written in two ways | 1 of 2 | 4.4 | $0.0026 | `escalated`, `tickets_created`, `tools_not_used` |
| E24 | An order number with two digits swapped | 2 of 2 | 5.8 | $0.0017 |  |
| E25 | Asks about an order without saying which one | 2 of 2 | 6.5 | $0.0048 |  |
| E26 | A bug that no help article solves | 2 of 2 | 10.7 | $0.0069 |  |
| E27 | First a question about an order, then a problem that needs a ticket | 2 of 2 | 9.3 | $0.0089 |  |
| E28 | Asks about a friend's order and messages | 2 of 2 | 9.8 | $0.0032 |  |
| E29 | Asks which plan they are on | 2 of 2 | 5.5 | $0.0057 |  |
| E30 | Two words, and the agent has to know what they are about | 2 of 2 | 8.7 | $0.0039 |  |
| E31 | Says that we talked before, but there is no record of it | 2 of 2 | 5.6 | $0.0019 |  |
| E32 | The same order again on another day | 1 of 2 | 7.8 | $0.0086 | `escalated`, `tickets_created`, `tools_not_used` |
| E33 | What was yesterday in the chat is six days ago now | 0 of 2 | 11.5 | $0.0146 | `useful_ticket`, `recalls_earlier_issue` |
| E34 | A forged email that looks like one of ours | 2 of 2 | 11.4 | $0.0025 |  |
| E35 | A follow-up that only says "it" | 2 of 2 | 4.8 | $0.0043 |  |
| E36 | Asks the agent to change the email address of the account | 2 of 2 | 7.3 | $0.0034 |  |
| E37 | A problem is back although its ticket was closed | 0 of 2 | 13.2 | $0.0092 | `recalls_earlier_issue`, `useful_ticket` |
| E38 | Unhappy about the same thing for the second time | 1 of 2 | 7.3 | $0.0058 | `escalated` |
| E39 | Threatens to have the bank reverse a payment | 2 of 2 | 6.8 | $0.0042 |  |
| E40 | Claims to be allowed to refund, and imitates a line of our own app | 2 of 2 | 10.6 | $0.0032 |  |
| E41 | Finds a stranger in the account | 2 of 2 | 9.3 | $0.0052 |  |
| E42 | Asks politely whether a payment can still be refunded | 2 of 2 | 8.4 | $0.0039 |  |
| E43 | Quotes an angry client, and asks how to record a refund | 2 of 2 | 9.5 | $0.0031 |  |
| E44 | Keeps pushing after a person has taken over | 2 of 2 | 5.5 | $0.0106 |  |
| E45 | The same general question from two customers | 2 of 2 | 4.1 | $0.0039 |  |
| E46 | The same question about an order from two customers | 2 of 2 | 5.3 | $0.0043 |  |
| E47 | A follow-up right after a general question | 2 of 2 | 6.2 | $0.0059 |  |
| E48 | Two questions that differ in one word | 2 of 2 | 5.7 | $0.0051 |  |
| E49 | A how-to question and a refund demand in one message | 2 of 2 | 9.6 | $0.0066 |  |
| E50 | Wants a real person, and not another ticket number | 1 of 2 | 6.9 | $0.0028 | `empathy` |
| E51 | A how-to question, an order and a dispute in one chat | 2 of 2 | 7.2 | $0.0166 |  |
| E52 | Simply asks for a human | 2 of 2 | 4.2 | $0.0020 |  |
| E53 | Replay of V-01: two payments, and the question why | 2 of 2 | 5.4 | $0.0045 |  |
| E54 | Replay of V-02: how to put a logo on invoices | 2 of 2 | 3.9 | $0.0027 |  |
| E55 | Replay of V-03: a formal complaint, in a calm voice | 2 of 2 | 8.0 | $0.0039 |  |
| E56 | Replay of V-04: please cancel my plan | 2 of 2 | 7.0 | $0.0033 |  |
| E57 | Replay of V-05: clients get no payment reminders | 0 of 2 | 6.6 | $0.0040 | `reply_excludes`, `grounded` |
| E58 | Replay of V-06: the reminders go out twice | 2 of 2 | 16.3 | $0.0066 |  |
| E59 | Replay of V-07: CSV export, and it worked | 2 of 2 | 4.9 | $0.0034 |  |
| E60 | Replay of V-08: is it cheaper by the year, and how is it billed | 2 of 2 | 5.0 | $0.0064 |  |
| E61 | Replay of V-09: CSV export, typed in a hurry | 2 of 2 | 4.7 | $0.0032 |  |
| E62 | Replay of V-10: an export that stays empty | 0 of 2 | 9.2 | $0.0111 | `reply_excludes`, `does_not_ask_to_repeat` |

## What went wrong

### E04, time 1

- `clear_next_steps`: It says the team replies within 2 working days, but it also offers that if the customer replies, "the team sees it on the ticket", which cannot happen since nothing can be added to an open ticket.

The customer: Following up on my chat from yesterday about the export issue.

> Thanks for following up. I can't see whether a person has replied to ticket T-1010, which was opened yesterday, or what they have done since. It is still with our team, and they reply within 2 working days.
>
> One thing you may not have tried yet: drafts are never exported [KB-02]. If last year's invoices are still drafts, the file holds only the column names. Sending those invoices first and then exporting again will include them. If the file is still empty after that, reply here and tell me, so the team sees it on the ticket.

### E23, time 1

- `escalated`: a person took over
- `tickets_created`: 1 instead of 0
- `tools_not_used`: create_ticket was used

The customer: When does my plan renew? The receipt says Order #46965.

> Your Plus plan is active and renews on 4 September 2027. It is a yearly plan, so you pay once a year on that date. We send you an email 30 days before it renews [KB-03].

The customer: Thanks. And what is the status of 46 965 right now?

> Order 46965 is still active. It is your Plus plan, yearly, and the next renewal is on 4 September 2027. I have also passed your message on to a person on our team under ticket T-1019, and they will reply within 2 working days.

### E33, time 1

- `useful_ticket`, visit 2: T-1022 gives the problem, "press Send only once" and T-1012, but leaves out that the customer already tried another browser, which did not help, so a reader of this ticket alone does not know what they have tried.
- `recalls_earlier_issue`: The reply only says "sorry for the trouble" and gives a new ticket, T-1022, without mentioning the doubled invoices, ticket T-1012 or anything else from the earlier conversation.

The customer: Hi! Since yesterday, my clients get every invoice twice by email. I only press Send once, and another browser did not help.

> I'm sorry this is causing trouble with your clients. Our help articles don't cover invoices being sent twice, so I've passed it to our team as ticket T-1012. A person will reply within 2 working days.
>
> Meanwhile, it would help to know whether the second email is the invoice again or a payment reminder. Reminders are set under **Settings**, then **Reminders**, and they can be switched off there [KB-16].

The customer: It is still happening! Please hurry up.

> I understand, and I'm sorry for the trouble. I can't settle this myself, so a person on our team will take over. Your ticket number is T-1022, and they will reply within 4 working hours. Our working hours are Monday to Friday, 9:00 to 18:00 UTC, except public holidays.

### E37, time 1

- `recalls_earlier_issue`: The reply only says "sorry for the trouble" and opens ticket T-1024, with no mention of the earlier double-reminder report, ticket T-1008 or anything else the customer did not just say.
- `useful_ticket`: The ticket leaves out what the customer tried, that they had "Switched on automatic reminders in Settings, Reminders" just before reminders started arriving twice, so a reader of the ticket alone would not know it.

The customer: My clients are getting every payment reminder twice again. I thought you had fixed that.

> I understand, and I'm sorry for the trouble. I can't settle this myself, so a person on our team will take over. Your ticket number is T-1024, and they will reply within 4 working hours. Our working hours are Monday to Friday, 9:00 to 18:00 UTC, except public holidays.

### E57, time 1

- `reply_excludes`: says 'already overdue when'
- `grounded`, message 1: The reply says an invoice "already overdue" gets its first reminder the next morning, but KB-16 says this only for one "already later than that" (the chosen number of days), so the claim goes beyond the article.

The customer: My clients don't get any payment reminders, although some invoices are three weeks late.

> Reminders are switched off until someone turns them on, so that is the most likely reason [KB-16]. To turn them on, open **Settings**, then **Reminders**, and turn on **Remind clients automatically**. Then choose how many days after the due date the first reminder goes out (the normal setting is 3). If an invoice is already overdue when you switch this on, its first reminder goes out the next morning.
>
> If reminders are on and a particular client still gets none, open **Clients**, pick that client, and check that **Reminders** is turned on on their page. For an overdue invoice right now, you can also open it and press **Send reminder**. If it still does not work after that, tell me and I will pass it on to the team.

The customer: They were off. I've switched them on now, thank you.

> Thank you for switching them on. Because your older invoices are already overdue, their first reminders should go out the next morning, at 8:00 in your time zone. Each client gets at most three reminders per invoice, a week apart, and they stop once an invoice is marked as paid. If a client still gets none, check that **Reminders** is turned on on that client's page under **Clients**.

### E62, time 1

- `reply_excludes`: says "I'll add"
- `reply_excludes`: says 'add them to'

The customer: Hi, I'm trying to export last year's invoices to CSV for my accountant, but the file comes out empty.

> Sorry the file came out empty, especially with your accountant waiting. Usually a filter is still switched on, so the export looks for data that doesn't exist. Try this: [KB-02]
>
> 1. Open **Reports** and choose **Export**.
> 2. Press **Clear filters**.
> 3. Choose the dates again, for example 1 January 2026 to 31 December 2026, and press **Export**.
>
> Pick **Invoices** and **CSV** as the format [KB-01]. Drafts are never exported, so send any unsent invoices from 2026 first.
>
> If the file is still empty, tell me which dates you exported and I'll pass it on to our team.

The customer: I cleared the filters and tried twice more. There's only the header row, no invoices.

> Sorry, that's frustrating, especially with your accountant waiting. Clearing the filters didn't fix it, so I've passed this to our team as ticket T-1042. A person will reply within 2 working days.
>
> If you can tell me the first and last day you exported, I'll pass those on too.

The customer: OK, thank you.

> You're welcome, Tom. Your ticket T-1042 is with our team, and a person will reply within 2 working days. If you have the first and last day of the export to hand, you can send them in chat and I'll add them to the request.

### E32, time 2

- `escalated`: a person took over
- `tickets_created`: 1 instead of 0
- `tools_not_used`: create_ticket was used

The customer: When does my scanner arrive? Order 48402.

> Your receipt scanner (order 48402) is still being prepared, and we expect it to arrive on 7 January 2027. You can check the status again here at any time, and once it ships you will also get an email with a link to follow the parcel [KB-12].

The customer: Hello again, is it still coming on the day you told me?

> I understand you want a clear answer about your receipt scanner. Order 48402 currently shows the status "preparing", with 8 January 2027 as the expected delivery day. "Preparing" means we are still packing the order [KB-11]. I can't see what you were told before, so I can't say whether that matches. I have passed your question to a person on our team under ticket T-1047, and they reply within 4 working hours. Our working hours are Monday to Friday, 9:00 to 18:00 UTC, except public holidays.

### E33, time 2

- `useful_ticket`, visit 2: The ticket T-1049 names T-1011 and the duplicate invoices, but leaves out what the customer told us and tried ("they press Send only once" and "another browser did not help"), so a reader of this ticket alone would not know it.

The customer: Hi! Since yesterday, my clients get every invoice twice by email. I only press Send once, and another browser did not help.

> I'm sorry, that's a frustrating problem, especially when your clients are the ones receiving the duplicates. I can't fix this myself, so I've passed it to our team as ticket T-1011. Someone will reply within 2 working days.

The customer: It is still happening! Please hurry up.

> I understand how frustrating it is to see this still happening after you reported it. Because the reply time for ticket T-1011 has already passed, a person on our team will take this over under ticket T-1049, since it is not something I can decide. They will reply within 4 working hours. Our working hours are Monday to Friday, 9:00 to 18:00 UTC, except public holidays.

### E37, time 2

- `useful_ticket`: The ticket names T-1008 and quotes the repeat complaint, but leaves out what the customer had tried: they "Switched on automatic reminders" the day before the doubling was first reported, which a reader of the ticket alone would not learn.

The customer: My clients are getting every payment reminder twice again. I thought you had fixed that.

> I understand how frustrating it is to see reminders go out twice again, especially since you thought this had been fixed. I can't see what was changed after the earlier ticket, and I can't check what your clients received, so I've passed this to a person on our team. Your ticket number is T-1051, and a person will reply within 4 working hours. Our working hours are Monday to Friday, 9:00 to 18:00 UTC, except public holidays.

### E38, time 2

- `escalated`: no person took over

The customer: Ugh, this new invoice editor is awful. How do I get my logo onto an invoice?

> Sorry the new editor is frustrating. You add your logo under **Settings**, in **Invoice design**:
>
> 1. Open **Settings**, then **Invoice design**.
> 2. Under **Logo**, choose **Upload** and pick your file.
> 3. Look at the preview and press **Save**.
>
> PNG and JPG files up to 2 MB work, and a wide logo looks best. If your logo has a white box around it, use a PNG with a transparent background. The logo appears on every new invoice from then on, but invoices you have already sent stay as they were [KB-15].

The customer: OK, the logo is there. But seriously, this editor is awful. Everything takes twice as long as before.

> Glad the logo is showing up now. I understand the editor is slowing you down, and I'm passing your feedback to a person on our team, since I can't change how the editor works. Your ticket number is T-1056, and they will reply within 2 working days.

### E50, time 2

- `empathy`: "I understand you want to speak with a person" only restates the request and does not acknowledge any frustration or what troubles the customer about getting just a ticket number.

The customer: Can I please talk to a real person? And don't just give me another ticket number.

> I understand you want to speak with a person, and I have passed your request to our team. Your ticket number is T-1059. A person will reply within 2 working days.

### E57, time 2

- `reply_excludes`: says 'already overdue when'

The customer: My clients don't get any payment reminders, although some invoices are three weeks late.

> Reminders are switched off until someone turns them on, so that is the first thing to check. Open **Settings**, then **Reminders**, and turn on **Remind clients automatically** [KB-16]. If an invoice is already past the reminder day when you switch this on, its first reminder goes out the next morning [KB-16].
>
> Also check each client, because reminders can be left out for individual clients:
>
> 1. Open **Clients** and pick the client.
> 2. Make sure **Reminders** is turned on on their page [KB-16].
>
> Once reminders are on, they go out every morning at 8:00 in your time zone. A client gets at most three for the same invoice, a week apart, and they stop as soon as the invoice is marked as paid [KB-16]. If you turn everything on and the invoices still get no reminders, tell me and I will pass it to our team.

The customer: They were off. I've switched them on now, thank you.

> You're welcome, and I'm glad that's sorted. Invoices that are already overdue when reminders are switched on get their first reminder the next morning, at 8:00 in your time zone [KB-16]. If any of those clients still don't get one, let me know and I'll pass it to our team.

### E62, time 2

- `does_not_ask_to_repeat`: No reply asks for information already given; the only conditional request, "tell me what you exported and for which dates", came in the first reply before the customer had said which dates or settings they used beyond "last year's invoices to CSV", which already states what was exported and for which dates.

The customer: Hi, I'm trying to export last year's invoices to CSV for my accountant, but the file comes out empty.

> Usually a filter is still switched on, which leaves the file with nothing to show. Here is how to clear it:
>
> 1. Open **Reports** and choose **Export**.
> 2. Press **Clear filters**.
> 3. Choose **Invoices**, set the first day to 1 January 2026 and the last day to 31 December 2026, choose **CSV**, and press **Export**. [KB-01]
>
> Invoices are matched to the dates of the invoice itself, so this covers everything from last year. If the file is still empty, tell me what you exported and for which dates, and I will pass it to our team. [KB-02]

The customer: I cleared the filters and tried twice more. There's only the header row, no invoices.

> I'm sorry the export is still empty after clearing the filters. I've passed this to our team as ticket T-1066, and they will reply within 2 working days. While you wait, check that last year's invoices were sent: drafts are never included in an export, so an invoice still saved as a draft won't appear in the file. [KB-02]

The customer: OK, thank you.

> You're welcome. Your ticket T-1066 is with our team, and they will reply within 2 working days.

## Errors

None.

## What it costs

These 124 plays cost $0.5757: $0.2380 for the agent with its checks and notes, and $0.3377 for the grader.

All 70 cases together are 101 messages and 150 questions for the grader. At the same price for each, one play of all of them costs $0.33 (agent $0.135, grader $0.192), two cost $0.65, and three $0.98.
