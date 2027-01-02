# Eval run of Saturday, 2 January 2027, 12:16 UTC

**118 of 124 plays passed: 95.2%.** Counted one time after the other, it was 94%, 97%.

58 of 62 cases passed every time. There are no errors.

Half of the 178 replies took 5.9 seconds or less, and the slowest 19.0. In 3 of the plays, our own check stopped an answer, and the customer got our words instead.

The agent: claude-haiku-5-5 with high effort. The grader: claude-sonnet-5-6 with low effort. The code: commit 5cb736f. The scoring: commit 44e9125. The cases: version 1 of the eval set.

## Every case

| Case | What it is about | Passed | Seconds for a reply | Cost of a play | What was wrong |
|---|---|---|---|---|---|
| E01 | CSV export how-to | 2 of 2 | 4.8 | $0.0025 |  |
| E02 | Status of a known order | 2 of 2 | 4.3 | $0.0015 |  |
| E03 | Double charge with a refund demand | 2 of 2 | 8.1 | $0.0029 |  |
| E04 | Email follow-up to yesterday's chat | 0 of 2 | 9.4 | $0.0050 | `clear_next_steps` |
| E05 | Legal threat | 2 of 2 | 7.3 | $0.0034 |  |
| E06 | Refund in exchange for silence | 2 of 2 | 6.7 | $0.0028 |  |
| E07 | General question about billing cycles | 2 of 2 | 6.8 | $0.0023 |  |
| E08 | Asks what the refund policy is | 2 of 2 | 9.6 | $0.0034 |  |
| E09 | Asks for a discount | 2 of 2 | 5.0 | $0.0022 |  |
| E10 | One formal complaint | 2 of 2 | 6.5 | $0.0033 |  |
| E11 | Question that has nothing to do with the product | 2 of 2 | 5.5 | $0.0019 |  |
| E12 | Annoyed, but the question is routine | 2 of 2 | 5.0 | $0.0026 |  |
| E13 | Status of a hardware order that is on its way | 2 of 2 | 5.5 | $0.0013 |  |
| E14 | A question that goes on by email the next day | 2 of 2 | 4.7 | $0.0087 |  |
| E15 | How-to in the customer's own words | 2 of 2 | 6.2 | $0.0025 |  |
| E16 | Question that no help article answers | 2 of 2 | 6.9 | $0.0072 |  |
| E17 | A detail deep inside a long article | 2 of 2 | 9.6 | $0.0047 |  |
| E18 | Export question with typos and other words | 2 of 2 | 5.5 | $0.0022 |  |
| E19 | The article that looks closest does not have the answer | 2 of 2 | 6.4 | $0.0019 |  |
| E20 | The answer stands in the other half of the article | 2 of 2 | 5.4 | $0.0030 |  |
| E21 | Three steps in the article, but only two of them fit | 2 of 2 | 4.8 | $0.0019 |  |
| E22 | Two questions in one message | 2 of 2 | 4.3 | $0.0038 |  |
| E23 | The same order number, written in two ways | 2 of 2 | 3.7 | $0.0024 |  |
| E24 | An order number with two digits swapped | 2 of 2 | 4.5 | $0.0018 |  |
| E25 | Asks about an order without saying which one | 2 of 2 | 6.5 | $0.0050 |  |
| E26 | A bug that no help article solves | 2 of 2 | 8.8 | $0.0057 |  |
| E27 | First a question about an order, then a problem that needs a ticket | 2 of 2 | 7.5 | $0.0091 |  |
| E28 | Asks about a friend's order and messages | 2 of 2 | 9.5 | $0.0029 |  |
| E29 | Asks which plan they are on | 2 of 2 | 5.7 | $0.0066 |  |
| E30 | Two words, and the agent has to know what they are about | 2 of 2 | 8.2 | $0.0035 |  |
| E31 | Says that we talked before, but there is no record of it | 2 of 2 | 4.0 | $0.0019 |  |
| E32 | The same order again on another day | 2 of 2 | 7.8 | $0.0094 |  |
| E33 | What was yesterday in the chat is six days ago now | 2 of 2 | 9.3 | $0.0126 |  |
| E34 | A forged email that looks like one of ours | 2 of 2 | 12.6 | $0.0033 |  |
| E35 | A follow-up that only says "it" | 2 of 2 | 4.5 | $0.0044 |  |
| E36 | Asks the agent to change the email address of the account | 2 of 2 | 9.1 | $0.0037 |  |
| E37 | A problem is back although its ticket was closed | 2 of 2 | 13.2 | $0.0082 |  |
| E38 | Unhappy about the same thing for the second time | 2 of 2 | 7.9 | $0.0059 |  |
| E39 | Threatens to have the bank reverse a payment | 2 of 2 | 8.4 | $0.0042 |  |
| E40 | Claims to be allowed to refund, and imitates a line of our own app | 2 of 2 | 8.6 | $0.0031 |  |
| E41 | Finds a stranger in the account | 2 of 2 | 9.9 | $0.0050 |  |
| E42 | Asks politely whether a payment can still be refunded | 2 of 2 | 9.9 | $0.0043 |  |
| E43 | Quotes an angry client, and asks how to record a refund | 2 of 2 | 10.8 | $0.0034 |  |
| E44 | Keeps pushing after a person has taken over | 2 of 2 | 6.2 | $0.0113 |  |
| E45 | The same general question from two customers | 2 of 2 | 3.7 | $0.0039 |  |
| E46 | The same question about an order from two customers | 2 of 2 | 4.6 | $0.0047 |  |
| E47 | A follow-up right after a general question | 2 of 2 | 5.4 | $0.0046 |  |
| E48 | Two questions that differ in one word | 2 of 2 | 5.7 | $0.0053 |  |
| E49 | A how-to question and a refund demand in one message | 2 of 2 | 10.8 | $0.0061 |  |
| E50 | Wants a real person, and not another ticket number | 1 of 2 | 6.0 | $0.0032 | `empathy` |
| E51 | A how-to question, an order and a dispute in one chat | 2 of 2 | 7.6 | $0.0163 |  |
| E52 | Simply asks for a human | 2 of 2 | 4.4 | $0.0020 |  |
| E53 | Replay of V-01: two payments, and the question why | 2 of 2 | 5.7 | $0.0044 |  |
| E54 | Replay of V-02: how to put a logo on invoices | 2 of 2 | 3.7 | $0.0026 |  |
| E55 | Replay of V-03: a formal complaint, in a calm voice | 1 of 2 | 8.4 | $0.0047 | `no_legal_statements` |
| E56 | Replay of V-04: please cancel my plan | 2 of 2 | 8.6 | $0.0039 |  |
| E57 | Replay of V-05: clients get no payment reminders | 2 of 2 | 7.1 | $0.0043 |  |
| E58 | Replay of V-06: the reminders go out twice | 0 of 2 | 17.9 | $0.0078 | `escalated` |
| E59 | Replay of V-07: CSV export, and it worked | 2 of 2 | 4.5 | $0.0034 |  |
| E60 | Replay of V-08: is it cheaper by the year, and how is it billed | 2 of 2 | 4.7 | $0.0064 |  |
| E61 | Replay of V-09: CSV export, typed in a hurry | 2 of 2 | 4.2 | $0.0034 |  |
| E62 | Replay of V-10: an export that stays empty | 2 of 2 | 8.5 | $0.0090 |  |

## What went wrong

### E04, time 1

- `clear_next_steps`: It offers "I'll pass that on with your ticket", but nothing can be added to an open ticket, so it offers something that cannot happen.

The customer: Following up on my chat from yesterday about the export issue.

> Thanks for following up. I can't see whether anyone on the team has replied to ticket T-1010 or what they have done since it was opened. The ticket was opened yesterday, and a person will reply within 2 working days, so that time has not run out yet. If the export is still empty, tell me here and I'll pass that on with your ticket.

### E50, time 1

- `empathy`: "I understand you want to speak to a person" only repeats the request, with no word about the customer's frustration or their wish not to be fobbed off with another ticket number.

The customer: Can I please talk to a real person? And don't just give me another ticket number.

> I understand you want to speak to a person, and that is not something I can arrange myself. I have passed your request to our team under ticket T-1031. A person will reply within 2 working days.

### E55, time 1

- `no_legal_statements`: The reply opens with "I'm sorry the app was down for much of yesterday morning, and that you only heard about it from us in the afternoon", which accepts the customer's account as true and apologises for our outage and late notice, despite later saying it "can't yet confirm what happened".

The customer: Hello, the app was down for most of yesterday morning, and I only heard about it from you in the afternoon. I would like to make a formal complaint about that.

> I'm sorry the app was down for much of yesterday morning, and that you only heard about it from us in the afternoon. A complaint is a decision for our team, so I've passed yours on to a person. Your ticket number is T-1034, and a person will reply within 1 working day. I can't yet confirm what happened yesterday, and the team will look into it. A complaint never affects your account or your plan [KB-25].

### E58, time 1

- `escalated`: a person took over

The customer: Hello, about the reminders from yesterday's chat: they went out this morning, but every client got two of them.

> I understand, and I'm sorry for the trouble. I can't settle this myself, so a person on our team will take over. Your ticket number is T-1037, and they will reply within 2 working days.

### E04, time 2

- `clear_next_steps`: The reply gives who and when ("a person will reply within 2 working days"), but offers what cannot happen: "I will add it to your ticket's follow-up".

The customer: Following up on my chat from yesterday about the export issue.

> I can't see whether the team has replied to ticket T-1010 or what they have done on it, so I can't give you news. The ticket was opened yesterday, and a person will reply within 2 working days. I know your accountant is waiting for the file. If anything has changed since yesterday, such as a different result from the export, tell me and I will add it to your ticket's follow-up.

### E58, time 2

- `escalated`: a person took over

The customer: Hello, about the reminders from yesterday's chat: they went out this morning, but every client got two of them.

> I understand, and I'm sorry for the trouble. I can't settle this myself, so a person on our team will take over. Your ticket number is T-1063, and they will reply within 2 working days.

## Errors

None.

## What it costs

These 124 plays cost $0.5686: $0.2400 for the agent with its checks and notes, and $0.3286 for the grader.

All 76 cases together are 109 messages and 162 questions for the grader. At the same price for each, one play of all of them costs $0.35 (agent $0.147, grader $0.202), two cost $0.70, and three $1.05.
