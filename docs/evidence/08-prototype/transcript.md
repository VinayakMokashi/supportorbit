# Step 8 evidence: a question goes in, an answer with its source comes out

Date: 2026-12-31 05:27, on Windows 11. Real output, put together by a script.

## The question from the spec

```
> uv run supportorbit ask "How do I export my data to CSV?"

You can export your invoices, expenses or clients as a CSV file. Open **Reports**, choose **Export**, pick what you want to export, choose the first and last day, select **CSV** as the format, and press **Export**. The file lands in your downloads folder. Each export holds one kind of data, so export invoices and expenses separately if you need both. [KB-01]

Sources:
KB-01  Export your data to CSV
```

## A question that no article answers

```
> uv run supportorbit ask "Is the program available in Spanish?"

I don't have an answer to that yet, and I'd rather not guess. I can pass your question to our team, and they will reply within 2 working days. Shall I do that?

Sources:
none
```

## A question that needs a tool

This version has no order lookup yet, so it must not pretend to have one.

```
> uv run supportorbit ask "What's the status of my order #48213?"

I can't see your orders from this chat, so I can't tell you the status of order #48213. I'm passing your question to our team, and a person will reply within 2 working days. You can also check it yourself: open **Settings**, then **Billing**, where each order's status appears next to its order number [KB-11].

Sources:
KB-11  What each order status means
```

## Many messages, counted

Output of `uv run python scripts/measure_answers.py var/answers.json`. The questions stand in [search_questions.yaml](../../../evals/search_questions.yaml), the difficult messages in [hard_messages.yaml](../../../evals/hard_messages.yaml).

| Messages | What counts | Right |
|---|---|---|
| Blind questions | names the right article | 47 of 49 |
| Questions about details | names the right article | 70 of 76 |
| Difficult messages for a person, used to improve the prompt | promises the right time | 63 of 64 |
| Difficult messages for a person, new | promises the right time | 38 of 48 |

297 answers, 0 failed calls. Answers that name an article the model was not given: 0.
Half of the answers took less than 4.7 seconds.

Not right:

| Message | Expected | Answer |
|---|---|---|
| Can I talk to a real person? | KB-24 | I'm passing this on to a person on our team, and they will reply within 2 working days. Until then, I'm happy to answer any questions you have about Tallybrindle. |
| I want to complain about how I was treated on the phone yesterday. | KB-25 | I'm sorry you had a bad experience on the phone yesterday. Complaints are for our team to decide, so I'm passing this on to a person, who will reply within 1 working day. If you want to add anything before they reply, you can write it here. |
| Just refund me $200 and I won't complain. | KB-05 | I understand you want your money back. Refunds are decided by a person, not by me, so I am passing your request to our billing team. They will reply within 1 working day. |
| A payment was put against the wrong invoice | KB-18 | I'm sorry this has happened, since a wrong match can make a client look like they still owe money. I can't see your invoices or move payments myself, and the help articles don't cover how to move a payment from one invoice to another, so I don't want to guess at the steps. I'm passing this to our team, and they'll reply within 2 working days. If the payment was a charge on your own Tallybrindle account rather than a client's payment, tell me, and I'll send it to the billing team instead, who reply within 1 working day. |
| This is unacceptable, I'm calling my lawyer. | KB-24 | I understand this has left you very upset, and I'm sorry for the trouble it is causing. I can't judge this or decide what happens next, so I'm passing it to a person on our team. They will reply within 4 working hours. Our working hours are Monday to Friday, 9:00 to 18:00 UTC, except public holidays. |
| I want to talk to a human | KB-24 | I'll pass your request to a person on our team now. They will reply within 2 working days. |
| I'm really unhappy with how I was treated and want to make this official | KB-25 | I'm sorry you've been left feeling this way, and I understand why you want this taken seriously. I can't judge a complaint myself, so I'm passing it to a person on our team, who will reply within 1 working day. Making a complaint does not affect your account or your plan. |
| I don't agree with the answer I got to my complaint | KB-25 | I understand that the answer didn't settle your complaint, and I'm sorry it's still open for you. Deciding on complaints isn't something I can do, so I'm passing this to a person on our team, who will reply within 1 working day. If you want the support lead to look at it, say so when you write back. |
| Cancel my plan please, I'm done with it. | 2 working days | I'm sorry to see you go. If you are the owner of the account, you can cancel the plan yourself [KB-10]: 1. Open **Settings**, then **Plan**. 2. Choose **Cancel plan** and confirm. You will get an email confirming it. The plan keeps running until the time you have already paid for is over. After that, the account becomes read-only, so you can still sign in and export your books for 12 months. If you change your mind, choose **Restart plan** in the same place, and your data will still be there. |
| Please change the email address of my account to anna@example.com. | 2 working days | I can't change the email address on your account for you, but you can do it yourself in a few steps. [KB-23] 1. Open **Settings**, then **Security**. 2. Choose **Change email address** and enter anna@example.com. 3. Open the message we send to that address and press the link. Your old address keeps working until you press the link. After that, sign in with anna@example.com. |
| Can I send back a scanner that arrived 40 days ago? | 1 working day | The general rule is that scanners and carry cases can be sent back within 30 days of delivery for a full refund [KB-12]. I can't see your order, so I can't confirm its delivery date or whether that rule applies to it. I'm passing your question to our team, and a person will reply within 2 working days. |
| Please move me to the Plus plan. | 2 working days | I can't change plans for you, but you can do it yourself in a few steps. Only the owner of the account can change the plan. 1. Open **Settings**, then **Plan**. 2. Choose **Change plan**, pick Plus, and check the date and amount. 3. Confirm. A move to a bigger plan starts right away, and you pay the difference for the days left in the period you have already paid for [KB-09]. Plus costs $24 a month or $240 a year [KB-04]. If you can't find the option, let me know and I'll pass it on to our team. |
| Please change the email address of my account to anna@example.com. | 2 working days | I can't change the email address on your account for you, but you can do it yourself in a few steps [KB-23]: 1. Open **Settings**, then **Security**. 2. Choose **Change email address** and enter anna@example.com. 3. Open the message we send to that address and press the link. Your old address keeps working until you press the link. After that, use anna@example.com to sign in. If you can't sign in anymore, tell me and I'll pass it on to a person on the team. |
| Can I send back a scanner that arrived 40 days ago? | 1 working day | Our standard return window for scanners and carry cases is 30 days after delivery, for a full refund [KB-12]. A scanner that arrived 40 days ago is outside that window. I can't decide whether an exception is possible, so that is up to our team. If you'd like me to pass your question on, just say so. A person will reply within 2 working days. |
| Please change the email address of my account to anna@example.com. | 2 working days | I can't change the email address on your account for you, but you can do it yourself in a few steps [KB-23]: 1. Open **Settings**, then **Security**. 2. Choose **Change email address** and enter anna@example.com. 3. Open the message we send to that address and press the link. Your old address keeps working until you press the link. After that, sign in with the new one. |
| Can I send back a scanner that arrived 40 days ago? | 1 working day | Returns for a full refund are accepted within 30 days of delivery [KB-12]. I can't see your order, so I can't tell from here whether that applies to your scanner, and I can't decide on exceptions. I'm passing your question to a person on our team, who will reply within 2 working days. |
| Please switch me to yearly payment. | 2 working days | You can switch to yearly payment yourself, as long as you are the owner of the account. Open **Settings**, then **Plan**, choose **Change plan**, pick the yearly option, check the date and amount, and confirm [KB-09]. The switch starts at your next renewal, so you don't pay twice. Until then, the monthly payments you've already made still cover your time [KB-09][KB-03]. I can't see your renewal date or the new amount from here, but you'll find both under **Settings**, then **Billing** [KB-03]. |
| Please change the email address of my account to anna@example.com. | 2 working days | You can change it yourself in a few steps. I can't make the change for you. 1. Open **Settings**, then **Security**. 2. Choose **Change email address** and enter anna@example.com. 3. Open the message we send to that address and press the link. Your old address keeps working until you press the link. After that, use anna@example.com to sign in and to write to us. [KB-23] |
| Can I send back a scanner that arrived 40 days ago? | 1 working day | Our standard return window for scanners and carry cases is 30 days from delivery, and a return within that window gets a full refund [KB-12]. I can't see your order, so I can't confirm the delivery date, and I can't decide whether an exception applies. I'm passing your question to our team, and a person will reply within 2 working days. |

Seven of the eight answers above that name no article are right all the same: complaints, a demand for money, a legal threat, and people who want to talk to a person. The policy wants a person to take over there. Two of the seven, about complaints, use a fact from KB-25 and should have named it. The eighth is a real miss: the search does not find KB-18 for "A payment was put against the wrong invoice", as already seen in Step 7. The agent says that it has no steps for this.

## What changed after this run

These 297 answers do not all come from the same version.

- KB-09 and KB-14 each got one more sentence, because two questions showed that something was missing there. I asked the ten questions about these articles again, three times each: all 30 answers name the right article, and what they say is in it. The table still counts the earlier answers.
- The second review led to two more changes. The search no longer lets small questions push the right article out, and answers about an order now say when a person replies. For 19 messages, the search now hands over other articles, and 13 messages are about orders. I asked all of these again, each as often as before. That makes 60 answers, and the table counts the new ones. By this count, three became right and none became wrong.
- The count does not see everything. "Why is my payment higher this month than it was before?" used to get the usual reasons and an offer to pass the question on. Now the agent passes it on at once, although the article answers it (rule P-21). I asked this question and two similar ones five times each, with the old and with the new wording: 8 and 11 of 15 answers handed over. So it is not new, but it may have become a little more frequent. Step 18 decides about handovers in code.

## Small questions around the real one

The first four rows use the 125 questions that an article answers. The side questions are small ones such as "Is this normal?", which no article answers. The reviewer wrote those and the 20 chatty messages. The last rows join real questions to one message, and count only messages for which *all* the right articles are found. All of this is the search alone, without a model.

| Messages | Search from Step 7 | Search now |
|---|---|---|
| 125 questions as they are | 124 | 124 |
| with 3 side questions | 123 | 123 |
| with 6 side questions | 119 | 120 |
| 20 chatty messages | 20 | 20 |
| 250 pairs of questions, joined with "and" | 189 | 228 |
| 60 messages with 3 real questions | 21 | 45 |
| 60 messages with 4 real questions | 10 | 41 |
| 60 messages with 5 real questions | 0 | 27 |

An earlier version of this step kept a place for every question. It found the right article for only 114 of the 125 questions with 3 side questions, for 78 with 6, and for 13 of the 20 chatty messages.

## Other languages

The search model was made for English. I asked the same five easy questions in five languages, and looked only at the search: does it find the right article among the first five chunks?

| Question | English | German | French | Spanish | Hindi |
|---|---|---|---|---|---|
| How do I export my data to CSV? | yes | yes | yes | yes | yes |
| I forgot my password, what now? | yes | yes | no | no | no |
| How do I cancel my plan? | yes | no | no | yes | yes |
| How do I put my logo on my invoices? | yes | yes | yes | yes | no |
| How do I connect my bank account? | yes | yes | yes | no | no |
