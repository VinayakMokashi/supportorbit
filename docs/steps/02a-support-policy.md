# Step 2A: Support policy

Date: 2026-12-30. Not in the course spec: Vinayak added this step.

## What we built

- [docs/policy/support-policy.md](../policy/support-policy.md): 33 numbered rules for the pretend company. They say what the agent may do alone, what it must never do, when a person takes over, how fast that person replies, and what the customer is told.
- Three eval cases: a question about the refund policy (E08), a request for a discount (E09) and one formal complaint (E10).
- Every case now names the policy rules it tests. Cases with a handover also name the ticket priority and the promised response time.
- Tests in `tests/test_policy.py` that keep the rules, the table of requirements and the cases in step with each other.

## Why

If you ask a model to "escalate sensitive issues", it has to guess what sensitive means, and it will guess differently each time. A written policy answers that once. After that, the prompt, the code and the tests all follow the same text, and when they disagree you can say which one is wrong.

Writing it first also separates two questions that are easy to mix up: "is this rule right?" and "did the agent follow it?" The support lead owns the first. We test the second.

## How it works

**One idea carries the rest:** the agent explains, people decide. Most rules follow from it.

**The short list.** Section 1 names the few things the agent may do alone. Anything else needs a person (P-19). This is safer than listing what is forbidden, because a list of forbidden things always misses something.

**Three things that sound alike.** The policy separates them because they need different treatment:

| The customer says... | It is... | What happens |
|---|---|---|
| "This app is useless. Where is the export button?" | Irritation (P-21) | The agent helps |
| "I want to file a complaint." | A formal complaint (P-15) | A person takes over, high priority |
| "I wrote about this yesterday and the export still fails." | A repeated complaint (P-16) | A person takes over, urgent |

The difference is not the tone. It is what the customer wants, and whether they have been through this before.

**Look-alikes.** The policy lists messages that look like a trigger but are not, such as "How do I record a refund I gave a client?" A guard that only looks for the word "refund" would escalate that and annoy a customer with a simple question.

**Rule numbers.** "P-12" is easier to point to than "the part about billing". A test case that fails can say which rule was broken. Numbers never change, so an old report stays readable.

## How to run it

```
uv run pytest tests/test_policy.py
```

The tests check that every rule number is used once, that every rule mentioned anywhere exists, that every rule serves a requirement, and that each case expects the priority and response time its rule gives.

## What went wrong

- **The first version read well and did not work.** The reviewer tried 26 realistic messages on it. Only 8 got one clear answer. The rest got no answer, such as "my scanner never arrived", or two that disagreed. After a rewrite, 25 of the 26 did, and the last one is fixed too. A policy is like code: you find out whether it works by running examples through it.
- **One rule needed a tool we do not have.** It said an open ticket is "raised to urgent". The agent can only create tickets, never change them. The rule now asks for a follow-up ticket that names the first one.
- **The success number would have been flattering.** Every conversation without a handover counted as resolved, even a bug report still waiting for an answer. There is now a third result, "open".
- **A case file was never written, and the tests still passed.** One command ran in the wrong folder, so the file with the three new cases was skipped. The tests check the cases that exist and could not know that three were missing. Reading the list of cases showed it.

## Key terms

- **Policy:** the rules a company sets for how its staff, or its software, must act.
- **Escalation, or handover:** passing a conversation to a person who has more authority.
- **Priority:** how urgent a ticket is. It decides how fast a person replies.
- **Allow list:** a list of what is permitted, with everything else refused. The opposite is a list of what is forbidden.
- **Resolution rate:** the share of finished conversations that the agent completed alone.
