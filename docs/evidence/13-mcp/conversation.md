# Step 13 evidence: from the tool call to the finished reply

Date: 2026-12-31 12:25, on Windows 11. Real output, put together by a script. A small helper stood between our app and the MCP server and wrote down every message. `C-101` is Tom.

## The server says which tools it has

```
[
  {
    "description": "Look up one of the customer's own orders. Returns its status and the date that matters: the next renewal, the last day of the plan, or the delivery. Look it up again for every answer about an order, because it may have changed. Not for general questions about plans or prices.",
    "inputSchema": {
      "type": "object",
      "properties": {
        "order_id": {
          "description": "The order number: five digits",
          "type": "string"
        }
      },
      "required": [
        "order_id"
      ]
    },
    "name": "lookup_order"
  },
  {
    "description": "Open a support ticket, so that a person on the team takes care of something. Returns the ticket number and how soon a person replies. One message of the customer leads to one ticket at most: if it holds several problems, list them all and use the highest priority that fits one of them. Nobody can change an open ticket. To add something important, open another one that names the first.",
    "inputSchema": {
      "type": "object",
      "properties": {
        "summary": {
          "description": "What a person needs to know to start without asking the customer again: what they want, quoted word for word, but with [left out] in place of every password, card number and security code; what happened so far, with the numbers of earlier tickets; what you looked up; and why a person is needed. Write down what nobody has checked as the customer's claim, not as a fact.",
          "type": "string"
        },
        "priority": {
          "description": "How soon a person replies: low means within 5 working days, normal means within 2 working days, high means within 1 working day, urgent means within 4 working hours",
          "enum": [
            "low",
            "normal",
            "high",
            "urgent"
          ],
          "type": "string"
        }
      },
      "required": [
        "summary",
        "priority"
      ]
    },
    "name": "create_ticket"
  }
]
```

## Message 1

Tom writes:

> What's the status of my order #48213?

What the app and the MCP server say to each other:

```
app: {
  "jsonrpc": "2.0",
  "id": 3,
  "method": "tools/call",
  "params": {
    "_meta": {
      "customer_id": "C-101",
      "io.modelcontextprotocol/protocolVersion": "2026-07-28",
      "io.modelcontextprotocol/clientInfo": {
        "name": "mcp",
        "version": "0.1.0"
      },
      "io.modelcontextprotocol/clientCapabilities": {}
    },
    "name": "lookup_order",
    "arguments": {
      "order_id": "48213"
    }
  }
}
server: {
  "jsonrpc": "2.0",
  "id": 3,
  "result": {
    "content": [
      {
        "text": "{\"order_id\": \"48213\", \"item\": \"Plus plan, monthly\", \"status\": \"active\", \"date\": \"2027-01-12\", \"date_meaning\": \"next renewal\"}",
        "type": "text"
      }
    ],
    "isError": false,
    "resultType": "complete",
    "_meta": {
      "io.modelcontextprotocol/serverInfo": {
        "name": "support-system",
        "version": ""
      }
    }
  }
}
```

The reply:

> Your order #48213 is for the Plus plan, billed monthly. It is active, and the next renewal is on 12 January 2027.

Sources: none

## Message 2

Tom writes:

> Thanks! Something else: since yesterday, my clients get every invoice twice by email. I only press Send once.

What the app and the MCP server say to each other:

```
app: {
  "jsonrpc": "2.0",
  "id": 4,
  "method": "tools/call",
  "params": {
    "_meta": {
      "customer_id": "C-101",
      "io.modelcontextprotocol/protocolVersion": "2026-07-28",
      "io.modelcontextprotocol/clientInfo": {
        "name": "mcp",
        "version": "0.1.0"
      },
      "io.modelcontextprotocol/clientCapabilities": {}
    },
    "name": "create_ticket",
    "arguments": {
      "summary": "The customer reports that since yesterday (30 December 2026) their clients receive every invoice twice by email. The customer says they press Send once per invoice. Quoted: \"since yesterday, my clients get every invoice twice by email. I only press Send once.\" Nothing has been checked yet; this is the customer's account. No help article describes duplicate invoice emails. I did not look up any order for this. Earlier in this chat, the customer asked for the status of order 48213 (Plus plan, monthly, active, next renewal 12 January 2027). That is not related to this issue. Why a person is needed: this looks like a bug in sending invoices, which no help article solves.",
      "priority": "normal"
    }
  }
}
server: {
  "jsonrpc": "2.0",
  "id": 4,
  "result": {
    "content": [
      {
        "text": "{\"ticket_id\": \"T-1011\", \"priority\": \"normal\", \"reply_within\": \"2 working days\"}",
        "type": "text"
      }
    ],
    "isError": false,
    "resultType": "complete",
    "_meta": {
      "io.modelcontextprotocol/serverInfo": {
        "name": "support-system",
        "version": ""
      }
    }
  }
}
```

The reply:

> I'm sorry that your clients are getting duplicate invoices, that is confusing for them and for you. The help articles don't cover this, so I have passed it to our team as ticket T-1011, and they will reply within 2 working days. If you want to rule out reminders, you can check them under **Settings**, then **Reminders** [KB-16].

Sources: KB-16
