# Step 13: MCP and the agent loop

Date: 2026-12-31. Spec task 13.

## What we built

- [mcp_server.py](../../src/supportorbit/mcp_server.py): a small program of its own that offers the two tools.
- [mcp_client.py](../../src/supportorbit/mcp_client.py): our app's side. It starts the server, asks which tools it has, and calls them.
- [agent.py](../../src/supportorbit/agent.py): the agent. It answers from the help articles as before, but now it can use the tools, and it remembers what was said earlier in the same conversation.
- [talk.py](../../scripts/talk.py): holds a conversation in the terminal and shows every tool call.
- Eval case E27: first a question about an order, then a problem that needs a ticket.

The [log](../evidence/13-mcp/conversation.md) shows a real conversation, from the tool call to the finished reply.

The chat page still uses the simple agent from Step 8. It switches to this one in Step 16.

## Why

**Why a loop?** The model cannot run anything. It can only write. If it needs an order, it writes a request: "call `lookup_order` with 48213". Our code does that and sends the result back, and then the model goes on. Sometimes it needs two rounds, sometimes none. That going back and forth is all that turns a chatbot into an agent.

**Why MCP?** We could call the two functions directly, and it would work. MCP is a standard for how an app and its tools talk to each other. With it, the tools are a separate program. Another MCP app could use them, too, whatever language it is written in, as long as it says with every call who the customer is. And the company's system stays behind a door with exactly two openings. The agent's program never touches the database.

## How it works

**1. The server starts.** When the app opens, it starts the server as a second program. The two talk through the server's standard input and output, one line of JSON per message. No network is involved, so nobody else can reach it.

**2. "What can you do?"** The client asks for the list of tools. The server answers with their names, descriptions and inputs, and the model gets to read exactly that.

**3. The loop.** `Conversation.reply` does this for every message:

```
search the help articles
repeat, six times at most:
    ask the model
    if it wants tools:   run them, add the results to the conversation, go on
    if it says nothing:  tell it so, go on
    otherwise:           stop
the reply is all that it wrote on the way
```

In the sixth round, the model may no longer ask for tools. Otherwise, a confused model could go in circles, and we would pay for every round.

The model can write something and ask for a tool in the same breath. Say a customer has two questions: it answers the first one from an article and looks up an order for the second one. It takes for granted that the customer has read the first part, and does not say it again. So the reply is all that it wrote on the way.

Once in a while, the model ends its turn without a word. The loop leaves that turn out of the conversation, adds a line that says what happened, and asks again.

**4. The customer id stays outside.** With each call, the client sends the id in a part of the message called `_meta`. The model sees neither the id nor the place for it. If it invents an input called `customer_id`, the server ignores it. A test tries exactly that.

**5. Nothing is forgotten, nothing is changed.** The API has no memory. With every message, we send the whole conversation again, with the model's thoughts and the tool results. We only ever add to the end, because that is what the API expects. The tools and the system prompt are the same every time, so the API can reuse them at a tenth of the price. The conversation itself costs the full price each time.

**6. If a tool breaks.** The model always gets one of the errors from [tools.md](../tools.md), whatever happens on the other side. If it forgets a part of the call, it reads `invalid_call` and can try again. If our code crashes, if the server is gone, or if no answer comes within 20 seconds, it reads `unavailable` and tells the customer that it did not work. If the server is gone, the tools stay off until somebody starts the app again. Step 30 is about such failures, and there the app learns to start the server by itself.

**7. If the model breaks.** If it does not answer after a ticket has been opened, the customer sees an error. But the conversation remembers the ticket, and a line tells the model that the customer has read nothing except the error. When the customer tries again, the model can name the ticket. Only its own judgement keeps it from opening a second one. Step 30 is about problems that are reported twice.

**What the model reads about a tool** is as important as the code. The description says when to use the tool, which time belongs to which priority, and what a good ticket has to say: what the customer wants, what was looked up, and which claims nobody has checked. Single words matter there. I counted how many tickets really quote the customer, so that the team can see what was said:

| The description asks for | Tickets with a quote |
|---|---|
| What they want, in their own words | 3 of 36 |
| What they want, quoted word for word | 18 of 18, but when a customer had typed a password, the quote held it, too (2 of 2) |
| Quoted word for word, with [left out] in place of every password, card number and security code | 14 of 16 |

With the last version, I sent 24 more messages that held a password, a card number or a code. One ticket still repeated the code, and another one the date on which the card runs out. So a good description helps a lot, but it is a request and not a lock. Step 15 adds the lock: code that takes secrets out before anything is saved.

**Follow-up questions.** "Could she change things as well?" means nothing without the question before. So we search twice: for the new message alone, and for both messages together, which adds two more chunks. I tried it with 375 changes of subject and 20 follow-ups:

| Search with | New subject | Follow-up |
|---|---|---|
| The new message alone | 372 of 375 | 14 of 20 |
| Both together | 330 of 375 | 20 of 20 |
| Alone, plus two more from both together | 375 of 375 | 20 of 20 |

## How to run it

```
uv run python scripts/talk.py tom "What's the status of my order #48213?" "Thanks! And since yesterday, my clients get every invoice twice."
uv run pytest tests/test_mcp.py tests/test_agent.py tests/test_talk.py
uv run pytest -m live tests/live/test_agent_live.py
```

The first and the last command need an API key. An answer costs about a tenth of a cent. If you stop the first one with Ctrl+C while a tool hangs, it ends only when the 20 seconds are over.

## What went wrong

- **"I'll add that to the ticket."** The agent said this when a customer added a detail. It sounds helpful, but no tool can change a ticket, so the detail would have been lost. The prompt now says that nobody can change an open ticket, and that a new one can name the old one. In six conversations after that, the agent offered to pass the details on, which it can do.
- **It said sorry for something else.** In the first version, I gave the model only the text of its earlier answers. In a later message, it apologised for things that nobody had complained about. Since it gets its own earlier messages back unchanged, that is gone.
- **It made up what it could not know.** Our page about the tools says that a ticket names the channel, chat or email. So I asked the model for that, although nothing had told it. In 4 of 9 tickets, it simply wrote "in chat". A model that is asked for a fact tends to give one. Now the description asks only for things that stand in the conversation. The channel follows in Step 15, when the app tells the agent about it.
- **The model said nothing.** In one trial, an answer came back empty: the model ended its turn without writing any text. Our code stopped with an error, and the customer would have had to write again. Anthropic's guide knows this case. I followed only half of its advice: leave the empty turn out, and ask again. The other half says not to send the same request once more, because it can end in the same way, but to add something. The review noticed that. Now the loop tells the model that its turn was empty. This is rare: in the next 97 calls for an answer, it did not happen again. So I made it happen: in 21 replies, a test put in an empty answer at a point where the model should have been asked. The model went on every time, and nothing was missing in any of the replies.
- **An error in a parcel.** The same trial showed a second mistake. `talk.py` is meant to catch a failed call to the model and to print one clear line. But the MCP library packs every error that happens while it is connected into a group of errors, and `except RuntimeError` does not look inside a group. The result would have been a page of code instead of one line. Now our own errors come out as they are, and if the server cannot start, a plain sentence says so. The new tests for `talk.py` check the one clear line.
- **The library had its own words for errors.** If a call had no order number, the MCP library answered by itself, with a long text about "validation errors" and a link to another library. That was not the form we had promised in `tools.md`, and it showed how our server is built. The review of Step 10 found it. Now a few lines in the server turn all of this into `invalid_call`.
- **A time limit in the wrong place.** The limit of 20 seconds was meant for a call. But the way I had written it, it also held for the start of the server, which has to load a lot of code first. On this computer, that took up to 14 seconds while other programs were busy. On a worse day, the agent would not have started at all. Now the start has a limit of its own, two minutes.
- **A test that proved nothing.** To guard this, I wrote a test with a server that starts three seconds late. It passed. Then I put the mistake back in on purpose, and it still passed. The reason: the library first makes a short try of its own and only then uses our limit, and three seconds fell into that first try. The test now makes the first try shorter than the start, and it fails when the limit is wrong.
- **I tested the wrong program.** I break copies of the code on purpose, to see whether my tests notice. For the server, no test noticed anything. The reason: the tests started the server as a second program, and that one loaded the intact code from the original folder. When everything passes, it is worth asking whether the tests looked at the right thing at all.
- **Words that nobody read.** At first, only what the model wrote after its last tool call reached the customer. Everything beside a tool call was dropped, and the model did not know. The review showed what can come of it, with prepared answers in place of the real model: a customer with two questions got one answer. How often does the real model do this? I recorded 36 more replies with a tool call, most of them to messages with two questions, and it never did. So it is rare as well. All my own prepared answers had either text or a tool call, never both, so no test could notice it.
- **The customer saw an error, and the model did not know.** The second look of the review found one more way to lose words: the model writes something or opens a ticket, and then the connection to it breaks. The customer sees only an error message, but the conversation looked as if everything had arrived. I tried it: the connection broke, and the customer wrote "Hello? I only got an error message." When the first half of the answer had been lost (I had prepared that half), 4 of 6 replies did not say it again. When a ticket had been opened, 6 of 6 replies asked for the exact wording of the error, as if something in the product were broken. Now a line tells the model what the customer has really seen, and in the same trial, all 12 replies were complete.
- **Half an emoji turned off the tools for everybody.** To a computer, an emoji such as 😀 can consist of two halves. If a program cuts a text at the wrong place, one half is left, and nobody can send that. The review put one into an email address. The MCP library then gave up the connection to the server, and after that, no customer could look up an order. Now our code puts a question mark in their place before each call. If the model itself writes one, that counts as a failed call. Otherwise, it would stay in the conversation and break every later message.
- **All my customers were Tom.** The review put 40 mistakes into copies of the code, and my tests missed 10 of them. The worst one: the agent looks up every order in Tom's name, whoever is writing. Every test of the loop was about Tom, so for the tests this looked right. Now other customers write, too, and all 10 are caught.

## Key terms

- **Agent loop:** ask the model, run the tools it wants, give back the results, repeat until it answers.
- **MCP (Model Context Protocol):** a standard for how apps and tools talk to each other.
- **Server and client:** the server offers something, the client asks for it. Here, the server offers the tools, and our app is the client.
- **stdio:** standard input and output, the text that goes into and out of a program.
- **JSON-RPC:** the form of the messages in MCP: "call this function with these values", written as JSON.
- **Tool result:** what a tool answered, sent back to the model.
- **Stateless:** without a memory. The API forgets everything after each call.
