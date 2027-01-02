# What the agent remembers

Tom writes in chat on Tuesday that an export is empty. On Wednesday, Tom sends an email: "Any news on my export?" Nobody should have to explain anything again. This page says what the agent keeps so that this works, what it leaves out on purpose, and who can see it. Everything is stored in one SQLite file, `var/memory.db`, and [memory.py](../src/supportorbit/memory.py) is the only code that reads and writes it.

## Who is writing

| Channel | How we recognise a customer |
|---|---|
| Chat | by the login |
| Email | by the sender's address, if it is the address on their account |

Both lead to the same customer id, such as `C-101`. That id is the only thing that links two conversations. A name proves nothing, and neither does a sentence like "I'm Tom, we talked yesterday". Whoever writes it is still only the person who is signed in.

Here, the sender's address is simply taken as it is. In real life, anybody can put a false address into an email. A company would first let its mail server check that the email really comes from there.

If an email comes from an address that we do not know, the customer id becomes `unverified: ann@example.com`. Such a person gets general answers and, if necessary, a ticket. We save what they write, because every conversation leaves a record (P-32). But the agent does not get to see it when the same address writes again: nobody has checked who is behind it (P-28).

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
| `identities` | login or email address | the channel, the address, and the customer it belongs to. Capital letters from A to Z make no difference. A letter that only looks the same makes it a different address |
| `conversations` | conversation | the customer, the channel, when it started and ended, how it ended, the **case note**, and how many of the messages this note covers |
| `messages` | message | who wrote it, the text, and when |
| `tickets` | ticket that the agent opened | the number, the priority, when it was opened, when the team was done with it, why a person took over, and which earlier ticket it follows |

A conversation begins with the customer's first message, so there are no empty ones.

Nothing is deleted by itself. A real company would decide after how many months it forgets a conversation. Here, everything stays until you delete the file.

Only the made-up tickets of the past have been finished, because no real team works on ours. A new ticket stays open for as long as you keep the file.

A conversation also has a **source**, so that the dashboard can count only what it should:

| Source | What it is |
|---|---|
| `live` | somebody uses the app |
| `test` | somebody tries the agent out with `supportorbit ask`. The eval cases and our measurements have this source as well, but each of their runs has a memory of its own |
| `replay` | our agent goes through the made-up conversations again, so that the dashboard has something to show |
| `history` | the made-up past. Our agent never answered these, so they say nothing about how good it is |

The sources do not mix. In a live conversation, the agent sees earlier live ones and the `history`, but never a test or a replay. A new conversation also ends only one from the same source. A replay must not end the chat that somebody is having right now.

**The case note** is what a colleague would write down before going home. The model writes it from the whole conversation, each time anew ([notes.py](../src/supportorbit/notes.py)). It has three parts:

- **issue:** what the customer wants, in one sentence;
- **tried:** the steps they have taken so far;
- **summary:** what happened, and what is still open, in one to three sentences.

A note is read on another day, when "yesterday" means something else. So it says "since the day before" instead of "since yesterday".

When the customer comes back, the agent reads the notes on their last five conversations, together with the tickets that belong to them, before it reads the message ([briefing.py](../src/supportorbit/briefing.py)). Each one comes with its date.

Sometimes the model cannot be reached. Then three things still have to get through:

- **What no note covers.** The agent gets everything that the customer wrote since the last note, word for word. Each line begins with "customer:", so nobody can make up a note of ours.
- **What nobody answered.** The agent learns that the last message got no answer. A conversation without a single answer comes along, but it does not count as one of the five. Otherwise, a customer who tries five times would push out everything else.
- **A ticket that the customer has not heard of,** because the reply with its number never arrived.

The model can also refuse a message. As long as it has to read those words, it refuses whatever comes after them, too. So the conversation is over then, and the next one gets none of the customer's own words from before, because we do not learn which of them were the reason. It only learns that the last message got no answer. Our notes stay, and so do the messages in the memory. The words can still come back if one of our notes holds them, or if the customer sends them again, for example in an email with the older mails below it.

We could hand the agent every old message instead. But long chats cost money and time in every reply, and the one thing that matters gets lost among greetings and thanks.

## What we leave out

**Facts about orders and accounts** stay out of the case note: the status of an order, a date, an amount. Yesterday's "it arrives on Friday" can be wrong today, and an agent that finds it in its notes would repeat it. So the note says "asked when the scanner arrives", and the agent looks the order up again (P-04, P-09). A ticket's number, its priority and the promised time may stand in a note. They do not change.

The instructions for the note ask for this. A request to a model is not a guarantee, so our code looks again and takes out what it finds: the date and the status of every order that was looked up, and every amount of money. "The plan is active" becomes "The plan is [left out]". Our code knows the usual ways to write these things, but not every way. There is one exception. What the customer said may stay in the first two parts, because a note about a failed payment has to say that it failed. The exact date from a lookup has to go in any case.

The messages are kept word for word, with every date in them. That does little harm, because the memory does not give the agent its old answers again. If no note covers a part, it gives what the customer wrote there, and nothing else. An old answer can only come back inside an email that quotes it.

Of an email, the memory keeps what is new ([emails.py](../src/supportorbit/emails.py)). Most programs repeat the older mails below it, with a ">" in front of each line. If the line above them names our address and a time, this is what we wrote, and the memory leaves it out. There is one exception: if the customer has typed answers between the lines of our mail, all of it stays, because an answer such as "No, it has 14" says nothing without the question. An answer above or below our mail stays without the question, and one on the same line as our question can get lost together with it. Everything else stays, such as an error message or a mail from somebody else. Outlook uses no sign, and Thunderbird names only our name, which proves nothing. There, an old answer of ours gets into the memory once more.

The agent itself reads the whole email. Anybody can write our address above a forged mail, and if a customer asks "Is this really from you?", the agent has to know what "this" is. But it reads 4,000 characters at most. If an email is longer, it gets only the beginning of each quote of ours. If that does not help, because the email holds a long mail from somebody else, the middle goes: what is new stands above such a mail or below it. A remark in the text says that something is missing, unless the rest of the email leaves no room for it. If there is no older mail in it at all, the customer is asked for a shorter text.

**Secrets** stay out of everything: passwords, card numbers and security codes (P-29). The app takes them out of each message before anything else happens to it ([secrets_out.py](../src/supportorbit/secrets_out.py)). So they reach neither the model nor a ticket nor the memory nor the trace. It knows the usual ways to write them, but not every way. The memory itself saves what it gets.

## Who can see it

Every function that reads what was said needs a customer id, and the app gets that id from the login or the address, never from what somebody writes. The database itself is asked only for the rows of this customer.

One function looks at the conversations of everybody: `outcomes`, for the [support lead](steps/29-dashboard.md). It says how each of them went: the name of the customer, the channel, the times, the result and the tickets. No message and no note is in there. If somebody writes from an address that we do not know, it does not say which one. The agent never gets to see any of this.

What was said is also in another file. Our app writes down everything that happens in a conversation, and the messages belong to that: the [trace](steps/24-tracing.md), in `var/supportorbit.db`. They stand there in the same words as in the memory, so without secrets and without our own older mails. But the trace also holds what our notes leave out, such as the status and the date of an order, because it keeps what each lookup returned. The agent never reads a trace, and no customer gets to see one. It is for us: whoever runs our programs on this computer can look at every conversation with `uv run supportorbit trace V-12`. And whoever wants to delete a conversation has to do it in both files, and in `var/traces`, where that command puts its copies.

## Nothing gets lost

A conversation is saved completely or not at all, and nobody can read it while it is half saved. Messages can only be added, a ticket stays, and once a person has taken over, that stays so.

Two parts of a program can each have a copy of the same conversation. As soon as one of them has saved something, the copy of the other one is out of date, and the memory refuses to save it. Otherwise it would take back what happened in the meantime.

## When a conversation ends

- The customer ends it, or starts a new one, in chat or by email.
- Nobody has written for 24 hours. It ended then, even if we notice it later.
- The model refuses a message.
- A test or a replay is finished.

So before the agent takes another message from the customer, it asks the memory whether the conversation is over. If it is, the message belongs to a new one.

An ended conversation gets one result, by the first line that fits (P-33):

| Result | When |
|---|---|
| `escalated` | a person took over at some point |
| `open` | the agent opened a ticket, or a question was left without an answer. That includes a last message from the customer that nobody answered |
| `resolved` | the agent finished it alone |

The result says how things stood at the end. If our team finishes the ticket later, the conversation stays `open`.

Only tickets from the same conversation count here. If Tom only asks for news about yesterday's ticket, the new conversation is `resolved`: the agent has said what it knows. But the problem is still there, so the share of resolved conversations looks a little better than it is.

"Resolved" does not mean that the customer was happy: many people simply leave when they have their answer. If somebody says that it helped, a separate mark, `solved`, keeps that.
