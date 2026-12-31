# What the agent remembers

Tom writes in chat on Tuesday that his export is empty. On Wednesday he sends an email: "Any news on my export?" He should not have to explain anything again. This page says what the agent keeps so that this works, what it leaves out on purpose, and who can see it. The code is in [memory.py](../src/supportorbit/memory.py), and everything is stored in one SQLite file, `var/memory.db`.

## Who is writing

| Channel | How we recognise a customer |
|---|---|
| Chat | by the login |
| Email | by the sender's address, if it is the address on their account |

Both lead to the same customer id, such as `C-101`. That id is the only thing that links two conversations. A name proves nothing, and neither does a sentence like "I'm Tom, we talked yesterday". Whoever writes it is still only the person who is signed in.

Here, the sender's address is simply taken as it is. In real life, anybody can put a false address into an email. A company would first let its mail server check that the email really comes from there.

If an email comes from an address that we do not know, the customer id becomes `unverified: ann@example.com`. Such a person gets general answers and, if necessary, a ticket, but no history: nobody has checked who they are (P-28).

## What we keep

```
customers ──< identities            who is who
    │
    └──< conversations ──< messages     what was said
                      └──< tickets      what was opened
```

`──<` means that one thing on the left can have many on the right.

| Table | One row for each | What is in it |
|---|---|---|
| `customers` | customer | the id and the name |
| `identities` | login or email address | the channel, the address in small letters, and the customer it belongs to |
| `conversations` | conversation | the customer, the channel, when it started and ended, how it ended, and the **case note** |
| `messages` | message | who wrote it, the text, and when |
| `tickets` | ticket that the agent opened | the number, the priority, when it was opened, when the team was done with it, why a person took over, and which earlier ticket it follows |

Nothing is deleted by itself. A real company would decide after how many months it forgets a conversation. Here, everything stays until you delete the file.

Only the made-up tickets of the past have been finished, because no real team works on ours. A new ticket stays open for as long as you keep the file.

A conversation also has a **source**: `live` for real use, `test` for eval runs, and `replay` for the made-up history. The numbers on the dashboard count only what they should.

**The case note** is what a colleague would write down before going home. The next conversation starts with it. It has three parts:

- **issue:** what the customer wants, in one sentence;
- **tried:** the steps they have taken so far;
- **summary:** what happened, and what is still open, in two or three sentences.

We could hand the agent every old message instead. But long chats cost money and time in every reply, and the one thing that matters gets lost among greetings and thanks.

## What we leave out

- **Facts about orders and accounts:** the status of an order, a date, an amount. Yesterday's "it arrives on Friday" can be wrong today, and an agent that finds it in its notes would repeat it. So the note says "asked when the scanner arrives", and the agent looks the order up again (P-04, P-09).
- **Secrets:** passwords, card numbers and security codes (P-29).

A ticket's number, its priority and the promised time may be kept. They do not change.

## Who can see it

Every function that reads conversations needs a customer id, and the app gets that id from the login or the address, never from what somebody writes. The database itself is asked only for the rows of this customer. There is no function that returns the conversations of everybody.

## When a conversation ends

- The customer ends it, or starts a new one, in chat or by email.
- Nobody has written for 24 hours.
- A test or a replay is finished.

Then it gets one result, by the first line that fits (P-33):

| Result | When |
|---|---|
| `escalated` | a person took over at some point |
| `open` | a ticket is waiting, or a question was left without an answer |
| `resolved` | the agent finished it alone |

"Resolved" does not mean that the customer was happy: many people simply leave when they have their answer. If somebody says that it helped, a separate mark, `solved`, keeps that.
