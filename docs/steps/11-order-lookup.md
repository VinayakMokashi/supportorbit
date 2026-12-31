# Step 11: Order lookup

Date: 2026-12-31. Spec task 11.

## What we built

- [support_system.py](../../src/supportorbit/support_system.py): a small database that plays the company's own system. For now, it holds the made-up orders.
- [tools.py](../../src/supportorbit/tools.py): `lookup_order`, exactly as [tools.md](../tools.md) describes it.
- Eval cases E24 and E25: one customer mistypes an order number, and another asks how long the plan still runs, without saying which order it is.

The [test log](../evidence/11-order-lookup/test-log.md) shows a known order, an unknown one and the tests of the tool.

No model is involved yet. The agent learns to use this tool in Step 13.

## Why

A language model writes what sounds likely. Ask it about order 48213, and it can invent a status and a date that look perfectly real. For order facts, that is the worst thing that can happen: the customer makes plans with them. So facts about an order may only come from a lookup, and this step builds the lookup.

We test it alone, without the model. If the agent gets a date wrong later, we know that the tool is right and the mistake lies in what the model made of it.

## How it works

**The database.** SQLite is a complete database in a single file, and Python has it built in. There is nothing to install and nothing to start. Our file is `var/support_system.db`.

**Moving dates.** The made-up orders count their days from today, so that Tom's scanner carry case always arrived months ago and his plan always renews soon, no matter when you try it. `refresh` works out the dates and writes the orders into the database, all in one go: nobody ever finds half of them. From Step 13 on, it runs whenever the program starts.

**Who is asking.** Before it looks anywhere, the function checks for whom the call is. `C-101` is one of our customers. `unverified: ann@example.com` is somebody who wrote from an address that we do not know. They get the same answer for every number: we do not know who you are, and this is how we can find out. Anything else can only be a mistake in our own app, and the function refuses it.

**Finding an order.** Then the function cleans up the number: `#48213`, `48 213` and `48213` are the same. Anything else gets an error that says what an order number looks like. After that, it asks the database:

```sql
SELECT item, status, date FROM orders WHERE id = ? AND customer = ?
```

The last part matters most. We do not fetch the order first and then check whose it is. We ask only for orders of this customer. So the order of somebody else simply is not there, and the answer is the same as for a number that does not exist.

The question marks are placeholders. The database gets the values separately and never mixes them with the command. If we glued the customer's text into the command instead, somebody could write commands of their own into it. This is called SQL injection, and it is one of the oldest attacks there are.

**Errors are answers.** The function never crashes because of what a customer or the model wrote. It returns a small dictionary with the name of the error and a sentence. The model can read both and tell the customer what to do.

## How to run it

```
uv run pytest tests/test_tools.py
```

To try it yourself, look up one of Tom's orders and one that does not exist (`C-101` is Tom):

```
uv run python -c "from supportorbit import support_system, tools; support_system.refresh(support_system.today()); print(tools.lookup_order('#48213', 'C-101')); print(tools.lookup_order('48999', 'C-101'))"
```

Both are free and need no API key.

## What went wrong

- **For a moment, a real order did not exist.** The very first set-up makes the table and then fills in the orders. I had asked the database for "all or nothing", so I thought that nobody could see the moment in between. But that protection does not cover a whole script of commands: each of them is saved right away. My table was made by such a script. So there was a short time with a table and no orders, and whoever asked then was told that a real order did not exist. The reviewer found it by asking without a pause while the file was being made. When I repeated that, 600 set-ups gave 80 wrong answers. Now the script switches the protection on itself, and the same check finds none. The new test asks in exactly that moment, so it does not depend on luck.
- **A number that was not text crashed the function.** Our page about the tools says that a wrong call gets an answer, too. But for the number 48213 instead of the text "48213", Python stopped with an error, and the review found that as well. A model can make such a mistake. Now the answer is `invalid_call`, and the model can try again.
- **My first version threw the file away at every start.** That was the easiest way to get fresh dates. But from the next step on, the file also holds the tickets that customers were promised. After a restart, they would have been gone, and the next customer would have got a ticket number that somebody else already had. Now the file stays, and only the made-up orders are written again.
- **Which day is it?** I had used the date on this computer. But the company's clock runs on UTC, and between midnight and 5:30 in the morning, India is already one day ahead of it. A renewal date could have been wrong by one day, but only at night. Such mistakes are hard to find, so the lookup now counts in UTC, and a test sets the clock to such an hour. I wrote here that everything does, which was not true: the review showed that the chat page, the command line and two scripts still used the local date. Now they count in UTC as well.
- **I had checked one door and forgotten the other.** To test my tests, I broke the function in 19 ways. Two breakages went unnoticed. In the more serious one, I glued the customer id into the command for the database. I had thought that only the order number comes from outside. But for an unknown sender, the customer id contained the email address, and anybody can write anything in there. Now the function checks the form of the id before it goes near the database, and a test tries an id that contains a command.
- **A stranger was told to check the number.** In my first version, an unknown sender simply had no orders, so the answer was "this customer has no order with this number". That leaks nothing, but it sends people the wrong way: the number may be right, and only the address is wrong. The review of Step 10 found this on paper, before anybody used it.

## Key terms

- **Database:** a file or program that keeps data in tables, so that you can search it.
- **SQL:** the language for asking a database questions.
- **SQLite:** a database that lives in one file and needs no server.
- **Query:** one question to the database.
- **Placeholder:** the `?` in a query. The value comes separately, so that it can never be read as a command.
- **SQL injection:** an attack that sneaks commands into a database through a text field.
- **Structured error:** an error as data, with a fixed name that a program can check and a sentence that people can read.
