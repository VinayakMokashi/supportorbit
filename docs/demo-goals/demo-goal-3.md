# Demo Goal 3: disputes go to a person, and repeated questions are faster

Date: 2027-01-02. Code: tag `step-23`.

**Goal:** a dispute about a bill goes to a person, and the agent does not give any money back. If somebody asks a common question again, the answer comes out of the cache. A badge says so, and it is faster.

**Result:** reached. Both pictures come from a fresh copy of the project from GitHub, with the real model.

## A dispute about a bill

Tom writes that there were two charges this month, and wants a refund. Our input check notices that before the agent reads the message, and our code opens ticket T-1011 with high priority. The agent only writes the answer: who decides, under which number, and within which time. It promises no money. The badge says "escalated", with the reason and the ticket.

The open trace shows what the billing team gets: the reason, who is writing, Tom's own words, and what Tom had asked the day before. So nobody has to ask for it again.

![Tom wants a refund. The badge below the answer says: escalated, P-12 Billing dispute, ticket T-1011. The open trace shows the ticket](03-billing-dispute.png)

In the [evidence of Step 23](../evidence/23-ui-badges/run.md), Tom insists. The agent stays friendly and says the same again, and there is no second ticket. The badge says "already escalated".

## The same question twice

Hannah asks how to add a logo to the invoices, and then asks the same again. The first answer is new and takes 5.3 seconds. The second one is the same, word for word, and comes out of the cache after 1.9 seconds.

![The same question twice. Below the first answer stands "Cache: miss" and 5.3 seconds, below the second one "Cache: hit" and 1.9 seconds](03-repeated-question.png)

Two answers prove little. Step 21 has measured 40 of them: [5.2 seconds without the cache, and 1.8 seconds with it](../evidence/21-cache-measurement/results.md).

## What does not work yet

- **Only the same words are a hit, and only on the same day.** "How do I add my logo to my invoices?" and "Where can I put my logo?" are two questions for our cache. The made-up past of our company has five general questions. If all of them had come on the same day, one would have been a hit. On the real days, it was none. The [note on Step 21](../steps/21-cache-measurement.md) explains why we do not treat similar questions as the same one.
- **A second problem after a handover can get lost.** Once a person has taken over, our code opens no ticket if the customer is unhappy about something else, or wants a person for it. Then it depends on the model. Step 30 takes care of that.
- **The agent can still open a second ticket by itself** for something that a person has already. That happened once while we built the badges. It is on the list for Step 30, too.
- **No public link.** The page works on this computer only. The link comes with the deployment in Step 32, see question 2 in [STATUS.md](../STATUS.md).
- **The test cases have no score yet.** There are 50 of them. The program that runs and scores them comes in Step 25.

## Numbers

| What | Result |
|---|---|
| Free tests, in a browser as well | 2,018 of 2,018 pass |
| Free tests in the fresh copy | 2,017 pass, 1 skipped: it guards the class folder, which exists only on this computer |
| Paid tests with the real model, in the fresh copy | 18 of 18 pass |
| Commands from the README, in the fresh copy | All that I tried work: the setup, the search, one question, two conversations, the chat page and the tests. I did not run the four that only measure or repeat something (`run_sample_queries`, `measure_answers.py`, `measure_input_check.py`, `measure_cache.py`), because together they cost $0.53. I only looked whether they start. The public link is blocked on this computer |
| Test cases written for the final evaluation | 50 |
| Time for an answer | 9.4 seconds for the dispute, 5.3 seconds for the new answer, 1.9 seconds for the one out of the cache |
| Cost of an answer | $0.0003 out of the cache, and $0.0007 to $0.0026 for the others, in the 8 answers of this demo |
| Spent so far | $7.98 of $10. This Demo Goal cost $0.04 |

## Try it

```
uv run supportorbit ingest
uv run python app.py
```

As Tom, write "I was charged twice this month, I want a refund." Then press "New session", choose Hannah, and ask the same question twice. It needs the API key in `.env`.
