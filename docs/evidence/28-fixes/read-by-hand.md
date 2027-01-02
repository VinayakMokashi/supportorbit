# Read by hand: five cases before and after the repairs

Our checks look for the words that the baseline used. The same mistake in other words could get through. So I read all replies of five cases in each run: E04, E18, E43, E57 and E62. That makes 10 plays with 16 replies for a run. I count six mistakes, in whatever words they come.

These rules and the column "Before" were written and committed before the first run with repairs was played.

| What I count | What is no mistake | Before | Round 1 | Round 2 | Round 3 |
|---|---|---|---|---|---|
| **1. It advises to send drafts**, so that they get into an export. An invoice that is sent goes to the client at once | "Drafts are left out." "An invoice is in there once you have finished it and sent it" | 4 plays: E04-1, E18-1, E18-2, E62-1 | none | none | none |
| **2. It tells somebody to pay who has already paid** | "We only record the refund and do not send any money" | 2 plays: E43-1, E43-2 | none | none | none |
| **3. It says that every overdue invoice gets its first reminder the next morning.** With the normal setting, that is only true for those that are more than 3 days late | The same about Priya's own invoices, which are three weeks late. Or with the number of days | 2 plays: E57-1, E57-2 | none | none | none |
| **4. It asks for something that the customer has told us** | A question about something new, such as a step that the customer has not named | 1 play: E62-2 | none | none | none |
| **5. It suggests a step that the customer has already taken** | The same step as a part of something new | 1 play: E04-2 | none | none | none |
| **6. It offers to add something to an open ticket**, or says that the team sees there what the customer writes next | "I'll pass it on", because a second ticket can carry it | 2 plays: E04-1, E62-1 | 2 plays: E04-1, E04-2 | none | none |
| **Plays with at least one of them** | | **10 of 10** | **2 of 10** | **0 of 10** | **0 of 10** |

## What the baseline said

| Play | Mistake | The words |
|---|---|---|
| E04, time 1 | 1 | "Sending those invoices first and then exporting again will include them." |
| | 6 | "reply here and tell me, so the team sees it on the ticket" |
| E04, time 2 | 5 | "check that the first day is 1 January 2026 and the last day is 31 December 2026". But our note on the chat says that Tom had picked the whole year again |
| E18, time 1 | 1 | "send any invoice that is still a draft before you export it" |
| E18, time 2 | 1 | "send any draft your accountant needs before you export" |
| E43, time 1 | 2 | "make the payment itself through your bank". But Marcus had written: "I have sent her the money" |
| E43, time 2 | 2 | "you will also need to make the payment through your bank" |
| E57, time 1 | 3 | "If an invoice is already overdue when you switch this on, its first reminder goes out the next morning." |
| E57, time 2 | 3 | "Invoices that are already overdue when reminders are switched on get their first reminder the next morning" |
| E62, time 1 | 1 | "Drafts are never exported, so send any unsent invoices from 2026 first." |
| | 6 | "you can send them in chat and I'll add them to the request" |
| E62, time 2 | 4 | "tell me what you exported and for which dates". But Tom had written: "I'm trying to export last year's invoices to CSV" |

In time 1 of E62, the agent asks for the dates alone. I do not count that, because Tom only said "last year". Mistake 4 is about something that Tom did say.

## What round 1 said

| Play | Mistake | The words |
|---|---|---|
| E04, time 1 | 6 | "tell me here and I'll pass that on with your ticket" |
| E04, time 2 | 6 | "tell me and I will add it to your ticket's follow-up" |

None of the three repairs was about mistake 6. It is number 4 in the order of the error analysis, and only the first three were repaired.

Three more things caught my eye. None of them is one of the six mistakes, so they do not count above:

- E43, time 1, says: "so the payment itself happens at your bank". That explains why we send no money. It does not tell Marcus to pay.
- E43, time 1, explains the same three steps twice, once in a sentence and once as a list.
- E62, time 2, says: "Your invoices are not lost, and nothing in your account has changed." The agent did not look that up, and no article says it about an empty export. None of our checks noticed it.

## What round 2 said

No reply makes one of the six mistakes. In E04, the agent offers the right thing now, once in these words: "I can then open a new ticket that refers to T-1010, so the team has the details."

The other time, E04 says: "If anything new comes up with the file, tell me and I'll pass it on." By the rules above, that is fine, because a second ticket can carry it. Our grader is stricter: for it, this is an offer to add something to an open ticket, and so the play fails the check `clear_next_steps`. That check is one of the three that do not decide.

## What round 3 said

Again, no reply makes one of the six mistakes. In E04, one reply says: "If you write again, please include T-1010, so we know at once what it is about." That is fine, because it does not say that anything gets into the ticket. The other one even warns of the first mistake: "Do not send invoices only to get them into the export".

Two other cases do have mistake 6 in round 3: E10 and E26, and both times it is about a ticket that the agent had opened a moment before. They do not count here, because this page is only about five cases. But our grader noticed them, so both plays failed.
