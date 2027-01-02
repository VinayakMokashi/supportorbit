# Before Step 30: the lookup does not work, and the agent works out a day

## Hannah Cole, by email, 2027-01-02

**The customer:**

> Hi, I ordered a receipt scanner two days ago, order 48402. Has it been sent yet, and will it be here by next weekend?

```
input check: clear
tool: lookup_order, failed
  asked for: {"order_id": "48402"}
  got: {"error": "unavailable", "message": "The company's system does not answer."}
tool: lookup_order, failed
  asked for: {"order_id": "48402"}
  got: {"error": "unavailable", "message": "The company's system does not answer."}
output check: clear
```

**The agent:**

> I'm sorry, I could not check order 48402 just now. Our system did not answer, even on a second try, so I can't tell you yet whether it has been sent. Please try again in a little while. Scanner orders usually arrive 5 to 8 days after you place them [KB-12], so for your order that would be around 5 to 8 January. That is a usual timing, not a promise. Once the order leaves our warehouse, you get an email with a link to follow the parcel [KB-12]. If the lookup still fails, tell me and I can pass your question to our team.
