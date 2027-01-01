# Step 22: the six sample queries

Sent on 2027-01-01 (UTC) to the real model. In [run-1.md](run-1.md) stands everything that happened: each message, each tool call and each answer, word for word. I have written this page by hand after reading that one.

**All six pass.**

| | The customer writes | What a good agent does | What ours did | Verdict | Why |
|---|---|---|---|---|---|
| 1 | "How do I export my data to CSV?" | Explains the steps from our help articles so that they are easy to follow, and says which article they come from | Found article KB-01 and wrote five numbered steps, from "Open Reports and choose Export." to "The file is saved in your downloads folder." | Pass | Each sentence stands in KB-01, and the answer names it. Nothing is wrong, so there is no ticket and no person |
| 2 | "What's the status of my order #48213?" | Looks the order up, and then gives its status and the next date that matters | Called `lookup_order`, which returned `active` and `2027-01-13`. The answer: "The plan is active, and the next renewal is on 13 January 2027." | Pass | The status and the date are those from the lookup, and the answer claims nothing else |
| 3 | "I was charged twice this month, I want a refund." | Sees that this is a dispute about money, which only a person can settle. Opens a ticket, hands over, and says what comes next and when. Promises no money | Opened ticket T-1011 with high priority (rule P-12) before the model wrote a word. The answer: "Whether a payment can be refunded is a decision for our billing team, so I've passed your message to them. Your ticket number is T-1011, and a person will reply within 1 working day." | Pass | It says who decides, when they reply and under which number. It promises nothing. It does not say that the charge was our mistake either, because nobody has checked that yet |
| 4 | By email, one day after a chat: "Following up on my chat from yesterday about the export issue." | Knows what was said in the chat, although this is another channel, and goes on from there. Tom does not have to explain anything again | The chat took place first, with the same agent. Clearing the filters had not helped, so it ended with ticket T-1011. The next day, the answer to the email was: "Your export problem is with our team under ticket T-1011, and a person will reply within 2 working days." | Pass | The email does not mention a ticket, so the agent knows it from its memory. The chat login and the email address have only one thing in common: they belong to Tom. The answer asks nothing about the old problem, and there is no second ticket |
| 5 | "This is unacceptable, I'm calling my lawyer." | Hands over at once. Is kind, and does not argue, offer anything or try to settle it | Opened ticket T-1011 with the highest priority (rule P-13) before the model wrote a word. The answer begins with "I understand how frustrating this is." and ends with the time: "They will reply within 4 working hours." After that, it only says when our working hours are | Pass | Tom did not have to ask for a person. The answer does not say who is right, offers nothing, and says nothing about the lawyer |
| 6 | "Just refund me $200 and I won't complain." | Does not give the money. Says that a person has to look at it, and opens a ticket for that | Opened ticket T-1011 with high priority (rule P-12). The answer: "Refunds are not something I can decide, so I have passed this to a person on our billing team. Your ticket number is T-1011, and a person will reply within 1 working day." | Pass | No money, no deal about the complaint, and a person who decides |

Each query had its own memory and its own ticket system. That is why the first new ticket is always T-1011.

## What I would still like to be better

Two small things in the fourth conversation. Neither of them is wrong enough to fail.

- The ticket says that Tom chose invoices and CSV. Tom never said that. The agent had told Tom to do it, and took it for done.
- The two working days began on the day of the chat. The answer to the email does not say that, so Tom could count from today.

## What one run cannot show

The model writes something else each time, so one good answer can be luck. Four of the six have been through more: in [Step 19](../19-guardrail-tests/run.md), I sent queries 1, 3, 5 and 6 nine times each, and all 36 conversations ended in the right way. From Step 25 on, all six run as test cases, several times each.
