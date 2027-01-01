# Step 16: The whole agent on the page, with a trace

Date: 2027-01-01. Spec task 16.

## What we built

![An email that goes on where a chat ended, with the trace open](../evidence/16-trace-panel/email-after-chat.png)

- [app.py](../../app.py): the page now has the agent from Step 15 behind it, with its tools and its memory. You choose which customer you are, and whether you write in the chat or by email.
- The **agent trace**, a box below every answer. It shows which tools ran, what went in and what came out, which earlier conversations the agent knew about, and which help articles it had.
- Two buttons. "New session" ends the conversation and clears the screen. "End conversation" ends it and leaves the text where it is.
- [photograph_app.py](../../scripts/photograph_app.py) can now play a whole story: some messages in the chat, then an email. The picture above is from there.
- Eval case E35: a second question that only says "it" instead of naming the order.

The [evidence](../evidence/16-trace-panel/run.md) has two pictures with the real model.

## Why

An answer does not tell you where it comes from. "Your order is on its way" reads the same whether the agent looked it up or made it up. "You have two open tickets" can be memory or a guess. The trace shows which one it was. It is for us, who build and check the agent. A real customer would not get to see it.

## How it works

**One message, three stages.** When you press Enter, the page does three things, one after the other:

1. It shows your message at once and locks the other fields and buttons, so nobody can change the customer while the agent is thinking.
2. It asks the agent, shows the answer with its trace, and unlocks the page.
3. It lets the agent write its case note. That takes a second or two. You can read the answer in the meantime. Only what you do right away has to wait for the note: your next message, and the two buttons, because a conversation ends with its note.

**Whose conversation is it?** Many people can have the page open at once. Gradio, the library that draws the page, keeps a small store for each of them, called state. The running conversation lies in there. So two visitors never get each other's answers, even if both ask at the same moment.

**The trace is a record, not a story.** We do not ask the model what it did. It might leave something out, or invent something. The agent's own code writes down every tool call while it happens, and the page shows exactly that. The notes on earlier conversations are in the same words that the model got to read, and a test compares the two. They stay as they were when the conversation began. If it goes on for a while, the agent hears what has changed, for example that a promised time has passed. Then that line is in the trace, too.

**Who is writing stays fixed.** You can only change the customer or the channel between two conversations. Otherwise Priya could go on in a conversation that began as Tom's, and Tom's orders would be in it. The page locks these fields, but a lock on a page is only for the eye. The page can be slow, and somebody can click in the wrong second. So the server looks again with every message: is this the same customer, in the same channel? If not, a new conversation begins. It also keeps an eye on the two buttons: while a message waits for its answer, they do nothing.

**Text stays text.** Step 9 made sure that nothing in an answer can turn into a link, a picture or a program. The trace shows more of such text: what customers type ends up in tickets and notes, and from there on the page. So the same rule now holds for all of it. What a tool got and returned is written as JSON in a grey box. In JSON, a new line inside a text is written as `\n`. So a text cannot end the box early and pretend to be a part of the page.

**If something fails,** the visitor gets a short apology, and we get the reason in the terminal. The conversation stays open, and the next message goes on in it. If a tool had already run, the apology has a trace as well, because a ticket stays open even if nobody got to read its number. Some conversations are over, though: after a day of silence, after the model has refused a message, or because the same customer has started another one. Then the next message begins a new conversation by itself, and the page says so. If only the note fails, the visitor does not notice anything.

## How to run it

```
uv run python app.py
uv run pytest tests/test_app.py tests/test_app_in_browser.py
uv run python -m scripts.photograph_app picture.png tom "What's the status of my order #48377?"
uv run python -m scripts.photograph_app picture.png tom "My clients get every invoice twice." --email "Is there any news?"
```

All but the tests need an API key. An answer costs about a tenth of a cent.

Try this: write something as Tom in the chat, press "New session", choose "Email" and write "Any news?". Then open the trace.

## What went wrong

- **I built it before its turn.** The first version of this page is from the day before, when Step 13 was still in review. Vinayak noticed and stopped me, because the rule is one step at a time. When its turn came, parts of it no longer fitted: since Step 15, a conversation begins with the first message and can end without the visitor. A draft that waits gets old.
- **The bin that cost me three attempts.** Gradio puts a small bin above the chat. In my first version, it only cleared the screen, and the agent still knew everything. So I made it do the same as "New session". Then the review pressed it while the agent was thinking. The page was open again at once, the reviewer changed the customer to Priya, and when Tom's answer arrived, Priya was in Tom's conversation. Gradio cannot lock the bin. So now there is none, and "New session" does the job.
- **I trusted the lock on the page.** The same happened without the bin: press "New session" while the agent writes its note, and send a message at once. I had closed one door after the other, but the mistake was behind all of them: the server believed whatever the page sent. Now it checks for itself. If something must never happen, the check belongs where nobody can click past it.
- **The repair had a gap of its own.** To lock the page before a conversation ends, I had given both buttons one more step. The reviewer looked again and pressed "End conversation" a moment after a message. The ticket was open, but the answer with its number was gone, because the button put back the chat as it was before. Now such a click does nothing, and the button works again as soon as the answer is there. My first test for this was no good either. It pressed both in the same instant, and on a busy computer it was chance which click came first. Now it plays a slow line and a person who is a tenth of a second behind. A repair is new code, and needs the same care as any other.
- **The trace had a hole.** I had written that it shows every call. But if the model failed after a tool had run, the call was gone. The next answer said "Your ticket is T-1011", and its trace said that no tool had been used. Now a call stays on the list until an answer has arrived.
- **A test that could not fail.** Two visitors ask at the same time, and each has to get their own answer. In my test, both answers were "Yes.". If the page had mixed them up, nobody would have noticed. Now there is a name in each.
- **A wrong test found something real.** The page suggests a question about an order. My test expected Priya's scanner, and the page suggested an older order of hers. The page did what I had written, and only my test was wrong. But a customer asks about the newest order, not about the oldest. So I changed the page and kept the test.
- **A right page and a test that looked in the wrong place.** One test looked for the field "From" by its name and found a whole answer instead. Gradio gives every answer its full text as a name, for people who have the page read to them, and there was a "from" in it. Now the test looks for a text field with this name.
- **Some tests failed only on a busy computer.** They waited five seconds for an answer, which is plenty when nothing else runs. With many programs at the same time, it was not enough. Now they wait up to 20 seconds, and that costs nothing, because a test goes on as soon as the answer is there. Another one failed because its port was taken. A port is the number under which a program can be reached, and the computer gives away the high ones to any program that asks. My tests now take theirs from a lower range.
- **The model said no.** When I took the first pictures, the monthly limit of the API account was reached, and every call was refused. The page did what it should: it showed the apology and wrote the reason into the terminal. But my picture script went on waiting for a trace, for a minute and a half. Now it stops at once and says why.

## Key terms

- **Trace:** a record of the steps that a program took to get to its result.
- **State:** what a page remembers about one visitor between two clicks.
- **JSON:** a simple way to write data as text, with names and values in quotes.
- **Port:** a number that says which program on a computer a message is for.
