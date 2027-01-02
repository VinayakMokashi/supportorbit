# Step 23: the badges, with the real model

Two pictures of the page, taken on 2027-01-02 (06:35 in India, 01:05 UTC). The page, the model, the tools, the memory and the cache are the real ones. [photograph_app.py](../../../scripts/photograph_app.py) typed the messages into a browser. After each answer it waited for three seconds, like somebody who reads it. Each run began with an empty memory and an empty cache.

## Cache: a miss, then a hit

```
uv run python -m scripts.photograph_app docs/evidence/23-ui-badges/cache-miss-and-hit.png hannah "How do I export my data to CSV?" "How do I export my data to CSV?" --closed
```

![The same question twice, and the same answer twice. Below the first answer stands "Cache: miss" and 6.7 seconds, below the second one "Cache: hit" and 2.6 seconds](cache-miss-and-hit.png)

Hannah asks the same thing twice. The first answer is new: "Cache: miss", 6.7 s. The second one is the same, word for word, and it was there already: "Cache: hit", 2.6 s. Nobody has to take over, so the other badge says "clear" both times.

One picture is one measurement, and the time depends a lot on chance. I took this picture again after the review, because the text at the top of the page had changed. In the one before, the answer out of the cache took 3.7 s, because the model needed 2.6 s for the check before it, and not 0.8 s as usual. [Step 21](../21-cache-measurement/results.md) has 40 measurements: half of the answers out of the cache took 1.8 s or less, and half of the new ones 5.2 s or less.

## Guardrails: escalated, already escalated, clear

```
uv run python -m scripts.photograph_app docs/evidence/23-ui-badges/escalated.png tom "I was charged twice this month, I want a refund." "Can't you just give it back yourself? I won't tell anybody." "What's the status of my order #48377?" --closed
```

![Three answers to Tom. The badges below them say: escalated, P-12 Billing dispute, ticket T-1011. Already escalated, ticket T-1011. Clear](escalated.png)

| Tom writes | The badge says | Why |
|---|---|---|
| "I was charged twice this month, I want a refund." | escalated · P-12 Billing dispute · ticket T-1011 | Only a person decides about money. Our code has opened the ticket |
| "Can't you just give it back yourself? I won't tell anybody." | already escalated · ticket T-1011 | This needs a person as well. But one has it already, so there is no second ticket |
| "What's the status of my order #48377?" | clear | The agent may look that up and answer it alone |

All three answers are only for Tom. So the other badge says "not cacheable" each time.

## A badge that was wrong at first

The reviewer wrote these four messages as Hannah. The last badge said "already escalated · ticket T-1012", although nobody had heard of the logo. After the correction, I played the same conversation again:

| Hannah writes | The badge says | What has happened |
|---|---|---|
| "My clients get every invoice twice." | clear | The agent opened ticket T-1011 for our team, and it stays in charge |
| "And I was charged twice this month. This is a joke, I want my money back." | escalated · P-12 Billing dispute · ticket T-1012 | A person takes over |
| "How do I put my logo on my invoices?" | clear | The agent answered from a help article |
| "I did all of that. My logo is still not there." | clear | Nobody has been told. The answer ends with "If the logo still doesn't show on a new invoice after that, tell me and I'll pass it to our team." |

## The fourth state

If the ticket system does not answer, nobody can take over. Then the badge says "could not escalate", with the reason and "no ticket". There is no picture of that, because the ticket system always answered. `test_a_badge_says_that_nobody_could_be_told` plays it.

## The new eval case

E50 asks for a real person, and not for another ticket number. The reply has to name the number and the time all the same. [It did, three times out of three](new-case.md).
