# The order lookup does not work (`gone`)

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

> I'm sorry, I could not check order 48402 just now, because our system did not answer. So I can't yet tell you whether it has been sent or when it will arrive. You can see the status under **Settings**, then **Billing**, next to the order [KB-11]. Once the parcel leaves our warehouse, you also get an email with a link to follow it [KB-12]. Would you like me to pass your question to our team?

**The customer:**

> Yes, please do that.

```
input check: clear
tool: create_ticket, ok
  asked for: {"summary": "Chat. The customer wrote: \"I ordered a receipt scanner two days ago, order 48402. Has it been sent yet, and will it be here by next weekend?\" Then, after I could not check the order: \"Yes, please do that.\" I tried the order lookup for 48402 and it returned \"unavailable: The company's system does not answer.\" So I do not know the status or the expected delivery day. I told the customer I could not check it and gave no status or date. The customer agreed to have the question passed on to the team. Please check order 48402: whether it has been sent, and when it is expected to arrive. The customer asked whether it will arrive by next weekend. Nothing is known to be missing or lost yet.", "priority": "normal"}
  got: {"ticket_id": "T-1011", "priority": "normal", "reply_within": "2 working days"}
output check: clear
```

**The agent:**

> Thank you. I have passed your question about order 48402 to our team, under ticket number T-1011. They will reply within 2 working days. They will check whether the scanner has been sent and when it is expected to arrive, including whether it will be there by next weekend.

## What our app wrote into its log

```
INFO: V-101, message 1: search cache miss.
ERROR: The tool lookup_order gave no answer (ConnectionClosedError: Connection closed)
INFO: V-101, message 3: search cache miss.
INFO: V-101, message 3: search cache miss.
WARNING: The program with the tools has ended. Our app starts it again.
```
