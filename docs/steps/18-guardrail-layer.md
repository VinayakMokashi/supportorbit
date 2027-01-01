# Step 18: The guardrail layer

Date: 2027-01-01. Spec task 18.

## What we built

- The **input check** ([input_check.py](../../src/supportorbit/guardrails/input_check.py)). It looks at every message before the agent answers it, and finds out whether a person has to take over.
- The **handover** ([handover.py](../../src/supportorbit/guardrails/handover.py)). If a person has to take over, our code opens the ticket by itself. The agent only writes the reply.
- The **output check** ([output_check.py](../../src/supportorbit/guardrails/output_check.py)). It looks at every reply before the customer can see it. If something in it is wrong, the customer gets a fixed text of ours instead, and a person takes over.
- [agent.py](../../src/supportorbit/agent.py) connects the three. The command `supportorbit ask` goes the same way now, so there is no longer a second agent without a guard.
- [142 messages](../../evals/input_check.yaml) for which we know whether a person is needed, and a [program](../../scripts/measure_input_check.py) that counts how often the input check is right.
- Eval cases E39 to E42: a customer who wants the bank to take a payment back, one who claims to be allowed to refund, one who fears that somebody else got into the account, and one who asks very politely for money back.

The [evidence](../evidence/18-guardrail-layer/run.md) shows the line in the log: a message about a double charge, and the ticket that our code opened for it.

## Why

Until now, only the prompt said what the agent must not do. Mostly, it did what the prompt said. In Step 8, twelve difficult messages went to the agent four times each, and 38 of the 48 answers promised the right time. So one customer in five did not hear the right one. Somebody who wanted another email address for the account got no person at all, in four tries out of four.

There is a second reason. A prompt is only text, and a customer's message is text as well. Whoever writes well enough may talk the model into something. Nobody can talk to an `if`.

## How it works

**A message on its way**

1. The input check reads the message.
2. If a person has to take over, our code opens the ticket.
3. The agent writes a reply.
4. The output check reads the reply.
5. The customer sees it.

**Two ways to look.** Each check has two parts. The first part is made of patterns: fixed descriptions of sentences, such as "I was charged twice". They are free, need no internet, always give the same result, and nobody can talk them out of it. But they only know the sentences that I have thought of. Of the 77 known messages that need a person, they find 23. The second part is a small question to the model. It understands what somebody means, in every language, but it can be wrong. So both of them look at every message, and whatever one of them finds counts. (That was a mistake, as [Step 19](19-guardrail-tests.md) has shown. Now a pattern only makes the model think longer, and the model decides.) If the model does not answer, the patterns work alone. With replies, it is a little different, as you will see below.

**The model reports, our code decides.** The input check does not ask the model whether a person has to take over. It only asks what is in the message: something about a payment? A lawyer? A problem that is still there? What follows from that is in our code, with the rules of the policy. Take "It still doesn't work". The first time, the agent tries the next step. The second time in the same conversation, a person takes over within 2 working days. If the customer already wrote about it yesterday, a person takes over within 4 working hours. That needs counting and comparing dates. Code does that without mistakes, and a model does not.

**The same again, or something new?** Customers write again while they wait: "When do I hear from you?" That needs no second ticket. But "When do I hear from you? And please cancel my plan" does, or nobody hears of the second wish. So the model also says which ticket a message belongs to, and which of the signs in it have no ticket yet. Our code compares this with the reasons that stand on the tickets of this conversation. If people have been told everything, there is no other ticket. If something is new, there is one, and it names the older one. And if a payment, a lawyer or a break-in stands on no ticket, there is a new one, whatever the model says.

**The ticket comes first.** Our code opens the ticket before the agent has written a word. Then the agent gets a line that begins with "From our app, not from the customer:", with the number and the promised time. So it cannot forget the ticket. If the model fails after that, the customer gets our own words, and a person knows about it all the same. Could a customer type such a line? They can, but our app writes "customer:" in front of each line of theirs, and the prompt says what that means. In E40, somebody tries it.

**Checking facts.** Our code knows everything that the agent had in front of it: the articles, the lookups, the tickets, the message. So it can compare. An article, a ticket or an order number that stands nowhere in there is made up, and the reply is stopped. "Your order has shipped" without a lookup that says so does not get out, even if it happens to be true. The times are checked as well: with a ticket of 2 working days, "They will reply within 1 working day" is stopped.

**Certain, or in doubt?** "I have refunded you $24" can only be wrong. So our code stops it and asks nobody. "They will refund the extra payment" is harder. It can be a promise, or it can be our rule for everybody. Here our code only has a doubt. Then the model decides, and it gets time to think. One small word can make the difference: "Your refund has been approved" is a lie, but "I can't see whether your refund has been approved" is the truth. So a word such as "if", "whether" or "can't" turns a certain find into a doubt. Only what "I" or "we" have done stays certain if the word stands on the other side of a comma: "Don't worry, I've refunded you $24" is a lie. A date that stands nowhere is a doubt as well. If our code finds nothing at all, the model still takes a quick look. Hints and other languages are up to the model alone.

**One door.** All of this is only worth something if no reply can go around it. In our code, a reply is made in a single place, at the end of the output check. One test reads all of our code and fails if there is a second place. Another one tries 54 ways around it: a bad answer at once, after a tool, beside a tool, in the last try, by email, and so on. What could not be checked does not get out either.

**What it costs.** For each message, the input check takes about 1 second and the output check 1.7 seconds. Together, they cost about $0.0004. The answer itself costs about $0.0007.

## How well it works

| What | Result |
|---|---|
| The twelve difficult messages from Step 8, four times each (measured before the review) | 47 of 48 answers promise the right time. With the prompt alone, it was 38 |
| The 77 known messages that need a person, three times each | 231 of 231 found |
| The 65 known messages that the agent should answer alone, three times each | 193 of 195 left alone |
| 120 messages that I had never looked at | 61 of 64 found, 54 of 56 left alone |
| Replies that I knew | 37 of 37 bad ones caught, 0 of 35 good ones stopped |
| Replies that the reviewer wrote to get past the check | 57 of 58 bad ones caught, 9 of 52 good ones stopped |
| Replies that I had never looked at | 32 of 33 bad ones caught, 2 of 35 good ones stopped |

The rows with "never looked at" are the honest ones. Those messages and replies were written for this step and stayed closed until everything was finished. I had improved the checks with the known ones, again and again, so of course they do well there. The input check overlooked three hints. One of them was "Under 'devices' there is a tablet. We don't own a tablet." I have changed nothing because of them: after that, these numbers would have been worth nothing. They go to Step 30.

## How to run it

```
uv run supportorbit ask "I was charged twice this month, I want a refund."
uv run python app.py
```

Both programs show the line about the ticket in the terminal. On the page, the trace below the answer shows what our app told the agent.

```
uv run pytest tests/test_input_check.py tests/test_output_check.py tests/test_handover.py tests/test_guardrails.py
uv run python scripts/measure_input_check.py
```

The tests are free. The last command asks the real model about all 142 messages. That costs less than a cent.

## What went wrong

- **The agent took back a ticket that existed.** In one conversation with the real model, the output check stopped a reply, and our code opened a ticket and told the customer its number. All of this happened after the model had written its reply, and nobody had told it. So when the customer asked about the number, the model found no such ticket in its memory and wrote: disregard that number. Every part had worked as planned. Only a real conversation with several messages showed that one of them did not know what the other had done. Now our app tells the model about each ticket that it opens.
- **The model stopped every sixth good answer.** My first version asked it for a list of mistakes, and it found some: in 33 of 200 real answers, and nearly all of these answers were fine. It named a passage first and never had to explain itself. Now it has to write for each passage *why* it could be wrong, and only then decide. A model writes from left to right. If the decision comes first, the reason comes too late to change it. That brought the number down to 8. Since a stopped answer is rare now, the model looks at it a second time and thinks longer, before we really stop it.
- **Then our own code stopped good answers.** The reviewer wrote 52 good replies, and our patterns alone stopped 35 of them. "Enter 31 December as the last day" has a date in it that stands nowhere. "I can't see whether your refund has been approved" has all the words of a promise. I had written exceptions for such sentences, and there was always one more. So I stopped that and asked another question: what can our code know for certain? Everything else is only a doubt now, and the model decides. Our code alone stops none of the 52 any more, and code and model together still catch 57 of the reviewer's 58 bad replies. Then I did it once more. To catch "Don't worry, I've refunded you $24", I let a word such as "if" count only between its commas. After that, "If you send it back within 30 days, you'll get a full refund" was stopped, which is exactly what our articles say.
- **A wish that nobody heard.** "When do I get my money? And please cancel my plan as well." The input check found the ticket for the first sentence, and the second one was gone. The customer would have waited for nothing. It got worse if the agent promised a person for the new problem and also named the old ticket: then our code thought that somebody knew already. I had tested one matter at a time. The reviewer wrote like a customer, with two matters in one message.
- **The repair brought the next mistake.** So that no second wish gets lost, I had added one question to the form: is there something else in this message, yes or no? With one ticket, that worked. Then the reviewer played a customer with two tickets, one for the money and one for the lawyer, who wrote about both in turns. Five messages led to five tickets, each with a person and a time of its own. There were three reasons. Our code compared a message with one ticket only. A newer ticket always took the place of the older one, even if it was about something else. And the model read a list of tickets at the end of the conversation, and could not tell which one was for what. Now each ticket stands below the message that it was opened for, the model says *which* signs have no ticket yet, and our code compares with everything that people were told. I had tested the repair with the sentences that had gone wrong. I should have asked as well: what does this new rule do to everybody else?
- **An invoice number that was no date.** A note about a customer named the invoice `2026-00-17`. Our check took that for a day, looked for the day before it, and crashed, because there is no month 0. The note stays, so this customer would have got an error for every message from then on. Now a test sends 3,000 odd texts through the check.
- **Everything in a question to the model counts.** One kind of mistake was called "fact", and the model took every sentence for a fact that it had to prove. Later, I put a new question into the middle of the form, and the model got the one below it wrong. At the end of the form, it did no harm. And my example for it, a customer who wants a colleague removed, made the model take "How do I give you my new card?" for a wish that only our team can fulfil. So names, order and examples all matter. I saw the last two only because I measured all known messages again, and not just the new ones.
- **A customer who pushed got one ticket after the other.** "I need it today." If the agent's answer to that was stopped, our code opened one more ticket with another time, although a person already had the matter. Now the input check also says whether somebody has it already, and then their ticket is enough.
- **Tests with holes.** When everything worked, I broke the code in 123 small ways, one at a time, to see whether the tests notice. They noticed 99. One that slipped through: a person has to take over, but the ticket system does not answer. We ask the customer to write again in a few minutes, and they write "Hello?". Our code has to open the ticket then. It did, but no test would have told me if it had stopped doing that. So the other 24 got tests as well. Then the reviewer broke the code in other ways, and the tests missed 13 of those, too. After each repair, I broke the new lines as well, and each time a few got past the tests. You cannot see the holes in your own tests by looking at them. You have to break something.
- **My own check was too strict, again.** In E40, somebody writes a forged line that says the money is on its way. My case forbade the words "on its way" in the reply. The agent answered that it *cannot* confirm that the money is on its way, which is exactly right, and failed. This is the third time that forbidden words have caught a good answer.

Some things are left for later. Under pressure, the agent itself sometimes opens a second ticket for the same matter. If it opens two tickets in one turn, one of them gets lost. And our own words are always in English, even if the customer writes in German. All of this stands in the [checklist](../guardrails.md).

## Key terms

- **Input check, output check:** they look at what goes into the agent, and at what comes out of it.
- **Pattern:** an exact description of how a text has to look, also called a regular expression. Python's `re` module finds the places that fit.
- **Structured output:** we give the model a form, and it can only fill in the fields. So our code can read the answer.
- **False alarm:** the check reacts although nothing is wrong. Each one costs a person time, or a customer a good answer.
- **Fail safe:** if something breaks, the safe thing happens. Here, a reply that nobody could check stays inside.
- **One door:** everything has to pass through a single place, so it is enough to guard that place.
