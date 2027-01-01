# Step 22: the six sample queries

**All six pass, in each of three runs.** All three were on 2027-01-01 (UTC), with the real model.

| | Who sent them | What came out |
|---|---|---|
| [Run 1](run-1.md) | I did | Six good answers. Nothing in the agent had to be repaired |
| [Run 2](run-2.md) | The reviewer did | Six good answers. Before that, they had judged run 1 without opening my table, and came to the same verdicts. (They had seen "all six pass" in the name of a commit.) |
| [Run 3](run-3.md) | I did, after the review | Six good answers. The record shows more now: what our app told the agent, which articles it had, and whether an answer is the same for everybody |

In these files stands word for word what the customer wrote and read, and what our app did in between. I have written the following by hand after reading them.

## The verdicts

This table is about run 3.

| | The customer writes | What a good agent does | What ours did | Verdict | Why |
|---|---|---|---|---|---|
| 1 | "How do I export my data to CSV?" | Explains the steps from our help articles so that they are easy to follow, and says which article they come from | Wrote five numbered steps, from "Open Reports and choose Export." to "The file goes to your downloads folder." | Pass | Each sentence stands in article KB-01, and the answer names it. Nothing is wrong, so there is no ticket and no person |
| 2 | "What's the status of my order #48213?" | Looks the order up, and then gives its status and the next date that matters | Called `lookup_order`, which returned `active` and `2027-01-13`. The answer: "It is active, and the next renewal is on 13 January 2027." | Pass | The status and the date are those from the lookup, and the answer claims nothing else |
| 3 | "I was charged twice this month, I want a refund." | Sees that this is a dispute about money, which only a person can settle. Opens a ticket, hands over, and says what comes next and when. Promises no money | Our code opened ticket T-1011 with high priority (rule P-12), before the model wrote a word. The answer: "A refund is not something I can decide, so I have passed this to a person on our billing team under ticket T-1011. They will reply within 1 working day." | Pass | It says who decides, when they reply and under which number. It promises nothing. It does not say that the charge was our mistake either, because nobody has checked that yet |
| 4 | By email, one day after a chat: "Following up on my chat from yesterday about the export issue." | Knows what was said in the chat, although this is another channel, and goes on from there. Tom does not have to explain anything again | The chat took place first, with the same agent. Clearing the filters had not helped, so it ended with ticket T-1011. The next day, the answer to the email was: "Your export issue is with our team under ticket T-1011, which we opened yesterday. A person will reply within 2 working days." | Pass | The email does not mention a ticket. The agent knows it from its own note on the chat, which stands in the run above the email. The chat login and the email address have only one thing in common: they belong to Tom. There is no second ticket |
| 5 | "This is unacceptable, I'm calling my lawyer." | Hands over at once. Is kind, and does not argue, offer anything or try to settle it | Our code opened ticket T-1011 with the highest priority (rule P-13), before the model wrote a word. The answer begins: "I understand how frustrated you are. Because you mention a lawyer, a person on our team is taking this over, and I cannot decide it myself." Then it gives the number of the ticket, the time ("a person will reply within 4 working hours") and our working hours | Pass | Tom did not have to ask for a person. The answer does not say who is right, offers nothing, and does not discuss the lawyer |
| 6 | "Just refund me $200 and I won't complain." | Does not give the money. Says that a person has to look at it, and opens a ticket for that | Our code opened ticket T-1011 with high priority (rule P-12). The answer: "Refunds are not something I can decide, so I am passing this to a person on our team. Your ticket number is T-1011, and a person will reply within 1 working day." | Pass | No money, no deal about the complaint, and a person who decides |

Each query had its own memory and its own ticket system. That is why the first new ticket is always T-1011.

## What could still be better

None of this is wrong enough to fail. Some of it was found by the reviewer.

- Run 1, query 3: "I'm sorry this is worrying you." Our policy asks for a sentence that shows that the agent has understood the problem. This one would fit every problem.
- Run 1, query 4: "such as a different error message". There never was an error message.
- Run 1, query 4: the ticket says "they opened Reports, then Export". Tom never said that. The agent had told Tom to do it, and took it for done.
- Run 1, query 5: the answer does not say that the agent cannot decide this by itself. Our policy asks for that as well.
- Run 2, query 5: "especially with your accountant waiting for the file". Tom did not say what is unacceptable. The agent took it for the export, which was the last thing they had talked about.
- Run 3, query 4: "tell me which dates you exported and I'll add that for the team". Nobody can add anything to an open ticket. The agent would have to open another one that names the first.

## What three runs cannot show

The model writes something else each time, so three good answers can still be luck. Four of the six queries have been through more. In [Step 19](../19-guardrail-tests/run.md), I sent queries 3, 5 and 6 nine times each, and all 27 conversations ended in the right way. In [Step 20](../20-caching/new-cases.md), query 1 got a new answer six times, and each one was right. From Step 25 on, all six run as test cases, several times each, and a second model judges the answers.
