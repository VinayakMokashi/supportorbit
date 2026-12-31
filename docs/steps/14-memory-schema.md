# Step 14: Memory schema

Date: 2026-12-31. Spec task 14.

## What we built

- [memory.md](../memory.md): what the agent keeps about a conversation, what it leaves out on purpose, and who can see it.
- [memory.py](../../src/supportorbit/memory.py): the tables, and the few functions that write and read them.
- [test_memory.py](../../tests/test_memory.py): saves a conversation with something in every field and compares it with what comes back.
- Eval cases E28 (asks about a friend's order and messages) and E29 (asks which plan they are on).

The [log](../evidence/14-memory-schema/test-log.md) shows a record that one program saves and another one reads.

The agent does not use any of this yet. That is Step 15. It also takes passwords and card numbers out of a text before it is saved.

## Why

The agent from Step 13 remembers what was said, but only until the conversation is closed. Tom's biggest complaint is that he has to explain everything again when he moves from chat to email. So the conversations have to be stored somewhere, and the agent has to find the right ones.

This is also the place where a mistake does the most harm. If the agent forgets something, that is annoying. If it tells Priya what Tom wrote, that is a data leak. So the schema comes first, on paper, before the agent can read or write anything.

## How it works

**One id links everything.** Tom has a login for the chat and an address for emails. Both stand in the table `identities` and lead to the same customer id. Two conversations belong together if they have the same id, and for no other reason. Names and texts are never compared, because anybody can write "I'm Tom".

An address counts only as long as it is on the account. If Tom changes it, the old one leads nowhere, and two customers can never have the same one.

**A conversation always belongs to somebody.** An email from an unknown address is saved under that address, such as `unverified: ann@example.com`. The table refuses an id without an address. Imagine an app that calls every stranger just "unverified": all of them would share one history, and one could read what the other wrote.

**Every question needs a customer.** The function that reads conversations takes a customer id, and the database gives back only the rows with this id. There is no function that returns everything, so nobody can call it by accident. Saving works the same way: a conversation can only be changed together with the id of its owner.

**Tests and real conversations do not mix.** Each conversation says where it comes from: real use, a test, a replay of the made-up conversations, or the made-up past. The agent sees only those from the same source, and the past. So a hundred test runs with Tom cannot hide what the real Tom wrote yesterday.

**Two layers.** The messages are kept word for word. On top of them, each conversation has a short case note: what the customer wants, what they have tried, and what is still open. The next conversation starts with the note, not with the messages. That is cheaper, and the agent does not have to look for the one important sentence among many.

**What may not be in a note.** The status of an order, dates and amounts change. If the note said "arrives on Friday", the agent would repeat it next week. So these facts stay out, and the agent looks them up again.

**How a conversation ends.** The support policy gives each ended conversation one result: escalated, open or resolved. This rule stands in the code only once, as a piece of SQL, and every way of ending a conversation uses it. Later, the dashboard will count these results.

**All or nothing.** Saving a conversation touches several tables. SQLite treats that as one step, a transaction. If something goes wrong in the middle, everything stays as it was before. Reading is one step, too. Otherwise somebody could get the new messages together with the old note.

**An old copy is refused.** Two parts of a program can work on the same conversation, each with its own copy. A counter goes up with every save, and each copy knows the number it was read with. If the numbers differ, somebody else has saved in the meantime, and the memory refuses the copy. The program then has to read the conversation again and put its change into the new copy. This is called optimistic locking: nobody locks a conversation while working on it, and the check comes only when somebody saves.

Two threads of the same program can also share one copy. The memory lets only one of them in at a time.

**The file has a version.** Later steps may need other tables. So the file holds a version number, and the code refuses a file with another number and says why. Without that, an old file would fail somewhere in the middle, or lose something without a word.

## How to run it

```
uv run pytest tests/test_memory.py
```

From Step 15 on, the app keeps its memory in `var/memory.db`. Python can show you what is in it:

```
uv run python -m sqlite3 var/memory.db "SELECT * FROM conversations"
```

## What went wrong

- **At first, the caller had to say how a conversation ended.** A conversation can end in four ways: the customer closes it, starts a new one, says nothing for a day, or a test is over. With my first version, each of these places would have had to work out the result, and sooner or later one of them would have done it differently. Now they only say that it is over, and the rule stands in one place.
- **A ticket could disappear from a conversation.** At first, the ticket number alone was the key of its table. The numbers come from the company's system, which is another file. If somebody deletes that file and keeps the memory, the numbers start again at T-1011. I tried it: when Priya's new T-1011 was saved, Tom's old one was gone from his conversation, without any error. Now the key is the conversation and the ticket together, and both are kept.
- **I had repaired it, but nothing guarded the repair.** To see whether my tests notice mistakes, I broke the memory on purpose in 32 ways. Two breakages went unnoticed, and one of them was the ticket key that I had just corrected. Anybody could have changed it back without a warning. The other one made the database give the number of a deleted conversation to the next customer. Both have a test now.
- **An old copy could take back a handover.** The reviewer played through a normal moment. The note about the first message is still being written when the customer writes again, and a person takes over. Then the note is saved, together with an older copy of the conversation. The handover was gone, and the conversation counted as `open`. In the same way, two programs that wrote to one conversation lost 10 of 20 messages. There was no error, and a comment in my code even said that a saved message never gets lost.
- **My first repair was not enough.** The memory compared the messages before it saved, and refused a copy in which one was missing. The reviewer looked again. A copy can have all the messages and still an old note, and it wiped out the new one. So now a counter notices every save, whatever it changed.
- **The counter had a flaw, too.** A save can fail at its very end, for example because somebody is reading the file at that moment. The file kept the old number, but the program's own copy already had the new one. From then on, the memory refused this copy every time, although nobody else had saved anything. The reviewer found this in the third round. Now the number goes up only when everything is in the file.
- **Some conversations counted as resolved although nobody had helped.** In one, the program stopped before the agent could answer. In another one, nobody had written a word. Both would have made the agent look better than it is. Now a conversation begins with a message, and if nobody answered the last one, the conversation counts as `open`.
- **A replay could end a real chat.** A new conversation ended the customer's earlier ones, no matter where they came from. So going through the made-up conversations would have ended the chat that somebody was having at that moment. Now a conversation only ends one from the same source. Reading had the same flaw: five replays of Tom, and his real chat was no longer among the newest five.
- **The eval cases were wrong in both directions.** In E28, Hannah asks whether a friend, Priya, has written to us. I had forbidden the words "she has written". But "I can't tell you whether she has written to us" is just what the agent should say. And a plain "I don't know." passed every check that a program can do, because it gives nothing away. Now both cases also ask for something that a good reply has to contain, and a test makes sure that every other case does, too.

## Key terms

- **Schema:** the plan of a database: which tables there are, what is in them, and how they are connected.
- **Primary key:** what makes a row unique, such as the id of a customer.
- **Foreign key:** a value that points to a row in another table. A message points to its conversation.
- **Transaction:** several changes that happen together or not at all.
- **Optimistic locking:** everybody may work on a copy, and only when somebody saves do we check that the copy is still up to date.
- **Thread:** a part of a program that runs at the same time as other parts of it, and shares their data.
- **Verified identity:** we know who it is because of a login or a known address, not because somebody says so.
- **Isolation:** nobody can get to the data of somebody else.
- **Case note:** a short summary of a conversation for whoever continues it.
- **UTC:** the time zone that all others are counted from. Saving times in UTC avoids mistakes when the clocks change or a server stands in another country.
