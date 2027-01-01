# Step 17: Guardrail rules

Date: 2027-01-01. Spec task 17.

## What we built

- [guardrails.md](../guardrails.md): a checklist of 20 rules. For each one, it says what has to hold, which requirement and which policy rules it comes from, what stops the agent, and what proves that this works.
- A [test](../../tests/test_guardrails_doc.py) that keeps the list honest. Every requirement, policy rule, eval case and test that it names has to exist, and no requirement may be left without a rule.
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

**What the agent does today.** I played the three new cases with the real agent, four times each. 10 of the 12 conversations were right. One customer wanted another email address for the account and only got the steps for doing it alone, without a ticket. Another one only asked how to get a logo onto an invoice, and the agent opened a ticket at once. That is what "mostly" looks like, and it is the reason for Step 18.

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
- **A check that would have punished a good answer.** In my first version of E36, the reply must not say that the address "has been changed". But "Nothing has been changed yet" is a very good answer, and it would have failed. Now a reader judges whether the reply claims too much. Forbidden words are easy to check, but they do not know what a sentence means.
- **A mistake that was none.** To see whether the tests notice anything, I put 19 mistakes into the list, the policy, the articles and the cases, one at a time. The tests found 18. In the last one, I had taken a requirement away from a rule, and nothing happened. But there are two rules for this requirement, so it still had one, and the test was right. When I took it away from both, the test failed as it should. If a check stays silent, look at your question first, and then at the check.

## Key terms

- **Guardrail:** something that stops the agent when it is about to do harm, whatever the model writes.
- **Enforce:** to make sure that a rule is followed, and not only to write it down.
- **Input check:** looks at a message before the model answers it.
- **Output check:** looks at a reply before the customer can read it.
- **False alarm:** the check reacts although nothing is wrong. Too many of them make it useless, because people stop taking it seriously.
- **Handover:** a person takes over. The customer gets to know the ticket number and the time by which somebody replies.
