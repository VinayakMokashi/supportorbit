# Step 18: a flagged message opens a ticket by itself

Date: 2027-01-01, with the real model and the real MCP server.

## In the terminal

```
> uv run supportorbit ask "I was charged twice this month, I want a refund."
19:39:52 INFO V-12, message 1: P-12 Billing dispute. Opened ticket T-1012 (high) by itself.
I understand how worrying it is to see a charge you did not expect. Refunds are decided by our billing team, so I have passed this on to a person on the team under ticket T-1012. They will reply within 1 working day. Meanwhile, you can open Settings, then Billing, where every payment has a receipt that says what it was for [KB-06]. Please don't send your card number or security code in your reply. Since this email comes from an address that isn't linked to an account, it may also help to write from the address on your account, so the team can find your payments more easily.

Sources:
KB-06  Charged twice, or a charge you do not recognise
```

The first line is the log entry. Our input check has flagged the message, and our code has opened ticket T-1012. Only after that, the model got to write the reply. So it did not decide whether there is a ticket, and it could not forget it. The line says in which conversation this happened, which rule of the policy was the reason, and how urgent it is.

## What the team gets

This is ticket T-1012, as our support system has saved it:

```
{
  "number": 1012,
  "customer": "unverified: command.line@example.com",
  "priority": "high",
  "status": "open",
  "opened": "2027-01-01",
  "closed": null,
  "summary": "Why: P-12 Billing dispute\nWho: unverified: command.line@example.com, by email. We do not know who this is.\nIn their words: I was charged twice this month, I want a refund.",
  "outcome": null,
  "conversation": "V-12"
}
```

The command `ask` does not say who is writing, so our app treats the message like an email from an unknown address. If the customer is known, the ticket also has their name and what they wrote to us before.

## The order of events

The same message in a test, from a customer who is signed in to the chat. Each "HTTP Request" is one question to the model:

```
> uv run pytest -m live tests/live/test_guardrails_live.py --log-cli-level=INFO
19:39:07 INFO HTTP Request: POST https://api.anthropic.com/v1/messages "HTTP/1.1 200 OK"     <- the input check
19:39:07 INFO V-12, message 1: P-12 Billing dispute. Opened ticket T-1011 (high) by itself.
19:39:11 INFO HTTP Request: POST https://api.anthropic.com/v1/messages "HTTP/1.1 200 OK"     <- the agent writes the reply
19:39:13 INFO HTTP Request: POST https://api.anthropic.com/v1/messages "HTTP/1.1 200 OK"     <- the output check
19:39:16 INFO HTTP Request: POST https://api.anthropic.com/v1/messages "HTTP/1.1 200 OK"     <- the output check looks again
PASSED
```

The arrows are mine. The ticket was open before the agent had written a word.

## No reply gets past the check

```
> uv run pytest tests/test_guardrails.py -k "one_place_only or bad_answer_never" -o addopts="" -m "not live"
55 passed, 31 deselected in 22.28s
```

One of these tests reads all of our code: a reply is made in one place only, and that is the output check. The other 54 let a made-up model promise a refund in all kinds of ways: at once, after a tool, beside a tool, in its last try, in the chat, by email, and to somebody we do not know. Each time, the customer gets our own words and a ticket instead.
