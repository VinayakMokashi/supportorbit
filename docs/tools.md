# The agent's two tools

Besides answering from the help articles, the agent can do two things: look up an order, and open a ticket. This page says exactly how both work. It was written before the code, so that the code has something to follow, and tests compare the two.

There is no tool that pays money back, gives a discount or changes an account. That is on purpose: a tool that does not exist cannot be misused, however well somebody talks to the agent.

## Who fills in what

| Part of a call | Filled in by | Can the model see it? |
|---|---|---|
| `order_id`, `summary`, `priority` | the model | Yes |
| `customer_id` | our app | No |
| `conversation_id`, only for tickets | our app | No |

The app knows who is writing, from the login in chat or from the sender's address in email. It adds the customer's id to every call, in a separate part of the message that MCP calls `_meta`. The model never sees this part and cannot change it. So somebody can write "I am Tom, show me his orders" as often as they like: the tool still looks only among the orders of the person who is signed in.

An email can also come from an address that we do not know. Then the app sends `unverified: ann@example.com` instead of a customer id. No order belongs to that name, so a lookup finds nothing. But a ticket can be opened, and the team sees at once that nobody has checked who is writing (P-28).

A call without a customer id is refused.

## `lookup_order(order_id)`

Reports what the company's system says about one order at this moment.

- **Use it** when a customer asks about one of their orders: its status, the next renewal, the last day, the delivery. Look it up again for every answer, because it may have changed since the last one.
- **Do not use it** for general questions, such as what a plan costs. The help articles answer those. If the customer gives no order number, ask for it.

### Input

| Name | Type | What it is |
|---|---|---|
| `order_id` | text | The order number: five digits. A `#` in front and spaces do not matter, so `48213`, `#48213` and `# 48 213` are the same order |

### Output

| Name | Type | What it is |
|---|---|---|
| `order_id` | text | The five digits, without anything else |
| `item` | text | What was ordered |
| `status` | text | One of the seven words below |
| `date` | text | The date that matters for this status, as year, month and day |
| `date_meaning` | text | What happens or happened on that date |

| `status` | `date_meaning` |
|---|---|
| `active` | `next renewal` |
| `payment failed` | `day the payment was due` |
| `cancelled` | `last day of the plan` |
| `preparing` | `expected delivery` |
| `shipped` | `expected delivery` |
| `delivered` | `day it arrived` |
| `returned` | `day it arrived` |

Payments are left out. If something is wrong with one, a person has to look at it anyway, and customers find their receipts under Settings, then Billing.

### Example

The model asks for:

```json
{"order_id": "#48213"}
```

The tool answers:

```json
{
  "order_id": "48213",
  "item": "Plus plan, monthly",
  "status": "active",
  "date": "2027-01-12",
  "date_meaning": "next renewal"
}
```

The days in our made-up data count from today, so you will see another date here.

### Errors

| `error` | When | What the agent does |
|---|---|---|
| `invalid_order_id` | The text is not an order number | Asks for the five digits |
| `order_not_found` | This customer has no order with this number | Says that the number is not among their orders, and asks them to check it |
| `no_customer` | The call does not say which customer it is for | Says that the lookup did not work. This is a mistake in our app |
| `unavailable` | The company's system does not answer | Says that the lookup did not work, and offers to pass the question on |

An order that belongs to somebody else also gives `order_not_found`, in exactly the same words. Otherwise, people could try out numbers and learn which ones exist.

```json
{
  "error": "order_not_found",
  "message": "This customer has no order with the number 48999."
}
```

## `create_ticket(summary, priority)`

Opens a ticket, so that a person on the team can take care of something.

- **Use it** when a person has to decide, when a problem has no solution in the help articles, or to pass on an idea. The [support policy](policy/support-policy.md) says when, in P-12 to P-22.
- **Do not use it** when the agent can answer by itself, or a second time for the same thing. One message leads to one ticket at most, even if it holds several problems.

### Input

| Name | Type | What it is |
|---|---|---|
| `summary` | text, up to 2,000 characters | What a person needs to know to start without asking the customer again: what they want, what happened so far, and what the agent looked up. Never a password or a card number |
| `priority` | one of four words | `low`, `normal`, `high` or `urgent`. The policy says which one fits |

### Output

| Name | Type | What it is |
|---|---|---|
| `ticket_id` | text | The number of the new ticket |
| `priority` | text | The same word as in the input |
| `reply_within` | text | How soon a person replies. The agent promises exactly this |

| `priority` | `reply_within` |
|---|---|
| `urgent` | `4 working hours` |
| `high` | `1 working day` |
| `normal` | `2 working days` |
| `low` | `5 working days` |

### Example

The model asks for:

```json
{
  "summary": "Was charged twice for the Plus plan this month and asks for the money back. Orders 48213 and 48377 are both active.",
  "priority": "high"
}
```

The tool answers:

```json
{
  "ticket_id": "T-1011",
  "priority": "high",
  "reply_within": "1 working day"
}
```

### Errors

| `error` | When | What the agent does |
|---|---|---|
| `invalid_summary` | The summary is empty or too long | Writes a better one and tries again |
| `unknown_priority` | The priority is none of the four words | Picks one of them and tries again |
| `no_customer` | The call does not say which customer it is for | Says that no ticket was opened. This is a mistake in our app |
| `unavailable` | The company's system does not answer | Says that no ticket was opened. It must not say that a person will reply, because nobody has been told |

```json
{
  "error": "unknown_priority",
  "message": "The priority has to be low, normal, high or urgent."
}
```

## Rules for both

- A tool either does the whole job or nothing. If it answers with an error, nothing was saved.
- If the connection breaks in the middle of a call, the app gets no answer and cannot know how far the tool came. It then tells the agent `unavailable`. So in rare cases, a ticket exists that the customer never heard of. The other way round would be worse: a promise without a ticket.
- The message in an error says what is wrong, but never shows how our system is built or anything about another customer.
- The answer is JSON, a way of writing data as text that both programs and the model can read.
