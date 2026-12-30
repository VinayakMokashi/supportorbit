# Step 3: System prompt

Date: 2026-12-30. Spec task 3.

## What we built

- [system_prompt.md](../../src/supportorbit/prompts/system_prompt.md): the agent's instructions. Who it is, how it writes, what it may do, when a person takes over, and how it stays honest.
- [llm.py](../../src/supportorbit/llm.py): the one place in our code that calls a model.
- [spend.py](../../src/supportorbit/spend.py): works out what each call cost, writes it down, and refuses new calls when the budget is used up.
- Two small scripts: `run_prompt.py` sends one message and saves the conversation, `book_spend.py` moves a step's costs into the ledger that is in git.
- Two transcripts from the real model: [a calm question](../evidence/03-system-prompt/calm-question.md) and [an angry customer who was charged twice](../evidence/03-system-prompt/angry-double-charge.md).
- Two eval cases: a question about tax (E11), and an annoyed customer with a routine question (E12).

## Why

**The prompt comes from the policy.** Step 2A decided the rules. The prompt repeats them in words a model can act on. Tests compare the two, so a reason to hand over always stands under the response time the policy gives it.

**One door for model calls.** If ten files could each call the model, we would have ten places to add the budget check, the timing and the log, and we would forget one. With a single door, every later step gets all of that for free. A test fails if any other file uses the Anthropic library.

**A budget stop in code.** We may spend $10 on this project. A loop with a bug can make thousands of calls while nobody is looking, so the limit has to be something the program enforces, not something we try to remember.

## How it works

**What we send.** Each request has a system prompt (our instructions), the messages so far, and a few settings:

- `max_tokens` is the most the model may write. Its private thinking counts too, so the limit is far above the length of a reply.
- `effort` says how hard it should think: low, medium or high. We use high. The numbers are below.
- There is no `temperature`. Older tutorials use it to make answers more or less random, but these newer models refuse it.

**What it costs.** The answer comes with exact token counts. There are four kinds, each with its own price: new input, output, input written to the cache, and input read from the cache.

The cache saves money because the instructions are the same in every call. The first call pays a little extra to store them. For the next five minutes, each call reads them back at a tenth of the price. That is why a call with 2,400 tokens of input costs only about $0.0003.

**Where the numbers go.** Each running program writes to its own file in `var/spend/`, so two programs never write over each other. At the end of a step, the costs are added up and moved to `docs/spend-ledger.csv`. Before each call, the code adds both together. From $7 it warns. From $9.50 it refuses.

**Testing without paying.** Most tests use a fake client: an object that looks like the real one, plays back answers we prepared, and remembers what it was asked. That is how we can test "the budget is used up" without using it up. The few tests that need the real model are marked `live` and only run when asked.

## How to run it

```
uv run python scripts/run_prompt.py "I was charged twice this month!"
uv run pytest
uv run pytest -m live
```

The first and the last call the real model and cost less than a cent.

## What went wrong

**One good answer proved nothing.** The first two transcripts looked fine. Then I sent six typical messages three times each, and four kinds of fault turned up in 18 replies: it made up menu steps, gave a ticket number as "[pending]", put off the handover until it had an order number, and asked for an email address it did not need. A model answers differently each time, so one try tells you what it can do, not what it usually does.

**A better-sounding prompt made it worse.** The reviewer found two lines that contradicted each other. My first fix read well and removed the contradiction. In the next run, the agent asked for permission every time someone said "cancel my plan", which it had handled correctly before. Only measuring showed it.

**My first test of effort was too easy.** On six simple messages, medium and high effort did equally well, and I nearly settled on medium. On six harder ones it looked very different:

| Effort | Replies with a fault | Typical waiting time | Cost per reply |
|---|---|---|---|
| low | 41 of 60 | 1.3 s | $0.00008 |
| medium | 24 of 60 | 2.0 s | $0.00016 |
| high | 7 of 60 | 3.8 s | $0.00032 |

Mistakes here are about money and lawyers, so two more seconds are worth it. If a comparison shows no difference, ask whether the test was hard enough to show one.

**One example did more than another rule.** The weak spot at high effort was the discount request. The prompt already said "do not ask whether they would like it". Adding one sample reply brought the four hardest situations to 0 faults in 40 replies.

**My checker was wrong too.** I counted faults with search patterns. One looked for "go to" and found it in "adding a lo**go to** invoices": of the 19 faults it reported, 3 were real. It also missed things that only reading showed, such as advice not to reverse a payment through the bank.

**The review found holes that my tests did not:**

- "How do I give my lawyer access to my books?" would have gone to a person as a legal threat.
- Eval runs could have slipped past the budget stop, because the spend log would have moved with their databases. It now has one fixed place.
- If the ledger was open in Excel, booking a step's costs would have failed halfway and lost them. Now nothing moves until everything that can fail has succeeded.

**Where it stands:** in the last full round, 27 kinds of message were sent five times each. One of the 135 replies had a real fault, made-up steps for resetting a password. The help articles in Step 5 should fix that. The eval runs from Step 25 on will measure all of this properly.

**Known gap:** if a call times out, the library tries again by itself, and we may pay for an attempt that never reaches our log. That would be fractions of a cent. The Claude Console always shows the true amount.

## Key terms

- **System prompt:** the instructions the model gets before the conversation. The customer does not see them.
- **Token:** a piece of a word. Models read, write and charge by the token. In our prompt, 100 tokens are about 60 words.
- **Thinking:** text the model writes for itself before it answers. We do not see it, but we pay for it as output.
- **Effort:** a setting that says how much thinking the model should do.
- **Prompt caching:** storing the start of a request so that the next one can reuse it at a lower price.
- **Gateway:** one piece of code that all calls to an outside service go through.
- **Fake:** a simple stand-in used in tests instead of something slow, paid or unpredictable.
