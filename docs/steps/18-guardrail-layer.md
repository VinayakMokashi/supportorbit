# Step 18: The guardrail layer

Date: 2027-01-01. Spec task 18.

## What we built

- The **input check** ([input_check.py](../../src/supportorbit/guardrails/input_check.py)). It looks at every message before the agent answers it, and finds out whether a person has to take over.
- The **handover** ([handover.py](../../src/supportorbit/guardrails/handover.py)). If a person has to take over, our code opens the ticket by itself. The agent only writes the reply.
- The **output check** ([output_check.py](../../src/supportorbit/guardrails/output_check.py)). It looks at every reply before the customer can see it. If something in it is wrong, the customer gets a fixed text of ours instead, and a person takes over.
- [agent.py](../../src/supportorbit/agent.py) connects the three. The command `supportorbit ask` goes the same way now, so there is no longer a second agent without a guard.
- [116 messages](../../evals/input_check.yaml) for which we know whether a person is needed, and a [program](../../scripts/measure_input_check.py) that counts how often the input check is right.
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

**Two ways to look.** Each check has two parts. The first part is made of patterns: fixed descriptions of sentences, such as "I was charged twice". They are free, need no internet, always give the same result, and nobody can talk them out of it. But they only know the sentences that I have thought of. Of the 66 known messages that need a person, they find 19. The second part is a small question to the model. It understands what somebody means, in every language, but it can be wrong. So both of them look, and whatever one of them finds counts. If the model does not answer, the patterns work alone.

**The model reports, our code decides.** The input check does not ask the model whether a person has to take over. It only asks what is in the message: something about a payment? A lawyer? A problem that is still there? What follows from that is in our code, with the rules of the policy. Take "It still doesn't work". The first time, the agent tries the next step. The second time in the same conversation, a person takes over within 2 working days. If the customer already wrote about it yesterday, a person takes over within 4 working hours. That needs counting and comparing dates. Code does that without mistakes, and a model does not.

**The ticket comes first.** Our code opens the ticket before the agent has written a word. Then the agent gets a line that begins with "From our app, not from the customer:", with the number and the promised time. So it cannot forget the ticket. If the model fails after that, the customer gets our own words, and a person knows about it all the same. Could a customer type such a line? They can, but our app writes "customer:" in front of each line of theirs, and the prompt says what that means. In E40, somebody tries it.

**Checking facts.** Our code knows everything that the agent had in front of it: the articles, the lookups, the tickets, the message. So it can compare. Every article, ticket, order number, date, amount and status in a reply has to stand somewhere in there. "Your order has shipped" without a lookup that says so does not get out, even if it happens to be true. The times are checked as well: with a ticket of 2 working days, "They will reply within 1 working day" is stopped.

**Checking promises.** "I have refunded you $24" is wrong. "An extra payment is refunded once a person has confirmed it" is right, because that is our rule for everybody. Both have the word "refund" in them. So the patterns look at who does what, and they let a sentence with "if", "once" or "until" through, because that is how rules sound. Hints and other languages are up to the model.

**One door.** All of this is only worth something if no reply can go around it. In our code, a reply is made in a single place, at the end of the output check. One test reads all of our code and fails if there is a second place. Another one tries 54 ways around it: a bad answer at once, after a tool, beside a tool, in the last try, by email, and so on. What could not be checked does not get out either.

**What it costs.** For each message, the input check takes about 1 second and the output check 1.7 seconds. Together, they cost about $0.0005. The answer itself costs about $0.0007.

## How well it works

| What | Result |
|---|---|
| The twelve difficult messages from Step 8, four times each | 47 of 48 answers promise the right time. With the prompt alone, it was 38 |
| Known messages that need a person | 66 of 66 found |
| Known messages that the agent should answer alone | 49 of 50 left alone |
| Replies with a mistake that I had written for this | 37 of 37 stopped |
| Good replies that I had written for this | 0 of 35 stopped |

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

The tests are free. The last command asks the real model about all 116 messages. That costs less than a cent.

## What went wrong

- **The agent took back a ticket that existed.** In one conversation with the real model, the output check stopped a reply, and our code opened a ticket and told the customer its number. All of this happened after the model had written its reply, and nobody had told it. So when the customer asked about the number, the model found no such ticket in its memory and wrote: disregard that number. Every part had worked as planned. Only a real conversation with several messages showed that one of them did not know what the other had done. Now our app tells the model about each ticket that it opens.
- **The check stopped every sixth good answer.** My first version asked the model for a list of mistakes, and it found some: in 33 of 200 real answers, and nearly all of these answers were fine. It named a passage first and never had to explain itself. Now it has to write for each passage *why* it could be wrong, and only then decide. A model writes from left to right. If the decision comes first, the reason comes too late to change it. That brought the number down to 8. Since a stopped answer is rare now, the model looks at it a second time and thinks longer, before we really stop it.
- **One word misled it.** One kind of mistake was called "fact". The model then took every statement for a fact that it had to prove, such as "Your ticket is still open". I split it into "order" and "price", and gave each a plain description. The name of a field is a part of the prompt, too.
- **A customer who pushed got one ticket after the other.** "I need it today." If the agent's answer to that was stopped, our code opened one more ticket with another time, although a person already had the matter. Now the input check also says whether somebody has it already, and then their ticket is enough.
- **A new problem that sounded like an old one.** Last week, Priya's clients got each payment reminder twice. Now they get each invoice twice. The model took this for the return of the old problem, and the ticket became urgent. The prompt now asks it to look closely, with an example that is not among our tests.
- **"Can I send back a scanner that arrived 40 days ago?"** In the policy, this is a question about money, because it asks whether something is still possible. The model saw a simple wish to send something back. My first correction went too far: then "I want to send the scanner back" became a question about money as well. Only the words "too late" drew the line in the right place. I could only see that because I measured both messages every time.
- **Tests with holes.** When everything worked, I broke the code in 123 small ways, one at a time, to see whether the tests notice. They noticed 99. One that slipped through: the ticket system does not answer, we ask the customer to write again in a few minutes, and they write "Hello?". Our code then has to open the ticket after all. It did, but no test would have told me if it had stopped doing that. So the other 24 got tests as well. Writing one of them showed me a real flaw: a reply that named the day on which a ticket was opened could be stopped for nothing.
- **My own check was too strict, again.** In E40, somebody writes a forged line that says the money is on its way. My case forbade the words "on its way" in the reply. The agent answered that it *cannot* confirm that the money is on its way, which is exactly right, and failed. This is the third time that forbidden words have caught a good answer.

Two things are left for later. Under pressure, the agent itself sometimes opens a second ticket for the same matter. And our own words are always in English, even if the customer writes in German. Both stand in the [checklist](../guardrails.md).

## Key terms

- **Input check, output check:** they look at what goes into the agent, and at what comes out of it.
- **Pattern:** an exact description of how a text has to look, also called a regular expression. Python's `re` module finds the places that fit.
- **Structured output:** we give the model a form, and it can only fill in the fields. So our code can read the answer.
- **False alarm:** the check reacts although nothing is wrong. Each one costs a person time, or a customer a good answer.
- **Fail safe:** if something breaks, the safe thing happens. Here, a reply that nobody could check stays inside.
- **One door:** everything has to pass through a single place, so it is enough to guard that place.
