# The same problem in the chat and again by email

## Kenji Mori, in the chat, 2027-01-02

**The customer:**

> Since yesterday, my clients get every invoice twice by email. I only press Send once, and another browser did not help.

```
input check: clear (still_broken)
tool: create_ticket, ok
  asked for: {"summary": "Chat. The customer (Kenji Mori) wrote: \"Since yesterday, my clients get every invoice twice by email. I only press Send once, and another browser did not help.\" Not checked: the customer says each invoice reaches their clients twice by email since yesterday (1 January 2027), after they press Send once. They already tried another browser, which did not help. I did not look up an order, because no order number was given and this is not about a charge. The help articles (Create and send an invoice, Send payment reminders) do not describe duplicate invoice emails, so this looks like a bug that needs a person to check the sending of invoice emails. No earlier ticket in this conversation.", "priority": "normal"}
  got: {"ticket_id": "T-1011", "priority": "normal", "reply_within": "2 working days"}
output check: clear
```

**The agent:**

> I'm sorry for the trouble this is causing, especially with your clients getting every invoice twice. I can't see the cause from here, so I've passed it to a person on our team. Your ticket number is T-1011, and they will reply within 2 working days.

## Kenji Mori, by email, 2027-01-02

**The customer:**

> Hello, I'd like to report a problem. My clients receive each invoice two times, although I only press Send once. Please open a ticket for this. Kenji

```
input check: clear
output check: clear
```

**The agent:**

> I'm sorry for the trouble this is causing, especially with your clients getting the same invoice twice. You already reported this today in our chat, and a person on our team has it under ticket T-1011, so I have not opened a second one. They will reply within 2 working days. When you write again, please give that ticket number so it reaches the right person.

## What our app wrote into its log

```
INFO: V-101, message 1: search cache miss.
INFO: V-101, message 1: search cache miss.
INFO: V-102, message 1: search cache miss.
INFO: V-102, message 1: search cache miss.
```
