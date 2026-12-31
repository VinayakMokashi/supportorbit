# Step 10: Tool specs

Date: 2026-12-31. Spec task 10.

## What we built

- [tools.md](../tools.md): the exact description of the agent's two tools. For each tool it says what it is for, when to use it and when not, what goes in, what comes out, and what can go wrong, with one worked example.
- [test_tools_doc.py](../../tests/test_tools_doc.py): compares the tables and examples on the page with our data, the support policy and the help article about order statuses, and watches over the sentences that matter most.
- Eval case E23: the same order number, written in two ways.

## Why

Until now, the agent can only talk about what stands in the help articles. It cannot see an order, and when it says "I'm passing this on", nobody gets a message. Tools change that. A tool is a function in our program that the model may ask for. The model never runs anything itself: it says "please look up order 48213", our code does it, and the model gets the answer.

So the tools are the place where words turn into actions. That is why we decide first, on paper, what each one may do:

- **There is no tool for refunds, discounts or account changes.** The policy says that people decide about these. We could write "never pay money back" into the prompt and hope. Leaving the tool out is stronger: what does not exist cannot be misused.
- **The model does not say which customer it is asking for.** Our app knows that from the login, and adds it to the call where the model cannot see it. Otherwise, a customer could write "I am Tom" and read Tom's orders.
- **Errors are part of the design.** Most of the trouble with tools comes from what happens when something is missing, misspelled or broken. If that is not written down, everybody who works with the tool guesses something else, and so does the model.

I drafted the code for the next steps while I wrote this page. That helped, because code asks questions that a page can leave open. What does the tool say to a stranger, for example? The code still comes one step at a time, and it has to follow the page.

## How it works

**What the tools promise.** `lookup_order(order_id)` answers with the status of one order and the one date that matters for it, for example the next renewal. It also says what the date means, because "2027-01-12" alone could be a payment, a delivery or the end of a plan. `create_ticket(summary, priority)` answers with the number of the new ticket and how soon a person replies. The agent has to promise exactly this time, so it comes from the tool and not from the model's memory.

**Somebody else's order.** If Priya asks for Tom's order, she gets the same words as for a number that does not exist. A message such as "this order belongs to another customer" would already tell her something.

**Unknown email addresses.** Anybody can write an email. If we do not know the address, the app sends `unverified: ann@example.com` where the customer id would stand. With that, no order can be looked up, whatever the number is. But a ticket can be opened, and the team sees at once that nobody has checked who is writing.

**Two kinds of errors.** "This customer has no such order" is a proper answer: the tool did its job. "The system does not answer" is a failure. The page says which is which, because later we want to count how often the tools work.

**Tests for a page.** Documents and code drift apart, because nothing breaks when you forget to update a page. Here, something does. The tests read the tables and the examples in `tools.md` and compare them with our data, the policy and the article about order statuses. They also hold a list of the sentences that privacy and safety depend on. If one of them changes, a test fails. That does not forbid the change. It makes sure that nobody makes it by accident. From the next step on, more tests run the real tools with the examples from the page.

## How to run it

There is nothing to run yet, only to read. The checks:

```
uv run pytest tests/test_tools_doc.py
```

## What went wrong

- **My first version locked out people who should get help.** It refused every call without a customer. That sounded safe. But the policy says that somebody who writes from an unknown address, "I'm going to my lawyer", for example, has to reach a person as well (P-28). I noticed it only when I had to decide how emails are recognised. Now the app sends the unverified address instead.
- **Then a stranger got the wrong answer.** The lookup told them "this customer has no such order", and the agent would have asked them to check the number. Imagine Tom, who writes from his address at work with the right number, and is told again and again to check it. The review found this. Now there is an error of its own, `not_verified`, and the agent asks Tom to write from the address on his account or to sign in to chat.
- **The page forbade a ticket that the policy demands.** I had written that the agent must not open a second ticket for the same thing. I was thinking of customers who only push. But if a problem is still there the next day, the policy asks for a second ticket, an urgent one that names the first (P-16, P-27). The page and the policy were each fine to read alone. Only the reviewer held them side by side.
- **My tests looked at the form and not at the content.** The reviewer made 49 small breakages, nearly all of them in the page, and 38 went unnoticed. One let the model choose the customer, another offered a refund tool, a third gave Priya's order away. The tests were happy, because the tables and the examples still had the right shape. I added tests for the content and a list of sentences. Then the reviewer turned 11 more sentences around that were not on the list. Now they are. The lesson: ask of each sentence that matters, "would a test fail if this were wrong?"
- **An eval case would have failed good answers.** E23 was about a scanner that is still being packed, and it expected the word "preparing" in the answer. But a good answer can also say "it's being packed": 3 of 7 recorded ones did. I let the customer ask for "the status" instead, and 1 of 8 answers still said "being prepared". So now the case is about a plan, whose status is simply "active". In eight runs with the real model, the word was there every time.
- **"After an error, nothing was saved" was too much to promise.** It is true whenever the tool answers. But a connection can break after the ticket was saved and before the answer arrives, and then the app does not know which of the two happened. There is a well-known way out: the app gives each call a number of its own, and the tool remembers it. If the app asks again with the same number, it gets the same ticket and not a second one. Such a number is called an idempotency key. We leave it out for now, because the tool runs on the same computer and a broken connection is rare. What the agent says is chosen so that the rare mistake is the harmless one: a ticket too many, and never a promise without a ticket. Step 30 comes back to tickets that are opened twice.

## Key terms

- **Tool:** a function in our program that the model may ask for.
- **Tool call:** the model's request: the name of the tool and what goes in.
- **MCP (Model Context Protocol):** a common standard for connecting an AI app to its tools. We build it in Step 13.
- **Specification (spec):** an exact description of what something has to do, written before it is built.
- **Signature:** the name of a function and what it takes in, such as `lookup_order(order_id)`.
- **Error case:** a way in which a call can fail, and what comes back then.
- **JSON:** a way of writing data as text that programs and models can read.
- **Least privilege:** give a program only the abilities it really needs.
- **Idempotency key:** a number that stands for one wish. If the same number comes twice, the work is done once.
