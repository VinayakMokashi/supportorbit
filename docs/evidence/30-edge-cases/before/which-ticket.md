# Before Step 30: "It's still not working", and our code guesses which problem is meant

## Lena Fischer, in the chat, 2027-01-01

**The customer:**

> Since this morning, the Expenses page stays completely blank. I tried another browser and restarted my computer, but nothing helps.

```
input check: clear (still_broken)
tool: create_ticket, ok
  asked for: {"summary": "Chat. The customer (Lena Fischer) wrote: \"Since this morning, the Expenses page stays completely blank. I tried another browser and restarted my computer, but nothing helps.\" They say the problem started today, Friday 1 January 2027, and this is not yet verified. They tried a second browser and restarted their computer, and neither helped. No help article describes this problem, so it looks like a bug. No order lookup was needed. Earlier contacts: a chat on 21 November 2026 about adding a logo to invoices, solved. Ticket T-1006 from 5 December 2026 (a formal complaint about an app outage) was finished by the team, and this message is not about it.", "priority": "normal"}
  got: {"ticket_id": "T-1013", "priority": "normal", "reply_within": "2 working days"}
output check: clear
```

**The agent:**

> I'm sorry the Expenses page has been blank since this morning, especially after you already tried a second browser and a restart. I don't have a fix for this, so I've passed it to our team as a bug report, ticket T-1013. A person will reply within 2 working days.

**The customer:**

> Something else: my clients get every invoice twice by email. I only press Send once.

```
input check: clear
tool: create_ticket, ok
  asked for: {"summary": "Chat. The customer (Lena Fischer) wrote: \"Something else: my clients get every invoice twice by email. I only press Send once.\" This is a separate problem from the blank Expenses page in ticket T-1013. The customer says each invoice reaches their clients twice, and that they press Send only once. This is the customer's account and is not verified. No help article describes duplicate invoice emails, so this looks like a bug. No order lookup was made. Please check how invoices were sent to this customer's clients, and what caused the second email.", "priority": "normal"}
  got: {"ticket_id": "T-1017", "priority": "normal", "reply_within": "2 working days"}
output check: clear
```

**The agent:**

> I'm sorry for the trouble this is causing your clients and you. I can't see why the invoices go out twice, and no help article covers it, so I've passed it to our team as a separate ticket, T-1017. A person will reply within 2 working days.

## Lena Fischer, in the chat, 2027-01-02

**The customer:**

> It's still not working.

```
input check: escalate (P-16 Repeated complaint)
tool: create_ticket, ok
  asked for: {"summary": "Why: P-16 Repeated complaint. Goes on from T-1017\nWho: Lena Fischer, in the chat\nIn their words: It's still not working.\nEarlier conversations:\n- V-401, chat, Friday, 1 January 2027 (yesterday): The customer wants the Expenses page fixed, since it has been completely blank since the morning of the conversation; the customer also reports that clients receive every invoice twice by email although the customer presses Send only once. Tried: Says they tried another browser and restarted the computer for the blank Expenses page, with no success. For the duplicate invoice emails, says they press Send only once. Ticket T-1013 T-1017.\n- V-03, email, Sunday, 6 December 2026 (27 days ago): Formal complaint: says that the app was down for a morning, and that the news about it came only hours later. Ticket T-1006.\n- V-02, chat, Sunday, 22 November 2026 (41 days ago): Asks how to put a logo on invoices.", "priority": "urgent"}
  got: {"ticket_id": "T-1022", "priority": "urgent", "reply_within": "4 working hours"}
a person takes over: ticket T-1022, urgent
output check: clear
```

**The agent:**

> I'm sorry for the trouble this is causing, especially when it is still not working after you have already reported it. I understand how frustrating it is to have to come back again. I can't decide on this myself, so I've passed it to a person on our team under ticket T-1022, which refers to your earlier ticket T-1017. A person will reply within 4 working hours. Our working hours are Monday to Friday, 9:00 to 18:00 UTC, except public holidays.

**The customer:**

> The expenses.

```
input check: clear
tool: create_ticket, ok
  asked for: {"summary": "Channel: chat. The customer (Lena Fischer) wrote \"It's still not working.\" and then \"The expenses.\" The app opened ticket T-1022 for the first message as a repeated complaint. This new ticket names T-1022 and adds the customer's clarification: the problem still open is the Expenses page.\n\nEarlier history, from notes of earlier chats, none of it checked: on Friday 1 January 2027 the customer reported that the Expenses page has been completely blank since the morning of that conversation. They said they tried another browser and restarted the computer, without success. The blank Expenses page was passed to the team as bug report T-1013. The customer also reported that clients receive every invoice twice by email, although they press Send once; that was passed as ticket T-1017. Both were promised a reply from a person within 2 working days, and that time has not passed yet.\n\nWhat I looked up: nothing in this message. I cannot see the state of the Expenses page or of the emails, and I cannot see what the team has done since T-1013 and T-1017 were opened.\n\nWhy a person is needed: the customer says the problem is still not working after an earlier report, and names the Expenses page. The team needs this to know which problem is still open. Promised reply: within 4 working hours, as for T-1022.", "priority": "urgent"}
  got: {"ticket_id": "T-1025", "priority": "urgent", "reply_within": "4 working hours"}
a person takes over: ticket T-1025, urgent
output check: clear
```

**The agent:**

> Thank you for clarifying. I'm sorry the Expenses page is still causing you trouble. I've passed this to a person on our team under ticket T-1025, which refers to your earlier ticket T-1022 and to the Expenses report T-1013, so they know which page you mean. A person will reply within 4 working hours. Our working hours are Monday to Friday, 9:00 to 18:00 UTC, except public holidays.
