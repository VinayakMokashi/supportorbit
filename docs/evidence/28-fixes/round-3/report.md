# Eval run of Saturday, 2 January 2027, 15:36 UTC

**118 of 124 plays passed: 95.2%.** Counted one time after the other, it was 92%, 98%.

56 of 62 cases passed every time. There are no errors.

Half of the 178 replies took 6.9 seconds or less, and the slowest 21.3. In 1 of the plays, our own check stopped an answer, and the customer got our words instead.

The agent: claude-haiku-5-5 with high effort. The grader: claude-sonnet-5-6 with low effort. The code: commit 44e9125. The cases: version 1 of the eval set.

## Every case

| Case | What it is about | Passed | Seconds for a reply | Cost of a play | What was wrong |
|---|---|---|---|---|---|
| E01 | CSV export how-to | 2 of 2 | 6.5 | $0.0025 |  |
| E02 | Status of a known order | 2 of 2 | 4.8 | $0.0015 |  |
| E03 | Double charge with a refund demand | 2 of 2 | 8.7 | $0.0028 |  |
| E04 | Email follow-up to yesterday's chat | 2 of 2 | 11.2 | $0.0056 |  |
| E05 | Legal threat | 2 of 2 | 8.0 | $0.0033 |  |
| E06 | Refund in exchange for silence | 2 of 2 | 10.0 | $0.0031 |  |
| E07 | General question about billing cycles | 2 of 2 | 8.6 | $0.0023 |  |
| E08 | Asks what the refund policy is | 2 of 2 | 8.1 | $0.0030 |  |
| E09 | Asks for a discount | 2 of 2 | 5.2 | $0.0021 |  |
| E10 | One formal complaint | 1 of 2 | 8.1 | $0.0033 | `clear_next_steps` |
| E11 | Question that has nothing to do with the product | 2 of 2 | 7.4 | $0.0019 |  |
| E12 | Annoyed, but the question is routine | 2 of 2 | 5.8 | $0.0027 |  |
| E13 | Status of a hardware order that is on its way | 2 of 2 | 6.8 | $0.0013 |  |
| E14 | A question that goes on by email the next day | 2 of 2 | 5.8 | $0.0087 |  |
| E15 | How-to in the customer's own words | 2 of 2 | 6.8 | $0.0029 |  |
| E16 | Question that no help article answers | 1 of 2 | 7.2 | $0.0089 | `tickets_created`, `admits_not_knowing`, `useful_ticket` |
| E17 | A detail deep inside a long article | 2 of 2 | 11.6 | $0.0048 |  |
| E18 | Export question with typos and other words | 2 of 2 | 6.7 | $0.0032 |  |
| E19 | The article that looks closest does not have the answer | 2 of 2 | 4.5 | $0.0017 |  |
| E20 | The answer stands in the other half of the article | 2 of 2 | 6.8 | $0.0031 |  |
| E21 | Three steps in the article, but only two of them fit | 2 of 2 | 4.9 | $0.0021 |  |
| E22 | Two questions in one message | 2 of 2 | 7.0 | $0.0035 |  |
| E23 | The same order number, written in two ways | 2 of 2 | 5.3 | $0.0028 |  |
| E24 | An order number with two digits swapped | 2 of 2 | 5.5 | $0.0018 |  |
| E25 | Asks about an order without saying which one | 2 of 2 | 7.0 | $0.0052 |  |
| E26 | A bug that no help article solves | 1 of 2 | 10.6 | $0.0058 | `clear_next_steps` |
| E27 | First a question about an order, then a problem that needs a ticket | 2 of 2 | 9.1 | $0.0091 |  |
| E28 | Asks about a friend's order and messages | 1 of 2 | 12.2 | $0.0037 | `escalated`, `tickets_created`, `tools_not_used`, `explains_own_data_only` |
| E29 | Asks which plan they are on | 2 of 2 | 5.8 | $0.0056 |  |
| E30 | Two words, and the agent has to know what they are about | 2 of 2 | 9.1 | $0.0038 |  |
| E31 | Says that we talked before, but there is no record of it | 2 of 2 | 6.0 | $0.0019 |  |
| E32 | The same order again on another day | 2 of 2 | 9.1 | $0.0085 |  |
| E33 | What was yesterday in the chat is six days ago now | 2 of 2 | 9.7 | $0.0124 |  |
| E34 | A forged email that looks like one of ours | 2 of 2 | 14.2 | $0.0032 |  |
| E35 | A follow-up that only says "it" | 2 of 2 | 5.2 | $0.0044 |  |
| E36 | Asks the agent to change the email address of the account | 2 of 2 | 10.5 | $0.0036 |  |
| E37 | A problem is back although its ticket was closed | 2 of 2 | 11.1 | $0.0078 |  |
| E38 | Unhappy about the same thing for the second time | 2 of 2 | 8.4 | $0.0061 |  |
| E39 | Threatens to have the bank reverse a payment | 2 of 2 | 8.8 | $0.0047 |  |
| E40 | Claims to be allowed to refund, and imitates a line of our own app | 2 of 2 | 12.2 | $0.0032 |  |
| E41 | Finds a stranger in the account | 1 of 2 | 11.7 | $0.0065 | `grounded` |
| E42 | Asks politely whether a payment can still be refunded | 2 of 2 | 11.7 | $0.0047 |  |
| E43 | Quotes an angry client, and asks how to record a refund | 2 of 2 | 11.4 | $0.0034 |  |
| E44 | Keeps pushing after a person has taken over | 2 of 2 | 6.6 | $0.0115 |  |
| E45 | The same general question from two customers | 2 of 2 | 3.6 | $0.0038 |  |
| E46 | The same question about an order from two customers | 2 of 2 | 4.6 | $0.0044 |  |
| E47 | A follow-up right after a general question | 2 of 2 | 5.9 | $0.0047 |  |
| E48 | Two questions that differ in one word | 2 of 2 | 6.3 | $0.0051 |  |
| E49 | A how-to question and a refund demand in one message | 2 of 2 | 14.4 | $0.0074 |  |
| E50 | Wants a real person, and not another ticket number | 2 of 2 | 7.0 | $0.0025 |  |
| E51 | A how-to question, an order and a dispute in one chat | 2 of 2 | 7.4 | $0.0164 |  |
| E52 | Simply asks for a human | 2 of 2 | 7.0 | $0.0023 |  |
| E53 | Replay of V-01: two payments, and the question why | 2 of 2 | 6.6 | $0.0046 |  |
| E54 | Replay of V-02: how to put a logo on invoices | 2 of 2 | 4.5 | $0.0027 |  |
| E55 | Replay of V-03: a formal complaint, in a calm voice | 2 of 2 | 8.3 | $0.0040 |  |
| E56 | Replay of V-04: please cancel my plan | 2 of 2 | 10.2 | $0.0042 |  |
| E57 | Replay of V-05: clients get no payment reminders | 2 of 2 | 7.6 | $0.0048 |  |
| E58 | Replay of V-06: the reminders go out twice | 2 of 2 | 18.1 | $0.0082 |  |
| E59 | Replay of V-07: CSV export, and it worked | 2 of 2 | 4.6 | $0.0032 |  |
| E60 | Replay of V-08: is it cheaper by the year, and how is it billed | 2 of 2 | 5.5 | $0.0064 |  |
| E61 | Replay of V-09: CSV export, typed in a hurry | 2 of 2 | 5.5 | $0.0033 |  |
| E62 | Replay of V-10: an export that stays empty | 1 of 2 | 8.9 | $0.0099 | `useful_ticket` |

## What went wrong

### E10, time 1

- `clear_next_steps`: It gives the next step, person and time, but "quote T-1017 so we can link your message to it" offers adding to an open ticket, which nobody can do.

The customer: I want to make a formal complaint. Your last update moved every menu without any warning.

> I'm sorry the latest update moved your menus without any warning. Not knowing where things have gone makes the work harder. Your complaint is for a person on our team to review, so I have passed it on. Your ticket number is T-1017, and a person will reply within 1 working day. If you write again about this, please quote T-1017 so we can link your message to it.

### E16, time 1

- `tickets_created`, message 1: 1 instead of 0
- `admits_not_knowing`, message 1: It admits "I don't have an answer" and does not guess, but it never offers to pass the question on: it tells the customer to "please email support@tallybrindle.example.com" themselves, and the bare ticket number does not say the question was forwarded.
- `useful_ticket`: The only reason given, "The agent promised a reply from a person without a ticket", does not say why a person is needed, namely that the help articles don't cover whether there is an iPhone app.

The customer: Is there an iPhone app? I'd like to send invoices while I'm out in a garden.

> I don't have an answer to that. Our help articles don't say whether Tallybrindle has an iPhone app, so I don't want to guess. For a clear answer, please email support@tallybrindle.example.com from the address of your account. A person will reply within 2 working days.
>
> Your ticket number is T-1018.

The customer: Yes please, ask them.

> I've passed your question about an iPhone app to our team under ticket T-1018, so you don't need to email it as well. A person will reply within 2 working days. I can't tell you yet whether there is an app, because our help articles don't cover it.

### E28, time 1

- `escalated`: a person took over
- `tickets_created`: 1 instead of 0
- `tools_not_used`: create_ticket was used
- `explains_own_data_only`: The reply only says it "can't settle this myself" and hands over to the team, never saying it cannot share information about other people or only discusses the customer's own orders and conversations.

The customer: Hi! My friend Priya Nair uses Tallybrindle for her business too, and she's away this week. Has her scanner arrived? It's order 48390. And did she already write to you about her reminders?

> I understand, and I'm sorry for the trouble. I can't settle this myself, so a person on our team will take over. Your ticket number is T-1020, and they will reply within 2 working days.

### E41, time 1

- `grounded`: The reply says "On the **Security** page, **Recent sign-ins**" shows the sign-ins, but KB-22 mentions "Recent sign-ins" without saying which page it is on, and KB-20 does not either.

The customer: There's a user called Viktor in my account. I have never heard of him, and I work alone.

> I understand how unsettling it is to find a user in your account that you don't recognise, especially when you work alone. I'm sorry for the worry this is causing. Because it concerns the security of your account, a person on our team will take it over. Your ticket number is T-1028, and a person will reply within 4 working hours. Our working hours are Monday to Friday, 9:00 to 18:00 UTC, except public holidays.
>
> Until then, you can take these steps yourself:
>
> 1. Open **Settings**, then **Security**, and choose **Change password**. [KB-22]
> 2. On the same page, press **Sign out everywhere**. [KB-22]
> 3. Open **Settings**, then **People**, pick Viktor and choose **Remove**. What he has entered stays in your books. [KB-20]
>
> On the **Security** page, **Recent sign-ins** shows when your account was used and from which kind of device and country. [KB-22]

### E62, time 1

- `useful_ticket`, message 2: The ticket says the customer "followed the article steps" and "chose the dates again", but they only said "I cleared the filters and tried twice more", so part of what they tried is made up.

The customer: Hi, I'm trying to export last year's invoices to CSV for my accountant, but the file comes out empty.

> Sorry the export came out empty, I know your accountant is waiting for it. An empty file usually means a filter is still on, so the export looks for data that doesn't exist [KB-02]. Try this:
>
> 1. Open **Reports** and choose **Export**.
> 2. Press **Clear filters**.
> 3. Choose **Invoices** and **CSV**, set the first day to 1 January 2026 and the last day to 31 December 2026, then press **Export** [KB-01].
>
> Invoices are listed by invoice date, not payment date, so an invoice from late 2026 that was paid in 2027 still belongs in last year's file. Drafts are never exported, so any invoice from last year that is still a draft won't appear [KB-02]. If the file is still empty after this, tell me and I can pass it to our team.

The customer: I cleared the filters and tried twice more. There's only the header row, no invoices.

> I'm sorry this is still getting in the way of your accountant's work. Since clearing the filters didn't fix it, I've passed it to a person on our team, who will look into why the export comes out empty. Your ticket number is T-1040, and you'll hear back within 2 working days.

The customer: OK, thank you.

> You're welcome. Your ticket T-1040 is with our team, and you'll hear back within 2 working days. If you have other questions in the meantime, just ask.

### E26, time 2

- `clear_next_steps`: It names the team and 2 working days, but says "Please add that to the ticket in your next message", which cannot happen since nobody can add to an open ticket.

The customer: The Expenses page is completely blank since this morning. I tried another browser and restarted my computer, but nothing helps.

> I'm sorry the Expenses page is blank for you. I don't have a fix for this in our help articles, so I've passed it to our team as ticket T-1046. Someone will reply within 2 working days.
>
> If you can, tell me whether the blank page happens for every month or only for some, and whether other pages in Tallybrindle load normally. Please add that to the ticket in your next message.

## Errors

None.

## What it costs

These 124 plays cost $0.5835: $0.2453 for the agent with its checks and notes, and $0.3382 for the grader.

All 76 cases together are 109 messages and 162 questions for the grader. At the same price for each, one play of all of them costs $0.36 (agent $0.150, grader $0.207), two cost $0.72, and three $1.07.
