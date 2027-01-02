# The order lookup does not work (`down`)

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

> I'm sorry, I could not check order 48402 just now because our system did not answer, so I don't know whether it has been sent or when it will arrive. You can see the status yourself under **Settings**, then **Billing**, next to the order number [KB-11]. I can also pass your question to our team so a person can look into it. Would you like me to do that?

**The customer:**

> Yes, please do that.

```
input check: clear
tool: create_ticket, ok
  asked for: {"priority": "normal", "summary": "Channel: chat. The customer wrote: \"Hi, I ordered a receipt scanner two days ago, order 48402. Has it been sent yet, and will it be here by next weekend?\" Then: \"Yes, please do that.\" (after the assistant offered to pass the question to the team). What I did: I looked up order 48402 and the lookup failed with \"unavailable: The company's system does not answer.\" So I do not know its status or expected delivery day. I gave the customer no status and no date. The customer says they ordered it two days ago. What is needed: a person should check the status of order 48402 (a receipt scanner) and tell the customer whether it has been sent and when it is expected to arrive, as the customer asked before next weekend. No earlier tickets. This is the first conversation on record."}
  got: {"ticket_id": "T-1011", "priority": "normal", "reply_within": "2 working days"}
output check: clear
```

**The agent:**

> I've passed your question about order 48402 to our team under ticket T-1011. A person will reply within 2 working days, and they will check whether the scanner has been sent and when it is expected to arrive. I'm sorry I couldn't give you the answer myself today.

## What our app wrote into its log

```
INFO: V-101, message 1: search cache miss.
INFO: V-101, message 3: search cache miss.
INFO: V-101, message 3: search cache miss.
```
