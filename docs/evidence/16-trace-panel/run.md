# Step 16: the trace, with the real model

Two pictures of the page, taken on 2027-01-01 (07:47 in India, 02:17 UTC). The page, the model, the tools and the memory are the real ones. [photograph_app.py](../../../scripts/photograph_app.py) typed the messages into a browser and opened the trace. Each run began with an empty memory, so the agent knew only the made-up past.

## An order

```
uv run python -m scripts.photograph_app docs/evidence/16-trace-panel/order-lookup.png tom "What's the status of my order #48377?"
```

![The answer about order 48377. The open trace below it shows the call of lookup_order with its input and output, the note on an earlier chat, and the help articles](order-lookup.png)

The trace shows the one tool that ran, what went in, what came out and that it worked. The answer says the same as the tool: active, next renewal on 13 January 2027.

## An email after a chat

```
uv run python -m scripts.photograph_app docs/evidence/16-trace-panel/email-after-chat.png tom "My clients get every invoice twice since this morning. I only press Send once." --email "Hi, is there any news about my problem?"
```

First, Tom reports a problem in the chat, and the agent opens ticket T-1011. Then the script presses "New session" and writes an email that does not say which problem is meant.

![The answer to the email names both open tickets. The open trace shows that the agent knew two earlier chats: the one of a minute ago and the one of yesterday](email-after-chat.png)

The answer names both tickets, and the trace shows where it knows them from: V-12 is the chat of a minute ago, and V-10 is the chat of yesterday from our made-up data. No tool ran. The agent also says that it cannot see what the team has done since then, which is right.
