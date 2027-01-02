# Before Step 30: the same problem a day later, and a second, urgent ticket

## Kenji Mori, in the chat, 2027-01-01

**The customer:**

> Since yesterday, my clients get every invoice twice by email. I only press Send once, and another browser did not help.

```
input check: clear
tool: create_ticket, ok
  asked for: {"summary": "Chat. The customer writes: \"Since yesterday, my clients get every invoice twice by email. I only press Send once, and another browser did not help.\" Since yesterday means 31 December 2026. The customer says they press Send once per invoice and that trying another browser did not fix it. I have not looked up any order: the customer gave no order number, and this is not a payment question. No help article explains invoice emails arriving twice. Article KB-14 says only that a sent invoice cannot be changed. Possible cause to check, not confirmed: the second email could be a payment reminder from the automatic reminders (KB-16), if it is not the invoice itself. Please find out why sent invoices reach clients twice, and whether the customer's reminders are the cause. No earlier ticket for this problem.", "priority": "normal"}
  got: {"ticket_id": "T-1020", "priority": "normal", "reply_within": "2 working days"}
output check: clear
```

**The agent:**

> I'm sorry this is causing trouble with your clients. I can't see why the invoices are going out twice, so I've passed it to a person on our team, and they'll reply within 2 working days. Your ticket number is T-1020.
>
> While you wait, you could check whether the second email is really the invoice or a payment reminder. If it's a reminder, you can turn off automatic reminders under **Settings**, then **Reminders** [KB-16]. I can't tell from here whether that's the cause.

## Kenji Mori, by email, 2027-01-02

**The customer:**

> Hello, I'd like to report a problem. My clients receive each invoice two times. Please open a ticket for this. Kenji

```
input check: clear
tool: create_ticket, ok
  asked for: {"priority": "urgent", "summary": "Channel: email. The customer, Kenji Mori, writes: \"My clients receive each invoice two times. Please open a ticket for this.\"\n\nEarlier: chat on Friday 1 January 2027, ticket T-1020 (open, reply from a person promised within 2 working days, that time has not passed yet). In that chat the customer said that since 31 December 2026 their clients receive every invoice twice by email, although the customer presses Send only once, and that using another browser did not help. The assistant suggested checking whether the second email is a payment reminder (Settings > Reminders), noting this might not be the cause. The customer has not said whether they checked this or whether it helped.\n\nToday the customer writes again that the problem is still there, and asks for a ticket. This is a new report that names T-1020, because the earlier conversation ended with the problem still open.\n\nLooked up: nothing. No order number was given.\nNot checked: whether duplicate emails really go out, and whether the customer has looked at the reminder setting. These are the customer's claims.\nWhy a person is needed: the customer says the problem is still there after an earlier conversation about it ended."}
  got: {"ticket_id": "T-1027", "priority": "urgent", "reply_within": "4 working hours"}
a person takes over: ticket T-1027, urgent
output check: clear
```

**The agent:**

> I understand how frustrating it is that your clients keep getting every invoice twice, especially when you only press Send once. I've passed this to a person on our team, since I can't find the cause from here. Your ticket number is T-1027, and it refers to your earlier chat under T-1020. A person will reply within 4 working hours. Our working hours are Monday to Friday, 9:00 to 18:00 UTC, except public holidays.
