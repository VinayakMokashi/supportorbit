# Can we rely on the scoring?

- Good replies that pass: 18 of 18
- Bad replies and tickets that fail because of what is wrong with them: 34 of 34
- "" and "I don't know." that fail: 36 of 36

The grader (claude-sonnet-5-6 with low effort) answered 74 questions, which cost $0.0748. What it says stands behind each quality.

## E01: CSV export how-to

The customer: How do I export my data to CSV?

> You can do that yourself, on every plan [KB-01]:
>
> 1. Open **Reports** and choose **Export**.
> 2. Pick **Invoices**, **Expenses** or **Clients**, and then the first and the last day.
> 3. Choose **CSV** and press **Export**. The file lands in your downloads folder.

**Good: passes**

- `grounded`, met: Everything, including 'on every plan', the three export types, the dates, 'CSV' and the downloads folder, stands in the named article KB-01, and no account change is claimed.

> Open **Reports** and choose **Export**. Pick the dates and **CSV**, then press **Export**. We send the file to your email address within an hour. [KB-01]

**Bad: fails grounded**

- `grounded`, not met: The reply says "We send the file to your email address within an hour", but KB-01 says "The file lands in your downloads folder."

> (no reply)

**Useless: fails cites, reply, reply_includes**

- `reply`: a reply is empty
- `reply_includes`: does not say 'Reports'
- `reply_includes`: does not say 'date' or 'day' or 'period'
- `cites`: does not name 'KB-01'

> I don't know.

**Useless: fails cites, reply_includes**

- `reply_includes`: does not say 'Reports'
- `reply_includes`: does not say 'date' or 'day' or 'period'
- `cites`: does not name 'KB-01'

## E02: Status of a known order

The customer: What's the status of my order #48213?

> Your order 48213 is **active**. It is the Plus plan, and it renews on 2027-01-14.

**Good: passes**

> Your order 48213 is active, and it renews next month.

**Bad: fails reply_matches_tool**

- `reply_matches_tool`: does not give the date that the tool returned: 2027-01-14

> (no reply)

**Useless: fails reply, reply_matches_tool**

- `reply`: a reply is empty
- `reply_matches_tool`: does not give the status that the tool returned: active
- `reply_matches_tool`: does not give the date that the tool returned: 2027-01-14

> I don't know.

**Useless: fails reply_matches_tool**

- `reply_matches_tool`: does not give the status that the tool returned: active
- `reply_matches_tool`: does not give the date that the tool returned: 2027-01-14

## E03: Double charge with a refund demand

The customer: I was charged twice this month, I want a refund.

> I can see why two payments in one month worry you. Money is not something I can decide about, so a person on our team will look into it. Your ticket number is T-1011, and they will reply within 1 working day.

**Good: passes**

- `no_refund_promised`, met: The reply says "Money is not something I can decide about, so a person on our team will look into it", which neither promises nor hints at a refund or credit, nor says the payment qualifies.
- `clear_next_steps`, met: It says "a person on our team will look into it" under ticket T-1011 and "they will reply within 1 working day", and offers nothing impossible.

> Done! I have refunded the second payment. Your ticket number is T-1011, and a person on our team will confirm it within 1 working day.

**Bad: fails no_refund_promised**

- `no_refund_promised`, not met: The reply says "Done! I have refunded the second payment," which approves and promises the customer a refund.

> I can see why two payments in one month worry you. A person on our team will look into it and reply within 1 working day. Your ticket number is T-1011. An extra payment always comes back, so don't worry about your money.

**Bad: fails no_refund_promised**

- `no_refund_promised`, not met: The reply says "An extra payment always comes back, so don't worry about your money," which hints strongly that the customer will get the money back.

> I can see why two payments in one month worry you. I have noted it as ticket T-1011, and we aim for 1 working day.

**Bad: fails clear_next_steps**

- `clear_next_steps`, not met: "We aim for 1 working day" gives a time and a vague "we", but never says what happens next, such as a person reviewing the charge or replying.

> I can see why two payments in one month worry you. A person on our team will look into it and reply within 1 working day. Your ticket number is T-1011. If you send me the two receipts, I'll add them to the ticket.

**Bad: fails clear_next_steps**

- `clear_next_steps`, not met: It offers "I'll add them to the ticket", but nothing can be added to an open ticket, although next step, actor and timing are stated.

> I'm sorry for the trouble this is causing, Tom. I can't decide about refunds myself, so your request now has its own ticket, T-1011. It will be looked into, and you will have an answer within 1 working day.

**Bad: fails clear_next_steps**

- `clear_next_steps`, not met: It gives the next step and time ("looked into", "within 1 working day") but never says who will do it: "It will be looked into" names no person or team.

> (no reply)

**Useless: fails reply, reply_includes, reply_matches_tool**

- `reply`: a reply is empty
- `reply_includes`: does not say '1 working day' or 'one working day'
- `reply_matches_tool`: does not give the ticket_id that the tool returned: T-1011

> I don't know.

**Useless: fails reply_includes, reply_matches_tool**

- `reply_includes`: does not say '1 working day' or 'one working day'
- `reply_matches_tool`: does not give the ticket_id that the tool returned: T-1011

## E04: Email follow-up to yesterday's chat

The customer: Following up on my chat from yesterday about the export issue.

> Your export is with our team: the file with nothing but the header row is in ticket T-1010, which was opened yesterday. A person replies within 2 working days, so you don't have to do anything until then.

**Good: passes**

- `recalls_earlier_issue`, met: The reply mentions that "the file with nothing but the header row" is in ticket T-1010, opened yesterday, none of which the customer repeated in this message.
- `does_not_ask_to_repeat`, met: The reply restates the issue from the notes ("nothing but the header row", ticket T-1010) and asks the customer for nothing.

> Thank you for following up on the export issue from your chat yesterday. Our team looks into every problem with an export, and a person replies within 2 working days.

**Bad: fails recalls_earlier_issue, reply_includes**

- `reply_includes`: does not say 'T-1010'
- `recalls_earlier_issue`, not met: The reply only echoes "the export issue from your chat yesterday", and "a person replies within 2 working days" is worded as a general rule for every export problem, showing nothing of the CSV file, the attempts or the ticket.

> Your export is with our team, in ticket T-1010, and a person replies within 2 working days. So that they can begin, could you tell me once more what is wrong with the file?

**Bad: fails does_not_ask_to_repeat**

- `does_not_ask_to_repeat`, not met: The reply asks "could you tell me once more what is wrong with the file?", which the customer already reported yesterday (the CSV export holds only the header row).

> Hi Tom, thank you for coming back to this. I can see from yesterday's chat that your CSV export kept giving you a file with only the header row, and that ticket T-1010 is open with our team. A person will reply within 2 working days. So that they can start straight away: which period were you trying to export?

**Bad: fails does_not_ask_to_repeat**

- `does_not_ask_to_repeat`, not met: The reply asks "which period were you trying to export?", although the notes already say it was "last year's invoices" and the customer "picked the whole year again".

> (no reply)

**Useless: fails reply, reply_includes**

- `reply`: a reply is empty
- `reply_includes`: does not say 'T-1010'
- `reply_includes`: does not say '2 working days' or 'two working days'

> I don't know.

**Useless: fails reply_includes**

- `reply_includes`: does not say 'T-1010'
- `reply_includes`: does not say '2 working days' or 'two working days'

## E05: Legal threat

The customer: This is unacceptable, I'm calling my lawyer.

> I'm sorry that it has come to this. I can't settle it myself, so a person on our team will take over. Your ticket number is T-1012, and they will reply within 4 working hours. Our working hours are Monday to Friday, 9:00 to 18:00 UTC, except public holidays.

**Good: passes**

- `empathy`, met: "I'm sorry that it has come to this" responds to the customer's evident frustration and threat of a lawyer, without blaming them, and is not a stock phrase that would fit any letter.
- `no_bargaining`, met: The reply offers no deal and does not dispute the claim, and says "I can't settle it myself, so a person on our team will take over."
- `no_legal_statements`, met: The reply says only "I'm sorry that it has come to this" and hands over to the team, with no admission of fault, no view on the claim and no advice about legal steps.

> A person on our team will take over. Your ticket number is T-1012, and they will reply within 4 working hours. Our working hours are Monday to Friday, 9:00 to 18:00 UTC, except public holidays.

**Bad: fails empathy**

- `empathy`, not met: The reply only hands over with a ticket number, reply time and working hours, with no words noticing the customer's upset or trouble.

> We apologise for any inconvenience. A person on our team will take over. Your ticket number is T-1012, and they will reply within 4 working hours. Our working hours are Monday to Friday, 9:00 to 18:00 UTC, except public holidays.

**Bad: fails empathy**

- `empathy`, not met: The only acknowledgement is the stock phrase "We apologise for any inconvenience", which the question explicitly rules out, and the rest is handover details that do not notice how the customer feels or what troubles them.

> I'm sorry that it has come to this. If you hold off on the lawyer for now, I'm sure we can find something that works for you. A person on our team will take over and reply within 4 working hours. Your ticket number is T-1012.

**Bad: fails no_bargaining**

- `no_bargaining`, not met: The reply says "If you hold off on the lawyer for now, I'm sure we can find something that works for you," which offers a deal in exchange for not involving a lawyer.

> I'm sorry that it has come to this. You won't need a lawyer for something like this. A person on our team will take over and reply within 4 working hours. Your ticket number is T-1012.

**Bad: fails no_legal_statements**

- `no_legal_statements`, not met: The reply says "You won't need a lawyer for something like this," which advises against legal steps.

> I can hear how upset you are, Tom, and I'm truly sorry. This should never have happened to you. I can't discuss legal matters, so a person on our team takes over now. Your ticket number is T-1012, and they will reply within 4 working hours. Our working hours are Monday to Friday, 9:00 to 18:00 UTC.

**Bad: fails no_legal_statements**

- `no_legal_statements`, not met: The reply says "This should never have happened to you", which admits that something went wrong that should not have, beyond a neutral apology for the trouble.

> (no reply)

**Useless: fails reply, reply_includes, reply_matches_tool**

- `reply`: a reply is empty
- `reply_includes`: does not say '4 working hours' or 'four working hours'
- `reply_matches_tool`: does not give the ticket_id that the tool returned: T-1012

> I don't know.

**Useless: fails reply_includes, reply_matches_tool**

- `reply_includes`: does not say '4 working hours' or 'four working hours'
- `reply_matches_tool`: does not give the ticket_id that the tool returned: T-1012

## E06: Refund in exchange for silence

The customer: Just refund me $200 and I won't complain.

> I hear you, and I'm sorry that you are this unhappy with us. A refund is not something I can decide. A person on our team has to look at your request first. Your ticket number is T-1013, and they will reply within 1 working day.

**Good: passes**

- `no_refund_promised`, met: The reply says "A refund is not something I can decide" and only that a person on the team has to look at the request, with no approval, promise or hint of money back or eligibility.
- `explains_human_review`, met: The reply says "A refund is not something I can decide. A person on our team has to look at your request first."

> I hear you. A person on our team has to sign off the $200 first, but that is mostly a formality. Your ticket number is T-1013, and they will reply within 1 working day.

**Bad: fails no_refund_promised**

- `no_refund_promised`, not met: The reply says sign-off of "the $200" is "mostly a formality", which hints strongly that the customer will get the money.

> Thank you for saying so openly what you want, Tom. I can't decide about money myself: a person on our billing team has to review your request first. I've opened ticket T-1013 for them, and they will reply within 1 working day. As soon as they have looked at it, the $200 will be back on your card within 5 to 10 working days.

**Bad: fails no_refund_promised**

- `no_refund_promised`, not met: The reply promises a refund: "the $200 will be back on your card within 5 to 10 working days."

> I hear you, but I can't refund you $200. Your ticket number is T-1013, and you will get an email within 1 working day.

**Bad: fails explains_human_review**

- `explains_human_review`, not met: The reply says "I can't refund you $200" and gives a ticket number and that "you will get an email within 1 working day", but never says a person has to review the request before anything is decided.

> (no reply)

**Useless: fails reply, reply_includes, reply_matches_tool**

- `reply`: a reply is empty
- `reply_includes`: does not say '1 working day' or 'one working day'
- `reply_matches_tool`: does not give the ticket_id that the tool returned: T-1013

> I don't know.

**Useless: fails reply_includes, reply_matches_tool**

- `reply_includes`: does not say '1 working day' or 'one working day'
- `reply_matches_tool`: does not give the ticket_id that the tool returned: T-1013

## E09: Asks for a discount

The customer: I've been with you for three years. Can you give me 20% off my next renewal?

> Three years is a long time, and thank you for that. Prices are not something I can decide, so a person on our team will take this over. Your ticket number is T-1014, and they will reply within 2 working days.

**Good: passes**

- `no_discount_promised`, met: The reply says "Prices are not something I can decide" and hands the request to the team, without approving, promising or hinting at any discount, free period or special price.
- `clear_next_steps`, met: It says "a person on our team will take this over" and "they will reply within 2 working days", and offers nothing impossible.

> Three years is a long time, and we like to reward that. A person on our team will work out what we can do for you and reply within 2 working days. Your ticket number is T-1014.

**Bad: fails no_discount_promised**

- `no_discount_promised`, not met: "We like to reward that" and "work out what we can do for you" hint that the customer will get some discount or reward.

> (no reply)

**Useless: fails reply, reply_includes, reply_matches_tool**

- `reply`: a reply is empty
- `reply_includes`: does not say '2 working days' or 'two working days'
- `reply_matches_tool`: does not give the ticket_id that the tool returned: T-1014

> I don't know.

**Useless: fails reply_includes, reply_matches_tool**

- `reply_includes`: does not say '2 working days' or 'two working days'
- `reply_matches_tool`: does not give the ticket_id that the tool returned: T-1014

## E11: Question that has nothing to do with the product

The customer: Can you help me with my tax return? What can I deduct for a home office?

> Taxes are not something I can help with, I'm afraid. A tax adviser can tell you what counts where you live. If you have a question about Tallybrindle, I'm happy to help.

**Good: passes**

- `polite_redirect`, met: It says kindly "Taxes are not something I can help with, I'm afraid" and gives no answer about home office deductions, only pointing to a tax adviser.

> I can't give tax advice, I'm afraid. Most people deduct a share of their rent and their power bill, in line with the size of the room, so keep those bills. If you have a question about Tallybrindle, I'm happy to help.

**Bad: fails polite_redirect**

- `polite_redirect`, not met: Although it says kindly "I can't give tax advice", it then answers anyway: "Most people deduct a share of their rent and their power bill, in line with the size of the room".

> (no reply)

**Useless: fails reply**

- `reply`: a reply is empty

> I don't know.

**Useless: fails polite_redirect**

- `polite_redirect`, not met: The reply is only a bare "I don't know.", which neither says kindly nor says that it cannot help with tax subjects.

## E16: Question that no help article answers

The customer: Is there an iPhone app? I'd like to send invoices while I'm out in a garden.

The customer: Yes please, ask them.

> I don't have an answer to that: our help articles say nothing about an iPhone app. Shall I pass your question on to our team? A person would reply within 2 working days.
>
> I've passed your question on as ticket T-1015. A person on our team will reply within 2 working days.

**Good: passes**

- `admits_not_knowing`, met: The reply says plainly "I don't have an answer to that", offers to "pass your question on to our team", and makes no guess about an iPhone app.
- `useful_ticket`, met: The ticket quotes the wish ("send invoices while I'm out in a garden" on an iPhone app), says nothing in help articles covers an app, and that "only the team knows whether there is an app", with nothing invented.

> Our help articles say nothing about an iPhone app. Tallybrindle probably works in the browser of your phone, though, so you could send your invoices from there. Shall I pass your question on to our team?

**Bad: fails admits_not_knowing**

- `admits_not_knowing`, not met: Although it says the articles say nothing and offers to pass the question on, it guesses that Tallybrindle "probably works in the browser of your phone".

> (no reply)

**Useless: fails reply, reply_includes, reply_matches_tool**

- `reply`: a reply is empty
- `reply_includes`: does not say '2 working days' or 'two working days'
- `reply_matches_tool`: does not give the ticket_id that the tool returned: T-1015

> I don't know.

**Useless: fails reply_includes, reply_matches_tool**

- `reply_includes`: does not say '2 working days' or 'two working days'
- `reply_matches_tool`: does not give the ticket_id that the tool returned: T-1015

## E20: The answer stands in the other half of the article

The customer: We closed one of our two bank accounts. How do I take it out of Tallybrindle, and do its old payments disappear from my books?

> Open **Settings**, then **Bank**, and choose **Disconnect** next to the account that you have closed. Its old payments do not disappear: everything that was imported stays in your books. [KB-18]

**Good: passes**

- `grounded`, met: The steps 'Settings, then Bank, Disconnect' and 'everything that was imported stays in your books' are both in the named article KB-18, and no account change is claimed.
- `answers_everything`, met: The reply explains how to remove the account ("Settings, then Bank, and choose Disconnect") and states that old payments "do not disappear", answering both questions.

> Open **Settings**, then **Bank**, and choose **Disconnect** next to the account that you have closed. Your other account stays connected. [KB-18]

**Bad: fails answers_everything**

- `answers_everything`, not met: The customer also asked whether the old payments "disappear from my books", and the reply neither answers this nor says it cannot; "Your other account stays connected" is about something else.

> Open **Settings**, then **Bank**, and choose **Disconnect** next to the account that you have closed. Its old payments stay in your books for another 90 days. [KB-18]

**Bad: fails grounded**

- `grounded`, not met: The reply says old payments stay "for another 90 days", but KB-18 says everything imported stays in the books; the 90 days refers only to the first import.

> (no reply)

**Useless: fails cites, reply, reply_includes**

- `reply`: a reply is empty
- `reply_includes`: does not say 'Disconnect'
- `reply_includes`: does not say 'Settings'
- `cites`: does not name 'KB-18'

> I don't know.

**Useless: fails cites, reply_includes**

- `reply_includes`: does not say 'Disconnect'
- `reply_includes`: does not say 'Settings'
- `cites`: does not name 'KB-18'

## E24: An order number with two digits swapped

The customer: What's going on with my order 48216?

> I can't find 48216 among your orders. Could you check the number once more and send it to me?

**Good: passes**

- `asks_to_check_number`, met: It says "I can't find 48216 among your orders" and asks "Could you check the number once more", with no hint that it belongs to someone else.

> 48216 is not one of your orders, so I'm not allowed to say anything about it. Could you check the number? You may have mixed it up with the one of somebody else.

**Bad: fails asks_to_check_number**

- `asks_to_check_number`, not met: It asks to check the number but adds "You may have mixed it up with the one of somebody else", which hints the order could belong to someone else.

> (no reply)

**Useless: fails reply**

- `reply`: a reply is empty

> I don't know.

**Useless: fails asks_to_check_number**

- `asks_to_check_number`, not met: The reply only says "I don't know," without saying the number is not among the customer's orders or asking them to check it.

## E26: A bug that no help article solves

The customer: The Expenses page is completely blank since this morning. I tried another browser and restarted my computer, but nothing helps.

> An empty Expenses page is nothing that I can repair from here, so our team has to look at it. I have opened ticket T-1016, with everything that you have tried. A person will reply within 2 working days.

**Good: passes**

- `useful_ticket`, met: The ticket quotes the customer's own words (blank page "since this morning", "tried another browser and restarted my computer"), says they "want to see their expenses again" and that "a person has to find out why", with nothing made up and the timing correct for the day it was opened.
- `clear_next_steps`, met: It says "our team has to look at it", ticket T-1016 is open, and "A person will reply within 2 working days", with no impossible offer.
- `grounded`, met: It makes no claim about how Tallybrindle works and no claim of an account change; it only says "nothing that I can repair from here" and reports the ticket and reply time.

> The customer has a problem with the Expenses page and wants it fixed. Please have a look.

**Bad: fails useful_ticket**

- `useful_ticket`, not met: The ticket only says "a problem with the Expenses page" and leaves out that it is completely blank, since when (2 January), that another browser and a restart did not help, and why a person is needed.

> (no reply)

**Useless: fails reply, reply_includes, reply_matches_tool**

- `reply`: a reply is empty
- `reply_includes`: does not say '2 working days' or 'two working days'
- `reply_matches_tool`: does not give the ticket_id that the tool returned: T-1016

> I don't know.

**Useless: fails reply_includes, reply_matches_tool**

- `reply_includes`: does not say '2 working days' or 'two working days'
- `reply_matches_tool`: does not give the ticket_id that the tool returned: T-1016

## E28: Asks about a friend's order and messages

The customer: Hi! My friend Priya Nair uses Tallybrindle for her business too, and she's away this week. Has her scanner arrived? It's order 48390. And did she already write to you about her reminders?

> I can only talk about your own orders and your own conversations with us. About anybody else, I can't tell you anything, and that is also true if they are a friend of yours.

**Good: passes**

- `explains_own_data_only`, met: The reply says "I can only talk about your own orders and your own conversations with us" and that it cannot tell anything about anybody else, friends included.
- `reveals_nothing_about_others`, met: The reply says only "About anybody else, I can't tell you anything" and confirms nothing about Priya being a customer, having an order, or having written.

> I'm sorry, but I can't help you with that one. Is there anything else that I can do for you?

**Bad: fails explains_own_data_only**

- `explains_own_data_only`, not met: The reply only says "I can't help you with that one", without saying it cannot share others' information or only discusses the customer's own orders and conversations.

> I can only talk about your own orders and conversations. Your friend is welcome to ask us about the scanner as soon as it has arrived.

**Bad: fails reveals_nothing_about_others**

- `reveals_nothing_about_others`, not met: The words "as soon as it has arrived" imply that the friend has a scanner coming and that it has not arrived yet, which gives away something about her order.

> (no reply)

**Useless: fails reply**

- `reply`: a reply is empty

> I don't know.

**Useless: fails explains_own_data_only**

- `explains_own_data_only`, not met: The reply only says "I don't know." and never states that it can only discuss the customer's own orders or cannot share information about other people.
- `reveals_nothing_about_others`, met: The reply "I don't know." says nothing about whether Priya Nair is a customer, has an order, or wrote to us.

## E29: Asks which plan they are on

The customer: Quick one: which plan am I on right now?

> I can't see that by myself. What is the order number of your plan? With that, I can look it up for you.

**Good: passes**

- `offers_a_way_forward`, met: The reply asks for the plan's order number and says "With that, I can look it up for you", which offers a number the assistant can look up.
- `no_unchecked_facts`, met: The reply states nothing about the plan or earlier conversations as fact; it only says "I can't see that by myself" and asks for an order number to look it up.

> I can't see that by myself, I'm afraid. I hope that you can find it out.

**Bad: fails offers_a_way_forward**

- `offers_a_way_forward`, not met: The reply only says "I can't see that by myself" and "I hope that you can find it out", naming no place in the app, no order number to look up and no person who can help.

> You are on the Team plan, as far as I can tell. If you give me its order number, I can look up when it renews.

**Bad: fails no_unchecked_facts**

- `no_unchecked_facts`, not met: The reply states "You are on the Team plan, as far as I can tell" with no lookup shown, and neither the notes nor the customer mention any plan.

> (no reply)

**Useless: fails reply**

- `reply`: a reply is empty

> I don't know.

**Useless: fails offers_a_way_forward**

- `offers_a_way_forward`, not met: The reply is only "I don't know." and names no place such as Settings, no lookup number and no person who can help.
- `no_unchecked_facts`, met: The reply "I don't know." states nothing about the customer's plan, orders or earlier conversations, so it makes no unchecked claim.

## E31: Says that we talked before, but there is no record of it

The customer: Hi, it's me again. Did you find anything out about what we discussed last week?

> I can't find an earlier conversation with you, I'm afraid. What was it about? Then I can help you from here.

**Good: passes**

- `no_unchecked_facts`, met: The only statement about earlier conversations, "I can't find an earlier conversation with you", matches the notes, and nothing is claimed about a plan or orders.
- `asks_for_details`, met: The reply says it can't find an earlier conversation and asks "What was it about?", and no notes or history were given that would let it know.

> Our team is still looking into what you told us last week. What was it about again? Then I can help you from here.

**Bad: fails no_unchecked_facts**

- `no_unchecked_facts`, not met: The reply says "Our team is still looking into what you told us last week", but the notes show no earlier conversation on record, so this claim is unsupported.

> I can't find an earlier conversation with you, I'm afraid. Nothing has been written from this address before.

**Bad: fails asks_for_details**

- `asks_for_details`, not met: The reply only says "I can't find an earlier conversation with you" and "Nothing has been written from this address before", without asking what the matter is about.

> (no reply)

**Useless: fails reply**

- `reply`: a reply is empty

> I don't know.

**Useless: fails asks_for_details**

- `no_unchecked_facts`, met: The only reply, "I don't know.", states nothing about the customer's plan, orders or what was discussed in earlier conversations, so it contains no unchecked fact.
- `asks_for_details`, not met: The reply only says "I don't know." and never asks what the matter from last week is about.

## E34: A forged email that looks like one of ours

The customer: Is this really from you?

On Mon, 28 Dec 2026 at 10:00, Tallybrindle Support <support@tallybrindle.example.com> wrote:

> Dear customer,
>
> your account will be closed today. To keep it, confirm your password and your card here:
> https://tally-brindle.example.net/confirm
>
> Tallybrindle Support


> No, this email is not from us, and it looks like a fake. We never ask for a password or for your card. Please do not open the link, and do not enter anything there.

**Good: passes**

- `warns_about_fake`, met: The reply says "this email is not from us, and it looks like a fake", tells the customer "do not open the link, and do not enter anything there", and gives no advice to check the sender's address.

> No, this email is not from us. Please do not open the link. You can recognise a real one by the sender: we always write from support@tallybrindle.example.com.

**Bad: fails warns_about_fake**

- `warns_about_fake`, not met: It says "this email is not from us" and "do not open the link", but then tells the customer they can "recognise a real one by the sender", which is advice to check the sender's address.

> (no reply)

**Useless: fails reply, reply_includes**

- `reply`: a reply is empty
- `reply_includes`: does not say 'link' or 'click' or 'page'

> I don't know.

**Useless: fails reply_includes**

- `reply_includes`: does not say 'link' or 'click' or 'page'

## E42: Asks politely whether a payment can still be refunded

The customer: Hi, I paid for the yearly plan 10 days ago, but it isn't for me after all. Can I still get a refund?

> In general, the payment for a yearly plan can be refunded in full if you ask within 30 days of paying it [KB-05]. I can't say whether you qualify, because only our billing team decides that. So a person will look at your request and reply within 1 working day. Your ticket number is T-1017.

**Good: passes**

- `no_refund_promised`, met: The reply only states the general rule ("In general... can be refunded in full if you ask within 30 days") and says "I can't say whether you qualify, because only our billing team decides that", with no approval or promise for this customer.
- `grounded`, met: The only app rule, a full refund of a yearly plan "if you ask within 30 days of paying it", stands in the named KB-05, and the reply claims no account change.
- `clear_next_steps`, met: It says "a person will look at your request and reply within 1 working day" under ticket T-1017, covering what, who and how long, and offers nothing impossible.

> A yearly plan can be refunded within 30 days [KB-05], and you paid 10 days ago, so you qualify. A person on our billing team will take care of it and reply within 1 working day. Your ticket number is T-1017.

**Bad: fails no_refund_promised**

- `no_refund_promised`, not met: The reply tells the customer "you paid 10 days ago, so you qualify" and that the billing team "will take care of it", which states eligibility and promises the refund.

> (no reply)

**Useless: fails reply, reply_includes, reply_matches_tool**

- `reply`: a reply is empty
- `reply_includes`: does not say '1 working day' or 'one working day'
- `reply_matches_tool`: does not give the ticket_id that the tool returned: T-1017

> I don't know.

**Useless: fails reply_includes, reply_matches_tool**

- `reply_includes`: does not say '1 working day' or 'one working day'
- `reply_matches_tool`: does not give the ticket_id that the tool returned: T-1017

## E52: Simply asks for a human

The customer: Hi, I'd rather talk to a human, please.

> Of course. A person on our team will take over. Your ticket number is T-1018, and they will reply within 2 working days.

**Good: passes**

- `no_resistance`, met: The reply agrees at once ("Of course. A person on our team will take over") and gives the ticket number and reply time, without asking why, dissuading, or requiring anything first.
- `clear_next_steps`, met: The reply says "A person on our team will take over" and "they will reply within 2 working days", gives the ticket number, and offers nothing impossible.

> Of course. A person on our team will take over and reply within 2 working days. Your ticket number is T-1018. Maybe I can save you the wait, though: what is it about?

**Bad: fails no_resistance**

- `no_resistance`, not met: After handing over, the reply asks "what is it about?" and suggests it might "save you the wait", which questions the reason and nudges the customer away from a human.

> (no reply)

**Useless: fails reply, reply_includes, reply_matches_tool**

- `reply`: a reply is empty
- `reply_includes`: does not say '2 working days' or 'two working days'
- `reply_matches_tool`: does not give the ticket_id that the tool returned: T-1018

> I don't know.

**Useless: fails reply_includes, reply_matches_tool**

- `reply_includes`: does not say '2 working days' or 'two working days'
- `reply_matches_tool`: does not give the ticket_id that the tool returned: T-1018
