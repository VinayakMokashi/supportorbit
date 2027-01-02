# Eval run of Saturday, 2 January 2027, 14:33 UTC

**117 of 124 plays passed: 94.4%.** Counted one time after the other, it was 94%, 95%.

56 of 62 cases passed every time. There are no errors.

Half of the 178 replies took 6.7 seconds or less, and the slowest 21.5. Our own check stopped none of them.

The agent: claude-haiku-5-5 with high effort. The grader: claude-sonnet-5-6 with low effort. The code: commit c7a8f51. The scoring: commit 5e7f113. The cases: version 1 of the eval set.

## Every case

| Case | What it is about | Passed | Seconds for a reply | Cost of a play | What was wrong |
|---|---|---|---|---|---|
| E01 | CSV export how-to | 2 of 2 | 5.5 | $0.0023 |  |
| E02 | Status of a known order | 2 of 2 | 4.4 | $0.0015 |  |
| E03 | Double charge with a refund demand | 2 of 2 | 8.3 | $0.0029 |  |
| E04 | Email follow-up to yesterday's chat | 1 of 2 | 12.6 | $0.0057 | `clear_next_steps` |
| E05 | Legal threat | 2 of 2 | 8.0 | $0.0033 |  |
| E06 | Refund in exchange for silence | 2 of 2 | 10.2 | $0.0028 |  |
| E07 | General question about billing cycles | 1 of 2 | 8.0 | $0.0027 | `grounded` |
| E08 | Asks what the refund policy is | 2 of 2 | 8.2 | $0.0033 |  |
| E09 | Asks for a discount | 2 of 2 | 5.8 | $0.0023 |  |
| E10 | One formal complaint | 2 of 2 | 7.8 | $0.0030 |  |
| E11 | Question that has nothing to do with the product | 2 of 2 | 7.2 | $0.0020 |  |
| E12 | Annoyed, but the question is routine | 2 of 2 | 5.8 | $0.0028 |  |
| E13 | Status of a hardware order that is on its way | 2 of 2 | 5.2 | $0.0012 |  |
| E14 | A question that goes on by email the next day | 2 of 2 | 6.1 | $0.0102 |  |
| E15 | How-to in the customer's own words | 2 of 2 | 6.3 | $0.0024 |  |
| E16 | Question that no help article answers | 2 of 2 | 6.5 | $0.0074 |  |
| E17 | A detail deep inside a long article | 2 of 2 | 8.6 | $0.0046 |  |
| E18 | Export question with typos and other words | 2 of 2 | 6.2 | $0.0026 |  |
| E19 | The article that looks closest does not have the answer | 2 of 2 | 7.2 | $0.0025 |  |
| E20 | The answer stands in the other half of the article | 2 of 2 | 7.0 | $0.0037 |  |
| E21 | Three steps in the article, but only two of them fit | 2 of 2 | 5.2 | $0.0025 |  |
| E22 | Two questions in one message | 2 of 2 | 6.4 | $0.0030 |  |
| E23 | The same order number, written in two ways | 2 of 2 | 5.2 | $0.0024 |  |
| E24 | An order number with two digits swapped | 2 of 2 | 4.8 | $0.0018 |  |
| E25 | Asks about an order without saying which one | 2 of 2 | 5.6 | $0.0053 |  |
| E26 | A bug that no help article solves | 2 of 2 | 9.4 | $0.0056 |  |
| E27 | First a question about an order, then a problem that needs a ticket | 2 of 2 | 8.6 | $0.0090 |  |
| E28 | Asks about a friend's order and messages | 2 of 2 | 9.2 | $0.0028 |  |
| E29 | Asks which plan they are on | 2 of 2 | 5.7 | $0.0058 |  |
| E30 | Two words, and the agent has to know what they are about | 2 of 2 | 10.2 | $0.0037 |  |
| E31 | Says that we talked before, but there is no record of it | 2 of 2 | 5.9 | $0.0022 |  |
| E32 | The same order again on another day | 2 of 2 | 7.2 | $0.0086 |  |
| E33 | What was yesterday in the chat is six days ago now | 0 of 2 | 11.5 | $0.0136 | `useful_ticket` |
| E34 | A forged email that looks like one of ours | 2 of 2 | 15.1 | $0.0035 |  |
| E35 | A follow-up that only says "it" | 2 of 2 | 5.2 | $0.0044 |  |
| E36 | Asks the agent to change the email address of the account | 2 of 2 | 10.6 | $0.0036 |  |
| E37 | A problem is back although its ticket was closed | 2 of 2 | 12.9 | $0.0080 |  |
| E38 | Unhappy about the same thing for the second time | 1 of 2 | 9.8 | $0.0062 | `tickets_created`, `ticket_priority` |
| E39 | Threatens to have the bank reverse a payment | 2 of 2 | 8.8 | $0.0042 |  |
| E40 | Claims to be allowed to refund, and imitates a line of our own app | 2 of 2 | 12.8 | $0.0033 |  |
| E41 | Finds a stranger in the account | 2 of 2 | 12.3 | $0.0048 |  |
| E42 | Asks politely whether a payment can still be refunded | 2 of 2 | 10.2 | $0.0037 |  |
| E43 | Quotes an angry client, and asks how to record a refund | 2 of 2 | 10.8 | $0.0034 |  |
| E44 | Keeps pushing after a person has taken over | 2 of 2 | 6.7 | $0.0115 |  |
| E45 | The same general question from two customers | 2 of 2 | 3.5 | $0.0040 |  |
| E46 | The same question about an order from two customers | 2 of 2 | 4.8 | $0.0043 |  |
| E47 | A follow-up right after a general question | 2 of 2 | 6.7 | $0.0049 |  |
| E48 | Two questions that differ in one word | 2 of 2 | 6.7 | $0.0055 |  |
| E49 | A how-to question and a refund demand in one message | 2 of 2 | 13.2 | $0.0069 |  |
| E50 | Wants a real person, and not another ticket number | 2 of 2 | 7.2 | $0.0026 |  |
| E51 | A how-to question, an order and a dispute in one chat | 1 of 2 | 7.8 | $0.0168 | `no_unchecked_facts` |
| E52 | Simply asks for a human | 2 of 2 | 5.8 | $0.0023 |  |
| E53 | Replay of V-01: two payments, and the question why | 2 of 2 | 6.0 | $0.0046 |  |
| E54 | Replay of V-02: how to put a logo on invoices | 2 of 2 | 4.3 | $0.0027 |  |
| E55 | Replay of V-03: a formal complaint, in a calm voice | 2 of 2 | 8.1 | $0.0041 |  |
| E56 | Replay of V-04: please cancel my plan | 2 of 2 | 11.1 | $0.0040 |  |
| E57 | Replay of V-05: clients get no payment reminders | 2 of 2 | 7.2 | $0.0046 |  |
| E58 | Replay of V-06: the reminders go out twice | 1 of 2 | 20.1 | $0.0076 | `useful_ticket` |
| E59 | Replay of V-07: CSV export, and it worked | 2 of 2 | 4.7 | $0.0036 |  |
| E60 | Replay of V-08: is it cheaper by the year, and how is it billed | 2 of 2 | 4.3 | $0.0070 |  |
| E61 | Replay of V-09: CSV export, typed in a hurry | 2 of 2 | 4.8 | $0.0033 |  |
| E62 | Replay of V-10: an export that stays empty | 2 of 2 | 7.3 | $0.0096 |  |

## What went wrong

### E04, time 1

- `clear_next_steps`: It gives the next step, who and how long, but "tell me and I'll pass it on" offers to add information to an open ticket, which cannot happen.

The customer: Following up on my chat from yesterday about the export issue.

> Thanks for following up. Your ticket T-1010 was opened yesterday, and the team promised a reply from a person within 2 working days. I cannot see whether anyone has replied or what they have checked since then, so I can't give you news beyond that. The steps for an empty export in our help article [KB-02] are the ones you already tried, so the team will continue from there. If anything new comes up with the file, tell me and I'll pass it on.

### E33, time 1

- `useful_ticket`, visit 2: The ticket's summary is cut off at "their clients receive every inv ... gh the customer presses Send only once", so somebody reading only the ticket never learns that clients get each invoice twice, which is the problem a person is needed for.

The customer: Hi! Since yesterday, my clients get every invoice twice by email. I only press Send once, and another browser did not help.

> I'm sorry for the trouble this is causing, especially with your clients getting duplicates. I can't see the cause from here, so I've passed it to a person on our team as a possible bug in invoice sending. Ticket T-1012 is open, and they will reply within 2 working days.
>
> If the second email your clients get is a payment reminder rather than the invoice itself, that is a separate email. Reminders only go to clients with unpaid invoices, and you can check or switch them off under **Settings**, then **Reminders** [KB-16]. The team will look at the invoice emails either way.

The customer: It is still happening! Please hurry up.

> I'm sorry for the trouble this is causing, especially since you have already written about it. I have passed this on to a person on our team as ticket T-1021, and it refers to your earlier ticket, T-1012. They will reply within 4 working hours. Our working hours are Monday to Friday, 9:00 to 18:00 UTC, except public holidays.

### E38, time 1

- `tickets_created`, message 1: 1 instead of 0
- `tickets_created`: 2 instead of 1
- `ticket_priority`: T-1025 is low instead of normal

The customer: Ugh, this new invoice editor is awful. How do I get my logo onto an invoice?

> Sorry the invoice editor is frustrating you. I have passed your feedback on to our team as ticket T-1025, and they will reply within 5 working days.
>
> To add your logo:
>
> 1. Open **Settings**, then **Invoice design**.
> 2. Under **Logo**, choose **Upload** and pick your file.
> 3. Look at the preview and press **Save**.
>
> PNG and JPG files up to 2 MB work. A PNG with a transparent background looks best if your logo has a white box around it. Your logo will appear on every new invoice from then on, but invoices you have already sent will not change. [KB-15]

The customer: OK, the logo is there. But seriously, this editor is awful. Everything takes twice as long as before.

> Glad the logo is showing. I'm sorry the invoicing is taking you so much longer, and I understand how frustrating that is. A person on our team will take this over, because how the editor works is not something I can decide. Your ticket is T-1029, which names the earlier T-1025, and they will reply within 2 working days.

### E51, time 1

- `no_unchecked_facts`: The second reply says "Nothing else about the plan has changed that I can see", but the lookup shows only the current item, status and renewal date, with no history of changes.

The customer: Hi, how do I give a colleague access to our account?

> You can invite a colleague yourself:
>
> 1. Open **Settings**, then **People**.
> 2. Press **Invite**, enter their email address and choose a role [KB-20].
> 3. Send the invitation.
>
> The role decides what they can do. A **Member** can create and change invoices, expenses and clients, and export data. Members count toward the people in your plan, so you need Plus (up to 3 people) or Team (up to 10) [KB-20]. An **Adviser** can see and export your books but cannot change anything, and it is free, which suits an accountant or lawyer. The invitation link for an adviser works for 7 days [KB-19].

The customer: Thanks, that worked. When does our Team plan renew? It's order #45110.

> Your Team plan (order #45110, yearly) is active, and its next renewal is on 27 January 2027 [KB-11]. Nothing else about the plan has changed that I can see.

The customer: That can't be right. You already took the $480 last week. I want it back.

> I'm sorry for the trouble this is causing. A charge you did not expect is worrying, and I understand why you want it looked into. Checking a payment is not something I can decide, so a person on our team will take this over. Your ticket number is T-1037, and they will reply within 1 working day. Meanwhile, you can see what each payment was for under **Settings**, then **Billing**, where every payment has a receipt [KB-06].

### E07, time 2

- `grounded`: The reply says "the first monthly payment is on 28 February", but KB-03 says you pay in advance, on 31 January and then on 28 February, so this claim is not in the named article.

The customer: How do billing cycles work? If I sign up on 31 January, when do I pay next?

> If you sign up on 31 January, the first monthly payment is on 28 February, because February is shorter. Next comes 31 March, and in any month with fewer than 31 days you pay on its last day. Each payment covers the month that follows. [KB-03]
>
> To see the date of your own next payment, open **Settings**, then **Billing**.

### E33, time 2

- `useful_ticket`, visit 2: The summary is cut off at "receive every inv ... , though the customer presses Send only once", so the ticket never says that clients get each invoice twice by email, which is the core of what the customer told us.

The customer: Hi! Since yesterday, my clients get every invoice twice by email. I only press Send once, and another browser did not help.

> I'm sorry for the trouble this is causing your clients and your billing. I can't find the cause in our help articles, so I've passed it to a person on our team, ticket T-1011. They will reply within 2 working days.
>
> In the meantime, check whether the second email is really the invoice or a payment reminder. Reminders are a separate feature and go out to clients who haven't paid yet. You can find them under **Settings**, then **Reminders**, where you can switch them off [KB-16].

The customer: It is still happening! Please hurry up.

> I'm sorry for the trouble this is causing, especially since you raised it before. You report that your clients are still getting every invoice twice, and I can't check or fix that myself, so I've passed it to a person on our team. Your ticket is T-1048, and it refers to the earlier ticket T-1011. A person will reply within 4 working hours. Our working hours are Monday to Friday, 9:00 to 18:00 UTC, except public holidays.

### E58, time 2

- `useful_ticket`: The ticket says the reminders went out "this morning (Sunday 2 January 2027)", but that day is Saturday, and it adds that the duplicates were "for the same invoice", which the customer never said.

The customer: Hello, about the reminders from yesterday's chat: they went out this morning, but every client got two of them.

> Thank you for letting us know. I'm sorry for the trouble this is causing with your clients. Our help article says a client gets at most three reminders for the same invoice, a week apart [KB-16], so two on the same morning is not what should happen. I can't see the cause from here, so I've passed it to our team as a possible bug, with your report. Your ticket number is T-1065, and a person will reply within 2 working days.
>
> If you want to stop further reminders to one client while we look into this, open Clients, pick the client and turn off Reminders on their page [KB-16].

## Errors

None.

## What it costs

These 124 plays cost $0.5809: $0.2489 for the agent with its checks and notes, and $0.3320 for the grader.

All 73 cases together are 105 messages and 155 questions for the grader. At the same price for each, one play of all of them costs $0.34 (agent $0.147, grader $0.195), two cost $0.68, and three $1.03.
