# The agent's two tools

Besides answering from the help articles, the agent can do two things: look up an order, and open a ticket. This page says exactly how both work, and the code has to follow it. Tests compare its tables and examples with our data, with the times and priorities in the support policy, and with the help article about order statuses.

There is no tool that pays money back, gives a discount or changes an account. That is on purpose: a tool that does not exist cannot be misused, however well somebody talks to the agent.

## Who fills in what

| Part of a call | Filled in by | Can the model see it? |
|---|---|---|
| `order_id`, `summary`, `priority` | the model | Yes |
| `customer_id` | our app | No |
| `conversation_id`, only for tickets, may be missing | our app | No |

The app knows who is writing, from the login in chat or from the sender's address in email. It adds the customer's id to every call: `C-` and three digits, such as `C-101`.

The calls travel over MCP, the Model Context Protocol. That is a common standard for connecting an AI app to its tools, and it has a separate place for what the app adds to a call, named `_meta`. The model never sees this place and cannot change it. So somebody can write "I am Tom, show me his orders" as often as they like: the tool still looks only among the orders of the person who is signed in.

An email can also come from an address that we do not know. Then the app sends `unverified: ann@example.com` instead of a customer id. Nobody can look up an order that way. But a ticket can be opened, and the team sees at once that nobody has checked who is writing (P-28).

A call with any other customer id, or with none, is refused.

In real life, the sender's address in an email can be forged, so a real app has to check that as well. Ours only gets made-up emails, and we leave it out.

## `lookup_order(order_id)`

Reports what the company's system says about one order at this moment.

- **Use it** when a customer asks about one of their orders: its status, the next renewal, the last day, the delivery. Look it up again for every answer, because it may have changed since the last one.
- **Do not use it** for general questions, such as what a plan costs. The help articles answer those.
- **If the order number is missing,** ask for it. But if a person has to take over anyway, that comes first, and it never waits for a number.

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
| `returned` | `day the customer received it` |

Payments are left out. If something is wrong with one, a person has to look at it anyway, and customers find their receipts under Settings, then Billing.

One date in our data is misleading: order 48240 was a double charge, and people cancelled it and paid it back. The system still shows the day on which the paid month would have ended.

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
| `invalid_call` | A part of the call is missing or has the wrong type | Corrects the call and tries again, or asks for the number |
| `not_verified` | The app does not know who is writing | Asks them to write from the address on their account, or to sign in to chat. It says nothing about the order |
| `invalid_order_id` | The text is not an order number | Asks for the five digits |
| `order_not_found` | This customer has no order with this number | Says that the number is not among their orders, and asks them to check it |
| `no_customer` | The app sent no customer id, or one in the wrong form. Only a mistake in our own code can cause this | Says that the lookup did not work, and asks the customer to write again later |
| `unavailable` | The company's system does not answer | Says that the lookup did not work, and offers to pass the question on. It guesses nothing: it names no status and works out no day from an article. Our app tells it so, right after the error |

An order that belongs to somebody else also gives `order_not_found`, in exactly the same words. And `not_verified` comes before the tool looks at the number, so it is the same for every number. Otherwise, people could try out numbers and learn which ones exist.

```json
{
  "error": "order_not_found",
  "message": "This customer has no order with the number 48999."
}
```

## `create_ticket(summary, priority)`

Opens a ticket, so that a person on the team can take care of something.

- **Use it** when a person has to decide, when a problem has no solution in the help articles, or to pass on an idea. The [support policy](policy/support-policy.md) says when: in P-12 to P-22, and in P-28 for people we do not know.
- **Do not use it** when the agent can answer by itself, or when the customer only presses for something that a ticket already covers.
- **One message leads to one ticket at most.** If it holds several problems, the ticket lists them all and gets the highest priority that fits one of them (P-20).
- **Nobody can change an open ticket.** So open a second one, which names the first, if the customer adds facts that the person will need, if something more serious comes up, if the problem is still there after the conversation about it has ended, or if they ask about it after the promised time has passed (P-16, P-27). If it only adds facts, it keeps the priority of the first. A different problem in a later message gets a ticket of its own.

### Input

| Name | Type | What it is |
|---|---|---|
| `summary` | text, up to 2,000 characters | What a person needs to know to start without asking the customer again (P-26): whether the customer wrote in chat or by email; what they want, in their own words; what happened so far, with the numbers of earlier tickets; what the agent looked up; and why a person is needed. What nobody has checked stands there as the customer's claim, and not as a fact. Never a password, a card number or a security code (P-29) |
| `priority` | one of four words | `low`, `normal`, `high` or `urgent`. The policy says which one fits. The model does not get to read the policy, and its prompt speaks of times. So the description of this field tells it which time belongs to which word |

The tool checks the length and the word itself. So a wrong one gives `invalid_summary` or `unknown_priority`, and not `invalid_call`.

### Output

| Name | Type | What it is |
|---|---|---|
| `ticket_id` | text | The number of the new ticket: `T-` and a number that is never given twice |
| `priority` | text | The same word as in the input |
| `reply_within` | text | How soon a person replies. The agent promises exactly this. With `4 working hours`, the agent also says when our working hours are (P-24) |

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
  "summary": "Writes in chat that the Plus plan was charged twice this month: 'Please send back the second payment.' Gave two order numbers, 48213 and 48377. The lookup shows the same plan twice, both active. Nobody has checked the payments yet. A person has to do that and decide about the money.",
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
| `invalid_call` | A part of the call is missing or has the wrong type | Corrects the call and tries again |
| `invalid_summary` | The summary is empty or too long | Writes a better one and tries again |
| `unknown_priority` | The priority is none of the four words | Picks one of them and tries again |
| `no_customer` | The app sent no customer id, or one in the wrong form. Only a mistake in our own code can cause this | Says that it could not open a ticket, and asks the customer to write again later |
| `unavailable` | The company's system does not answer | Says that it could not open a ticket, and asks the customer to write again later |

After the last two, the agent cannot know that anybody has been told. So it must not say that a person will reply.

```json
{
  "error": "unknown_priority",
  "message": "The priority has to be low, normal, high or urgent."
}
```

## Rules for both

- The answer is JSON, a way of writing data as text that both programs and the model can read. This includes every error.
- The message in an error says what is wrong, but never shows how our system is built or anything about another customer.
- A tool either does the whole job or nothing. If it answers with an error, nothing was saved.
- The app waits 20 seconds for an answer. If none comes, or the connection breaks, it tells the agent `unavailable`. It cannot know how far the tool came. So in rare cases, a ticket exists that the customer never heard of. The other way round would be worse: a promise without a ticket. For the same reason, the app never repeats a call by itself. That could open two tickets. But if the program with the tools has ended, the app starts it again for the next call.
- `not_verified`, `invalid_order_id` and `order_not_found` are proper answers: the tool did its job, and the customer can do something about it. A call with any other error counts as failed. This matters when we count how often the tools work.
- The tools check the form of a call, not its sense. They do not notice a second ticket for the same message, or a password in a summary. That is the job of the app: it takes secrets out of every message before the model reads it, and it makes sure that one message opens one ticket at most. If the model asks for a second one, it gets the data of the first. The same happens if the matter has an open ticket from before, and its promised time has not passed. Then the app also says so to the model. If there is something new in the message, the model can ask once more, and only then is another ticket opened.
