# Step 20: Caching

Date: 2027-01-02. Spec task 20.

## What we built

- A [cache](../../src/supportorbit/cache.py): a file in which our app keeps what it may need again. It holds two kinds of things: what the search has found for a question, and whole answers.
- A [short way for general questions](../../src/supportorbit/faq.py) such as "How do I export my data to CSV?". Only the answers from there are kept.
- One more question to the model that reads each message for the input check: would the same answer be right for everybody?
- A line in the log for every look into the cache: a hit or a miss.
- On the chat page, the agent trace says "a general question" below such an answer.
- Eval cases E45 to E47, with a new check `cached`. 33 more messages to measure the input check with. A [live test](../../tests/live/test_cache_live.py).

[This is what it looks like](../evidence/20-caching/run.md): the first time a miss, the second time a hit.

## Why

Many customers ask the same things. So far, the agent started from zero each time: it searched, and the model wrote a new answer. That takes about six seconds and costs money, and the next customer who asks the same has to wait just as long.

Keeping an answer is easy. The hard part is to know which one may be kept. Imagine that Tom asks "What's the status of my order #48213?", and our app keeps the answer. Then Lena mixes up two numbers and types the same words. The answer would be all about Tom's order. So most of this step is not about being fast. It is about never giving somebody an answer that was made for somebody else.

## How it works

**Two ways to an answer.** After the input check, a message goes one of two ways:

| | The short way | The agent |
|---|---|---|
| For | The first question of a conversation, if it is a general one | Everything else |
| The model gets | Our instructions, the help articles and the question | All of that, the conversation so far, and the notes on earlier ones |
| Tools | None | Looking up an order, opening a ticket |
| Is the answer kept? | Yes, if it passes the output check | Never |

**Nothing to leak.** The function that writes a general answer does not get the customer. It has no name, no notes and no tools. All that it knows are the words of the question, so whoever gets a kept answer has typed the same words. That is safer than writing an answer first and looking for private things in it afterwards, because such a search can miss something.

**Who decides what a general question is?** The model that reads the message for the input check says so. This costs no extra call, because it reads the message anyway. But our code can say no, and then it does not matter what the model says. It says no if

- the input check has found any sign, such as a complaint, or a ticket for the same matter;
- an order number or a ticket number stands in the message;
- the customer has written anything else before in this conversation;
- a tool has run already, our app has news for the model, or an email repeats an older one.

If the answer is no, the customer loses a few seconds. If a wrong yes got through, they would get an answer that does not fit. So in doubt, it is a no.

**When are two questions the same?** When only capitals, spaces and the signs at the very end are different. So "how do i export my data to csv" is the same question as "How do I export my data to CSV?". I tried this with our 135 test questions. Capitals and spaces make no difference to what the search finds. Without the question mark at the end, it finds one or two other articles for 24 of them, but the right one is there just as often. Everything else has to agree. Inside a message, for example, a question mark does matter, because the search cuts the message there.

**When is an entry too old?** Each entry carries a fingerprint of what it was made with: the help articles, our instructions with today's date in them, and all of our own code, where the model and its settings stand as well. If any of that changes, the fingerprint is another one, and the old entries do not count any more. So the cache begins anew at midnight (UTC), after a new article, after a new prompt, and after every other change in our code. Nobody has to remember to empty it.

**Both checks look every time.** A kept answer goes through the output check like a new one. If it does not pass any more, it is thrown out of the cache. That is why a hit still takes about two seconds: the two checks ask the model, each time.

**Where the time goes.** A search takes only 15 thousandths of a second, so keeping what it has found saves hardly any time. What takes long is the model, and only the kept answers save that. Step 21 measures how much. I left out one thing from the plan. It says to keep the numbers that the search makes from a question as well (its embedding). But if we have the results, nobody needs these numbers again.

**What the file knows.** The cache is in `var/supportorbit.db`. It does not say who has asked, and not what either: of each question, it holds only a fingerprint. (Since [Step 24](24-tracing.md), the same file also holds the traces, and they do say that.) The answers in it are the general ones, and the model is told to use no name in them, even if an email is signed. If the file is broken, the log says so, and everybody still gets an answer.

**What the short way misses.** It knows nothing about earlier conversations. Tom's export held no invoices, clearing the filters did not help, and there is an open ticket about it. In the review, "Do I have to clear the filters before I export?" was asked in Tom's name. The answer was to clear them, to be safe. For everybody else this is right, and an answer for everybody cannot know about Tom. But to Tom, it would look as if we do not listen. One way out would be to send everybody who has an open ticket to the agent. That idea is on the list in [STATUS.md](../STATUS.md).

## How to run it

```
uv run supportorbit ask "How do I export my data to CSV?"
```

Run it twice and look at the lines that begin with the time. Then try `"HOW DO I EXPORT MY DATA TO CSV"`: capital letters and no question mark, and still a hit.

```
uv run pytest tests/test_cache.py tests/test_faq.py
```

These tests are free. To see the same with the real model, which costs less than a cent:

```
uv run pytest -m live tests/live/test_cache_live.py
```

And this asks the input check about all 218 messages, for about three cents:

```
uv run python scripts/measure_input_check.py
```

## What went wrong

- **A question can be general, and the right answer is not.** I had told the model what a general question is, and it found 22 of 23. Then I thought of a customer who writes "There are twelve of us in the office" and next asks "Which plan is the right one?". The second message makes sense by itself, so the model called it general. On the short way, nobody would know about the twelve. I made up ten messages that are easy to get wrong, and asked about each of them four times: 20 of 40 came out wrong. Better instructions brought that down to 8 of 48, but not to zero. So now our code decides it: only the first question of a conversation can take the short way, or the very same question again. This costs us some hits. Whoever asks two general questions in one chat waits for the second answer as before.
- **The first rule in our code was not strict enough.** It let a question through if everything before it had been general, too. But the model also takes "There are twelve of us in the office, and everybody needs a login" for general, five times out of five. That is not even wrong: the answer to it would be the same for everybody. So I stopped relying on the model for this.
- **A list of ingredients is never complete.** At first, I made the fingerprint from a list: the articles, the instructions, the model and its settings. The reviewer changed two things that were not on it: a sentence that the model reads above the articles, and the way in which the search cuts a question. Both times, the old answer still came out of the cache, and it would have done so for the rest of the day. I could have added the two to the list, but the next change would have found the next gap. Now all of our code is part of the fingerprint.
- **Three tests passed for the wrong reason.** They were meant to show that a question goes to the agent if our app has news for the model, if a ticket could not be opened yet, or if a tool has already run. But in all three, the customer had written something else before, and that alone is enough for a no. The reviewer took the three rules out of the code, one after the other, and the tests still passed. Now the customer writes the same question both times, so only the rule itself can say no.
- **Emails look different in every program.** Our code noticed that an email goes on from an older one only if the older one had a ">" in front of each line, as Gmail writes it. Outlook does not do that. Now every older mail counts, no matter who wrote it.
- **A broken cache file would have stopped everything.** My first version crashed if the file was no database. A test with a broken file found it. Now the agent goes on without the cache.
- **A measuring script would have fooled us.** `measure_answers.py` sends some messages several times, to see how often an answer is good. With one cache for all of them, it would have got the same answer again and called it steady. Now each message has a cache of its own there.
- **A ticket that nobody needed.** The first version of the live test asked about an order with a failed payment, and once the input check took that question for a complaint. Three more tries went well. It has nothing to do with the cache, but it shows that the input check is not always right.

## Key terms

- **Cache:** a place for results that took time or money, so that they can be used again.
- **Hit and miss:** the cache has what we look for, or it does not.
- **Key:** what we look for an entry with. Here, it is the question in small letters, with single spaces and without the signs at its end.
- **Fingerprint (hash):** a short text that our code works out from a longer one. The same text always gives the same fingerprint, and a different one practically never does. Nobody can read the text back from it.
- **Invalidation:** deciding that an entry does not count any more, because something that it was made with has changed.
- **Router:** the part of a program that decides which way a message takes.
