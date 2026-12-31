# Step 10: Tool specs

Date: 2026-12-31. Spec task 10.

## What we built

- [tools.md](../tools.md): the exact description of the agent's two tools, written before any code. For each tool it says what it is for, when to use it and when not, what goes in, what comes out, and what can go wrong, with one worked example.
- [test_tools_doc.py](../../tests/test_tools_doc.py): checks that the examples are valid, that they have exactly the fields from the tables, and that the page agrees with our data and the support policy.
- Eval case E23: the same order number, written in two ways.

## Why

Until now, the agent can only talk about what stands in the help articles. It cannot see an order, and when it says "I'm passing this on", nobody gets a message. Tools change that. A tool is a function in our program that the model may ask for. The model never runs anything itself: it says "please look up order 48213", our code does it, and the model gets the answer.

So the tools are the place where words turn into actions. That is why we decide first, on paper, what each one may do:

- **There is no tool for refunds, discounts or account changes.** The policy says that people decide about these. We could write "never pay money back" into the prompt and hope. Leaving the tool out is stronger: what does not exist cannot be misused.
- **The model does not say which customer it is asking for.** Our app knows that from the login, and adds it to the call where the model cannot see it. Otherwise, a customer could write "I am Tom" and read Tom's orders.
- **Errors are part of the design.** Most of the trouble with tools comes from what happens when something is missing, misspelled or broken. If that is not written down, everybody who works with the tool guesses something else, and so does the model.

## How it works

**What the tools promise.** `lookup_order(order_id)` answers with the status of one order and the one date that matters for it, for example the next renewal. It also says what the date means, because "2027-01-12" alone could be a payment, a delivery or the end of a plan. `create_ticket(summary, priority)` answers with the number of the new ticket and how soon a person replies. The agent has to promise exactly this time, so it comes from the tool and not from the model's memory.

**Somebody else's order.** If Priya asks for Tom's order, she gets the same words as for a number that does not exist. A message such as "this order belongs to another customer" would already tell her something.

**Unknown email addresses.** Anybody can write an email. If we do not know the address, the app sends `unverified: ann@example.com` where the customer id would stand. No order belongs to that name, so nothing can leak. But a ticket can be opened, and the team sees at once that nobody has checked who is writing.

**A document that cannot go stale.** Documents and code drift apart, because nothing breaks when you forget to update a page. Here, something does. The tests read the tables and examples in `tools.md`. From the next step on, they also run the real tools with the examples from the page and compare the answers.

## How to run it

There is nothing to run yet, only to read. The checks:

```
uv run pytest tests/test_tools_doc.py
```

## What went wrong

- **My first version locked out people who should get help.** It refused every call without a customer. That sounded safe. But the policy says that somebody who writes from an unknown address, "I'm going to my lawyer", for example, has to reach a person as well (P-28). I noticed it only when I thought about how emails will be recognised in Step 14. Now the app sends the unverified address instead.
- **"After an error, nothing was saved" was too much to promise.** It is true whenever the tool answers. But a connection can break after the ticket was saved and before the answer arrives. Then the app hears nothing, and no trick can tell it which of the two happened. The page now says so. What the agent tells the customer is chosen so that the rare mistake is the harmless one: a ticket too many, and never a promise without a ticket.

## Key terms

- **Tool:** a function in our program that the model may ask for.
- **Tool call:** the model's request: the name of the tool and what goes in.
- **Specification (spec):** an exact description of what something has to do, written before it is built.
- **Signature:** the name of a function and what it takes in, such as `lookup_order(order_id)`.
- **Error case:** a way in which a call can fail, and what comes back then.
- **JSON:** a way of writing data as text that programs and models can read.
- **Least privilege:** give a program only the abilities it really needs.
