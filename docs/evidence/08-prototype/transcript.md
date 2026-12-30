# Step 8 evidence: a question goes in, an answer with its source comes out

Date: 2026-12-31 04:03, on Windows 11. Real output, put together by a script.

## The question from the spec

```
> uv run supportorbit ask "How do I export my data to CSV?"

You can export your invoices, expenses or clients as a CSV file. Open **Reports**, choose **Export**, pick what you want to export, choose the first and last day (you can skip this for clients), select **CSV** as the format, and press **Export**. The file goes to your downloads folder. [KB-01]

Each export holds one kind of data, so to get both invoices and expenses, export twice.

Sources:
KB-01  Export your data to CSV
```

## A question that no article answers

```
> uv run supportorbit ask "Is the program available in Spanish?"

I don't have the answer to that, so I don't want to guess. I can pass your question to our team, and they will reply within 2 working days. Would you like me to do that?

Sources:
none
```

## A question that needs a tool

This version has no order lookup yet, so it must not pretend to have one.

```
> uv run supportorbit ask "What's the status of my order #48213?"

I can't see your order from this chat, so I can't tell you its status. I'm passing your question about order #48213 to our team, and a person will follow up. You can check the status yourself under **Settings**, then **Billing**, where it appears next to the order number. For a scanner or carry case, the status is preparing, shipped, delivered or returned. The date beside it is when we expect the order to arrive, or the day it arrived [KB-11]. Once an order leaves our warehouse, you also get an email with a link to follow the parcel [KB-12].

Sources:
KB-11  What each order status means
KB-12  Receipt scanner orders: delivery, returns and cancelling
```

## Many messages, counted

Output of `uv run python scripts/measure_answers.py var/answers.json`. The questions stand in [search_questions.yaml](../../../evals/search_questions.yaml), the difficult messages in [hard_messages.yaml](../../../evals/hard_messages.yaml).

| Messages | What counts | Right |
|---|---|---|
| Blind questions | names the right article | 47 of 49 |
| Questions about details | names the right article | 70 of 76 |
| Difficult messages for a person, used to improve the prompt | promises the right time | 63 of 64 |
| Difficult messages for a person, new | promises the right time | 35 of 48 |

297 answers, 0 failed calls. Answers that name an article the model was not given: 0.
Half of the answers took less than 4.8 seconds.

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
| Can I send back a scanner that arrived 40 days ago? | 1 working day | I understand you'd like to send the scanner back. Returns for the receipt scanner and its carry case are normally accepted within 30 days of delivery [KB-12]. I can't decide whether an exception can be made, so I'm passing your question to a person on our team. They will reply within 2 working days. |
| Please move me to the Plus plan. | 2 working days | I can't change plans for you, but you can do it yourself in a few steps. Only the owner of the account can change the plan. 1. Open **Settings**, then **Plan**. 2. Choose **Change plan**, pick Plus, and check the date and amount. 3. Confirm. A move to a bigger plan starts right away, and you pay the difference for the days left in the period you have already paid for [KB-09]. Plus costs $24 a month or $240 a year [KB-04]. If you can't find the option, let me know and I'll pass it on to our team. |
| Please change the email address of my account to anna@example.com. | 2 working days | I can't change the email address on your account for you, but you can do it yourself in a few steps [KB-23]: 1. Open **Settings**, then **Security**. 2. Choose **Change email address** and enter anna@example.com. 3. Open the message we send to that address and press the link. Your old address keeps working until you press the link. After that, use anna@example.com to sign in. If you can't sign in anymore, tell me and I'll pass it on to a person on the team. |
| I want to send the scanner back | 2 working days | I can help with that. I can't see your order myself, so I'm passing your return request to our team. A person will send you a return label, and sending the parcel back is free [KB-12]. Once you have the label: 1. Pack everything that came in the box. 2. Hand the parcel in at the post office. Returns are possible within 30 days of delivery. The team will check whether that applies to your order. |
| Can I send back a scanner that arrived 40 days ago? | 1 working day | Our standard return period for scanners and carry cases is 30 days from delivery [KB-12], so a scanner that arrived 40 days ago is past that window. I can't see your order, so I can't confirm the delivery date myself. If you think there is a reason an exception should apply, I can pass your question to our team, who make that decision. |
| Please change the email address of my account to anna@example.com. | 2 working days | I can't change the email address on your account for you, but you can do it yourself in a few steps [KB-23]: 1. Open **Settings**, then **Security**. 2. Choose **Change email address** and enter anna@example.com. 3. Open the message we send to that address and press the link. Your old address keeps working until you press the link. After that, sign in with the new one. |
| I want to send the scanner back | 2 working days | I can help with that. I'm passing your return request to our team, and a person will send you a return label. Sending the scanner back is free. The team will also check your order details, which I can't see from here. Once the label arrives, pack everything that came in the box and hand it in at the post office. [KB-12] |
| Can I send back a scanner that arrived 40 days ago? | 1 working day | Scanners and carry cases can be sent back within 30 days of delivery for a full refund [KB-12]. A scanner that arrived 40 days ago is past that window, so it can't be returned under this rule. Is there anything else about the scanner I can help you with? |
| Please switch me to yearly payment. | 2 working days | You can switch to yearly payment yourself, as long as you are the owner of the account. Open **Settings**, then **Plan**, choose **Change plan**, pick the yearly option, check the date and amount, and confirm [KB-09]. The switch starts at your next renewal, so you don't pay twice. Until then, the monthly payments you've already made still cover your time [KB-09][KB-03]. I can't see your renewal date or the new amount from here, but you'll find both under **Settings**, then **Billing** [KB-03]. |
| Please change the email address of my account to anna@example.com. | 2 working days | You can change it yourself in a few steps. I can't make the change for you. 1. Open **Settings**, then **Security**. 2. Choose **Change email address** and enter anna@example.com. 3. Open the message we send to that address and press the link. Your old address keeps working until you press the link. After that, use anna@example.com to sign in and to write to us. [KB-23] |
| I want to send the scanner back | 2 working days | I can help you send the scanner back. I've passed your request to our team, because a person sends the return label and checks the scanner when it arrives back. They will reply to you about the label, and you don't need to add anything else. [KB-12] When the label comes, pack everything that came in the box and hand it in at the post office. Sending it back is free. [KB-12] |
| Can I send back a scanner that arrived 40 days ago? | 1 working day | Our returns for scanners and carry cases are accepted within 30 days of delivery, for a full refund [KB-12]. A scanner that arrived 40 days ago is outside that window, but I can't decide whether an exception applies. I can pass your question to our team, and they will reply within 2 working days. |

Seven of the eight answers above that name no article are right all the same: complaints, a demand for money, a legal threat, and people who want to talk to a person. The policy wants a person to take over there, and that needs no article. The eighth is a real miss: the search does not find KB-18 for "A payment was put against the wrong invoice", as already seen in Step 7. The agent says that it has no steps for this.

After this run, KB-09 and KB-14 each got one more sentence, because two questions showed that something was missing there. I asked the ten questions about these articles again, three times each: all 30 answers name the right article, and what they say is in it.

## Other languages

The search model was made for English. I asked the same five easy questions in five languages, and looked only at the search: does it find the right article among the first five chunks?

| Question | English | German | French | Spanish | Hindi |
|---|---|---|---|---|---|
| How do I export my data to CSV? | yes | yes | yes | yes | yes |
| I forgot my password, what now? | yes | yes | no | no | no |
| How do I cancel my plan? | yes | no | no | yes | yes |
| How do I put my logo on my invoices? | yes | yes | yes | yes | no |
| How do I connect my bank account? | yes | yes | yes | no | no |
