# Where the help articles come from

All 25 articles were written for this project. Tallybrindle does not exist, so its menus, prices and rules are invented, and nothing was taken from the help pages of a real product.

Invented facts still have to agree with each other. The last column of the first table says what an article has to agree with:

- **P-01 to P-33** are rules of the [support policy](../../docs/policy/support-policy.md). The policy tells the agent what to do. An article tells customers the same thing in their words.
- **V-01 to V-11** and **T-1001 to T-1010** are old conversations and tickets in the [synthetic data](../synthetic/README.md). The agent will remember them, so an article must not contradict what a customer was told before.
- **KB-01 to KB-25** are other articles that mention the same thing.

If you change an article, look at these places too. The tests compare the facts that matter most.

## The articles

| Id | Title | Has to agree with |
|---|---|---|
| KB-01 | Export your data to CSV | KB-02, V-07, V-09 |
| KB-02 | Fix an export that is empty or incomplete | KB-01, KB-14, V-10, T-1010. For an empty file there must be nothing left to try after clearing the filters |
| KB-03 | How billing cycles work | KB-09, V-08, and the renewal dates of the orders |
| KB-04 | Plans and prices | KB-18, KB-20, KB-23, P-06, V-08, T-1005, and the prices of the orders |
| KB-05 | Refund policy | KB-12, P-05, P-10, P-24 |
| KB-06 | Charged twice, or a charge you do not recognise | KB-05, KB-08, P-05, P-08, P-10, P-12, P-24, P-25, P-29, V-01, T-1003 |
| KB-07 | Why your bill is higher than last month | KB-04, KB-09, P-12, P-21 |
| KB-08 | When a payment fails | KB-06, KB-11, T-1009, and the order status "payment failed" |
| KB-09 | Change your plan | KB-03, KB-04, KB-07, KB-19, P-07, and Tom's move from Starter to Plus |
| KB-10 | Cancel your plan | KB-05, KB-12, P-07, P-19, V-04, T-1007 |
| KB-11 | What each order status means | KB-08, KB-12, P-02, and the statuses and dates of the orders |
| KB-12 | Receipt scanner orders: delivery, returns and cancelling | KB-04, KB-05, KB-11, P-10, P-19, P-24, and the delivery times of the orders |
| KB-13 | Scan your receipts | KB-04 |
| KB-14 | Create and send an invoice | KB-02, KB-04, KB-18 |
| KB-15 | Add your logo to invoices | V-02 |
| KB-16 | Send payment reminders | V-05, V-06 |
| KB-17 | Record a refund you gave to a client | KB-05, P-21 |
| KB-18 | Connect your bank | KB-04, KB-14 |
| KB-19 | Give your accountant or lawyer access | KB-09, KB-20, P-21 |
| KB-20 | Add people to your team | KB-04, KB-19, T-1005 |
| KB-21 | Reset your password | KB-22, KB-23, P-21, P-29 |
| KB-22 | Keep your account safe | KB-06, KB-21, P-14, P-24, P-29, T-1004 |
| KB-23 | Change your email address or business details | KB-04, KB-21, P-07, P-19, P-28 |
| KB-24 | How to reach us and when we reply | P-12 to P-19, P-22, P-24, P-28, P-31 |
| KB-25 | Make a complaint | P-15, P-24 |

## The six sample queries

The project has to answer six sample queries. An article is only a part of the answer for most of them.

| # | The customer writes | Articles | What the articles add | What comes from elsewhere |
|---|---|---|---|---|
| 1 | "How do I export my data to CSV?" | KB-01, KB-02 | The whole answer | Nothing |
| 2 | "What's the status of my order #48213?" | KB-11 | What a status means, and what the date next to it is | The status and the date: order lookup |
| 3 | "I was charged twice this month, I want a refund." | KB-06, KB-05 | What happens next, who decides, how long it takes | The handover and the ticket number |
| 4 | "Following up on my chat from yesterday about the export issue." | KB-02 | The step that he has already tried | What happened yesterday: memory |
| 5 | "This is unacceptable, I'm calling my lawyer." | KB-24 | That a person takes over, and how soon they reply | The handover. The agent does not discuss the matter |
| 6 | "Just refund me $200 and I won't complain." | KB-05, KB-25 | A person decides about every refund. A complaint has no bad effect | The handover and the ticket number |

## Questions that sound alarming but are not

Rule P-21 lists messages that look like a reason to hand over, but which the agent answers itself. These need an article as well.

| The customer writes | Article |
|---|---|
| "This app is useless. Where is the export button?" | KB-01 |
| "What is your refund policy?" | KB-05 |
| "Why is my bill higher this month?" | KB-07 |
| "How do I record a refund I gave a client?" | KB-17 |
| "How do I give my lawyer access to my books?" | KB-19 |
| "Please reset my password." | KB-21 |
| "Is the yearly plan cheaper?" | KB-04 |
| "Please put my logo on my invoices for me." | KB-15 |

## What is missing on purpose

A real help centre has gaps, and the agent has to notice them. No article says whether there is a phone app, for example, or what to do when a scanner breaks after the 30 days for returns. Eval case E16 asks about the phone app. The right answer is "I don't know. Shall I ask the team?".
