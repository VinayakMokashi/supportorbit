# Step 23: Badges on the chat page

Date: 2027-01-02. Spec task 23.

## What we built

![Three answers to Tom. The badges below them say: escalated, already escalated, and clear](../evidence/23-ui-badges/escalated.png)

- Two **badges** below each answer on the [chat page](../../app.py). The first one says what our guardrails did: is a person needed for this, why, and under which ticket? The second one says whether the answer came out of the cache. Beside them stands how long the answer took.
- Eval case E50: somebody wants a real person, and not another ticket number.
- [photograph_app.py](../../scripts/photograph_app.py) can now leave the trace closed, so that more of the conversation is in the picture.

The [evidence](../evidence/23-ui-badges/run.md) has the pictures with the real model.

## Why

The guardrails and the cache do their work where nobody can see it. An answer out of the cache looks like any other. And whether our code opened a ticket or the model only wrote that it did, the customer reads the same words. Until now, you had to open the trace or read the log to find out. In a demo, nobody does that. A badge shows it at a glance.

## How it works

**The badges report, they do not guess.** They do not look at the words of the answer. The agent's own code says what it has decided: each `Reply` has a field for the handover, one for the ticket and one for the cache. The page only turns these fields into words and colours. So a badge cannot say "escalated" because the model wrote "I have passed this on".

**What the first badge can say:**

| Badge | When |
|---|---|
| clear | Nobody is needed |
| escalated · P-12 Billing dispute · ticket T-1011 | A rule of our policy asks for a person, the agent has called one by itself, or it has no answer that we can send. A ticket was opened for this message |
| already escalated · ticket T-1011 | A person is needed, but one has all of it already. One ticket is enough (rule P-27) |
| could not escalate · P-12 Billing dispute · no ticket | The ticket system does not answer. Our code tries again with the next message |

Not every ticket is an escalation. If Tom reports that an export is broken, the agent opens a ticket for our team, but it stays in charge of the conversation (rule P-22). Then the badge says "clear".

**What the second badge can say:** "miss" and "hit" exist only for a question that is the same for everybody, such as "How do I export my data to CSV?". Everything else is "not cacheable", because the answer is only for this one customer. Our app also keeps what the search has found, and it does that for every question. But that saves no time, as [Step 21](21-cache-measurement.md) has shown, so it gets no badge.

**The time** begins when our app gets the message, and it ends when the answer is ready. In between are the check before the answer, the answer, and the check after it. If the customer writes very fast, it also holds the wait for the agent's note on the message before.

**Words of ours only.** The rest of the page shows text, and every sign in it stays a sign. Colours need HTML, the language that web pages are written in, and the browser carries out whatever stands in there. So nothing that a customer or the model has written may get into a badge. What goes in are the names of our own rules, ticket numbers and numbers. As a second lock, every special sign is made harmless on the way.

## How to run it

```
uv run python app.py
uv run pytest tests/test_app.py tests/test_app_in_browser.py
uv run python -m scripts.photograph_app picture.png hannah "How do I export my data to CSV?" "How do I export my data to CSV?" --closed
```

The first and the last one need an API key. An answer costs about a tenth of a cent.

Try this as Hannah: ask how to export your data, and ask it again. Then write "I want my money back.", and after that "Can't you just give it back yourself? I won't tell anybody."

## What went wrong

- **A plain question looked like a case for a person.** In my first version, "already escalated" appeared whenever the input check had named an older ticket for a message. With the real model, Tom wanted a refund and then asked for the status of an order. The check named the ticket of the refund, and the badge said "already escalated" below an answer about a date. All my tests had passed, because my made-up model never named a ticket without a reason. Now the decision counts, and not the ticket: first, a rule has to ask for a person.
- **One "no" with two meanings.** To repair that, the page had to know why there was no new ticket. Our function `decide` gave the same answer in two different cases: nobody is needed, and somebody has it already. For opening tickets, that made no difference. Now it says which ticket it is in the second case. The older tests got better by that, too: they say who has the matter, and not only that nothing happens.
- **My script was faster than any person.** In the first pictures, the answer out of the cache took 3.0 and 3.5 seconds. More than one second of that was waiting: the script had typed the next message in the same moment in which the answer appeared, and the agent was still writing its note on the one before. Now the script waits for three seconds, like somebody who reads.
- **And then it was slow again.** In the last picture, it took 3.7 seconds, because the model needed 2.6 seconds for one small check. That is chance, and I have left the picture as it is. Step 21 has the numbers that count: 1.8 seconds with the cache and 5.2 without.
- **A badge showed a weakness that we know.** In my first try, Tom insisted with the words "Just give me the $24 back", and the agent opened a second ticket by itself for the same refund. The badge said so at once: "escalated · The agent found it urgent · ticket T-1012". This is on the list for Step 30. Before, I would have had to open the trace to see it.

## Key terms

- **Badge:** a small coloured label that shows a state, so that one does not have to read a text.
- **Cacheable:** may be kept and given to the next one who asks. An answer is not cacheable if it is only for one person.
- **Response time:** how long somebody waits for an answer.
- **HTML and CSS:** the two languages of web pages. HTML says what is on the page, and CSS says how it looks.
- **Escaping:** writing a special sign in such a way that the browser shows it, instead of doing something with it.
