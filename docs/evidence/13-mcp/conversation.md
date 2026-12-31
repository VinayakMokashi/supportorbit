# Step 13 evidence: from the tool call to the finished reply

Date: 2026-12-31 10:12, on Windows 11. Real output, put together by a script. A small helper stood between our app and the MCP server and wrote down every message. `C-101` is Tom.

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
          "description": "What a person needs to know to start without asking the customer again: what the customer wants, in their own words; what happened so far, with the numbers of earlier tickets; what you looked up; and why a person is needed. Write down what nobody has checked as the customer's claim, not as a fact. No passwords, card numbers or security codes.",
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

> Order #48213 is for the Plus plan, billed monthly. The status is **active**, which means the plan is paid and running. The next renewal is on 12 January 2027 [KB-11].

Sources: KB-11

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
      "summary": "Customer reports that since yesterday (30 December 2026) their clients receive every invoice twice by email. The customer presses Send only once per invoice. This is not in the help articles. Not yet checked: the customer's account, the invoices and the email log. No order lookup was needed for this. Please look into whether invoice emails are sent twice and why, and reply to the customer.",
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

> Thanks for letting us know. I don't have an answer to why this happens, so I've passed it to our team as ticket T-1011. They will reply within 2 working days. Please include an example invoice number in your reply if you can, as it will help them trace the emails.

Sources: none
