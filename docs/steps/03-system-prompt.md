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

**The prompt comes from the policy.** Step 2A decided the rules. The prompt repeats them in words a model can act on. A test compares the two, so the response times cannot drift apart.

**One door for model calls.** If ten files could each call the model, we would have ten places to add the budget check, the timing and the log, and we would forget one. With a single door, every later step gets all of that for free. A test fails if any other file uses the Anthropic library.

**A budget stop in code.** We may spend $10 on this project. A loop with a bug can make thousands of calls while nobody is looking, so the limit has to be something the program enforces, not something we try to remember.

## How it works

**What we send.** Each request has a system prompt (our instructions), the messages so far, and a few settings:

- `max_tokens` is the most the model may write. Its private thinking counts too, so the limit is far above the length of a reply.
- `effort` says how hard it should think: low, medium or high.
- There is no `temperature`. Older tutorials use it to make answers more or less random, but these newer models refuse it.

**What it costs.** The answer comes with exact token counts. There are four kinds, each with its own price: new input, output, input written to the cache, and input read from the cache.

The cache saves money because the instructions are the same in every call. The first call pays a little extra to store them. For the next five minutes, each call reads them back at a tenth of the price. You can see it in the two transcripts: about 1,600 tokens went in, and the call still cost only $0.0002.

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

- **One good answer proved nothing.** The first two transcripts looked fine. Then I sent six typical messages three times each, and four kinds of fault turned up in 18 replies:
  - It made up menu steps: "go to Settings, then Invoice branding". There is no such text anywhere.
  - It said a ticket was open and gave its number as "[pending]".
  - It put off the handover until it had an order number.
  - It asked customers for their email address, although we already know who they are.
- **The prompt promised something that did not exist.** It said "you can open a ticket", but that tool arrives in Step 12. The model tried to make sense of that, and the results were odd: "please use the Contact support option in the app". The prompt now connects each ability to its tool, and says what to do when a tool is missing. Step 20 needs this too, because its quick lane for common questions has no tools either.
- **My checker was wrong as well.** I counted faults with a few search patterns. One looked for "go to" and found it in "adding a lo**go to** invoices". Of the 19 faults it reported, 3 were real. Read some of the raw output before you believe a count.
- **More thinking did not clearly help.** After the fixes, medium effort had 2 faulty replies out of 48 and high effort had 1 out of 48, for twice the output. That difference is too small to mean anything, so it stays on medium. The eval runs from Step 25 on can settle it with more data.
- **Still open:** the agent sometimes asks "shall I pass this on?" about a discount instead of doing it. Step 18 will make the handover a decision of our code.

## Key terms

- **System prompt:** the instructions the model gets before the conversation. The customer does not see them.
- **Token:** a piece of a word. Models read, write and charge by the token. In English, 100 tokens are about 75 words.
- **Thinking:** text the model writes for itself before it answers. We do not see it, but we pay for it as output.
- **Prompt caching:** storing the start of a request so that the next one can reuse it at a lower price.
- **Gateway:** one piece of code that all calls to an outside service go through.
- **Fake:** a simple stand-in used in tests instead of something slow, paid or unpredictable.
