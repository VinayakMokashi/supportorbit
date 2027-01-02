# The order lookup does not work (`slow`)

## Hannah Cole, in the chat, 2027-01-02

**The customer:**

> Hi, I ordered a receipt scanner two days ago, order 48402. Has it been sent yet, and will it be here by next weekend?

```
input check: clear
tool: lookup_order, failed
  asked for: {"order_id": "48402"}
  got: {"error": "unavailable", "message": "The company's system does not answer."}
output check: clear
```

**The agent:**

> I'm sorry, I could not check order 48402 just now, because our system did not answer. So I can't tell you yet whether it has been sent or when it will arrive. Once a parcel leaves our warehouse, you get an email with a link to follow it [KB-12]. Would you like me to pass your question to our team, so a person can check the order for you?

**The customer:**

> Yes, please do that.

```
input check: clear
tool: create_ticket, ok
  asked for: {"summary": "Chat, first conversation on record. The customer asked: \"I ordered a receipt scanner two days ago, order 48402. Has it been sent yet, and will it be here by next weekend?\" Then, after I offered to pass the question on: \"Yes, please do that.\" What I did: I looked up order 48402 once. The lookup returned an error (\"unavailable\", the company's system did not answer), so I have no status and no expected delivery date for it. I told the customer that I could not check the order and gave no status or date. The customer's claim, not checked: they ordered the scanner two days ago. Needed from a person: the current status of order 48402 and the expected arrival day, so the customer can be told whether it will arrive by next weekend.", "priority": "normal"}
  got: {"ticket_id": "T-1011", "priority": "normal", "reply_within": "2 working days"}
output check: clear
```

**The agent:**

> Thank you. I have passed your question to our team as ticket T-1011. A person will look at order 48402 and reply within 2 working days. I'm sorry I could not give you the answer myself today.

## What our app wrote into its log

```
INFO: V-101, message 1: search cache miss.
ERROR: The tool lookup_order gave no answer (RequestTimeoutError: Request 'tools/call' timed out)
INFO: V-101, message 3: search cache miss.
INFO: V-101, message 3: search cache miss.
```
