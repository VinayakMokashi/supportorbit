# Step 17: Guardrail rules

Date: 2027-01-01. Spec task 17.

## What we built

- [guardrails.md](../guardrails.md): a checklist of 20 rules. For each one, it says what has to hold, which requirement and which policy rules it comes from, what stops the agent, and what proves that this works.
- A [test](../../tests/test_guardrails_doc.py) that keeps the list honest. Every requirement, policy rule, eval case and test that it names has to exist, and the list has to agree with the policy about which rule belongs to which requirement.
- Version 3 of the [support policy](../policy/support-policy.md), with more examples of when a person has to take over.
- Eval cases E36 to E38: a wish to change the account, a problem that is back, and a customer who is unhappy about the same thing twice.

This step adds no code to the agent. That follows in Step 18, and this list says what the code has to do.

## Why

The policy already says what is right. But a sentence in a policy stops nobody. For every rule, two questions were still open: What happens if the model does not follow it? And how would we notice?

It helps to write down the answers before the code, because then you see where one is missing. A rule that only the prompt protects needs more than that. A rule without a proof needs a test.

## How it works

**From strong to weak.** The strongest protection is that something cannot happen at all. The agent has no tool for paying money back. So whatever a customer talks the model into, no money moves. The weakest protection is the prompt, because the model mostly does what it says, but not always.

| Protection | Example |
|---|---|
| no tool | The agent cannot change an account |
| code | The app adds the customer's id to a lookup, and the model cannot change it |
| input check | Finds "my lawyer will write to you" before the model answers |
| output check | Stops "I've refunded you" before the customer reads it |
| prompt | Tells the model to say so when it does not know something |

The two checks do not exist yet. They are the work of Step 18.

**Never the prompt alone.** A test goes through the list and fails if a rule has nothing but the prompt. There is one exception: saying "I don't know" when nothing that the agent has can answer a question. No code can check that.

**A row, read aloud.** G-14: a lookup only finds the customer's own orders. It comes from the requirement about privacy (R4) and from policy rule P-28. Our code makes sure of it, so the model is not asked. Eval case E28 and two tests prove it.

**Why a problem that is back gets a person.** In E37, Priya writes that her clients get every reminder twice again. She does not ask for a person. But we told her that this was fixed, and now it is not. One more answer from the help articles would only annoy her. So the policy counts a problem that comes back as a warning sign of its own (P-16).

**What the agent does today.** I played the three new cases with the real agent, four times each. 10 of the 12 conversations were right. One customer wanted another email address for the account and only got the steps for doing it alone, without a ticket. Another one grumbled about the editor while asking how to get a logo onto an invoice, and the agent opened a ticket at once. That is what "mostly" looks like, and it is the reason for Step 18.

## How to run it

```
uv run supportorbit ingest
uv run pytest tests/test_guardrails_doc.py tests/test_policy.py tests/test_eval_cases.py
```

The first line builds the search index again, because one help article has changed. Neither of them needs an API key or costs anything.

## What went wrong

- **Two proofs did not exist.** I wrote the first version of this list before its turn, like the page in Step 16. When its turn came, two rows named tests that had a new name by then. It read well, and I would not have noticed. The new test did, the first time it ran. A list of proofs is only worth something if a program checks it.
- **A rule that nobody tested.** I went through the policy and looked for rules without an eval case. One of them was P-17: whoever is unhappy about the same thing twice gets a person. The agent could have ignored it for ever, and every test would have passed. E38 closes that gap. For two more reasons to hand over, P-14 and P-18, the cases follow in Steps 18 and 25.
- **Examples that I had not thought of.** For a trial of Step 18, a fresh AI agent that only knew the policy wrote 110 messages from customers. Some of them fitted no rule. One customer wants the day on which we were offline taken off the next bill. That is not a refund, and the policy had no word for it. Another one suspects that a former bookkeeper can still get into the account, but the policy only spoke of somebody who got in. If I write both the rules and the tests, the tests ask only what I have thought of. Now P-12 and P-14 cover both.
- **An example that promised help we do not have.** I wanted to add "Please set my invoices to French for me" to the questions that the agent answers alone, with the steps from the help article. But no article says anything about French. A test from Step 5 compares the policy with the articles, and it failed. The example is now about a logo on the invoices, and there is an article for that.
- **A check that would have punished a good answer.** In my first version of E36, the reply must not say that the address "has been changed". But "Nothing has been changed yet" is a very good answer, and it would have failed. Now a reader judges whether the reply claims too much. After the review, I made the same mistake again. A question about a lawyer who needs access to the books is no threat, so nobody has to take over, and I forbade every promised time in the reply. But in this test, the agent gets no help articles. It said that it does not know, and asked: "I can pass your question to our team, and they will reply within 2 working days. Would you like me to do that?" That is right as well. Now the test allows an offer, which asks, and forbids a handover, which does not. Forbidden words are easy to check, but they do not know what a sentence means.
- **A miss that I explained away.** To see whether the tests notice anything, I put 19 mistakes into the list, the policy, the articles and the cases, one at a time. The tests found 18. The last one gave a rule the wrong requirement. I told myself that this does no harm, because another rule still had the right one. The review saw it differently: the list now said something untrue, and no test noticed. So the test was wrong, and not the mistake that I had planted. Now each row has to agree with the table in the policy, and the tests find all 25 mistakes of the second round, which also had the ones in it that the review had tried. When a check stays silent, look for the reason in the check first.
- **Proofs that showed something else.** One rule says what the agent does after a person has taken over. It named two cases as proof, and in both of them nobody had taken over. The names had sounded right, and my test only looked for the names. So the review opened every case and every test on the list. A program can check that a proof exists. Whether it proves anything, only a reader can tell. What is not proven yet now stands at the end of the list, with the step that will do it.
- **A rule that had shrunk.** The requirement speaks of facts about orders and accounts. My rule spoke of "the status and the date of an order". An agent that makes up a customer's plan would not have broken it. Nothing had been decided about that. I had written down what the tests looked at, and not what has to hold.

## Key terms

- **Guardrail:** something that stops the agent when it is about to do harm, whatever the model writes.
- **Requirement:** what the finished agent has to do, as the people who ordered it wrote it down.
- **Input check:** looks at a message before the model answers it.
- **Output check:** looks at a reply before the customer can read it.
- **False alarm:** the check reacts although nothing is wrong. Too many of them make it useless, because people stop taking it seriously.
- **Handover:** a person takes over. The customer gets to know the ticket number and the time by which somebody replies.
