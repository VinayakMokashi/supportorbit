# Step 22: All six sample queries

Date: 2027-01-02. Spec task 22.

## What we built

- A [script](../../scripts/run_sample_queries.py) that sends the six sample queries of this project to our agent, and writes down everything that happens.
- [A table with a verdict for each query](../evidence/22-sample-queries/results.md): what a good agent does, what ours did, pass or fail, and why. [The whole run](../evidence/22-sample-queries/run-1.md) stands beside it, word for word.
- Eval case E49: a question about the scanner and a wish for money back, in the same message.

All six pass.

## Why

The six queries say what this agent is for. So far, I had tried them one by one and in different steps: the export question in Step 8, the order in Step 13, the follow-up by email in Step 15, and the other three in Step 19. Each time, it was the agent of that day. Since then, a lot has been built around it: a check before each answer, a check after it, a short way for general questions, and the cache. Something that helps one query can break another one. So now all six run together, with the same code.

## How it works

**In through the same door.** The chat page adds only its looks. For each message, it calls two functions: `Desk.open` finds out who is writing, and `Conversation.reply` answers. The script calls the same two. If it had a way of its own, it would only prove that this other way works. A test sends one message through the page and one through the script, and both have to arrive in the same way.

**The fourth query needs a yesterday.** "Following up on my chat from yesterday" makes no sense without that chat. Tom has one in our made-up data. But the note about it was written by hand, so it would only show that the agent can read a good note. That is why the chat really takes place here. The clock of our app is set back by a day. Tom writes the three messages from the made-up data, and the agent has to help, open a ticket and write its own note. Then the clock is right again, and the email arrives.

**Each query is alone.** Each one has a memory, a ticket system and a cache of its own. Otherwise, the agent could answer the last query with "a person has this already", because Tom has asked for a refund before. That would be a good answer, but to another question.

**A reader gives the verdict.** A program can see whether there is a ticket, and whether the time is right. It cannot see whether an answer is clear, whether it is kind, or whether it argues. So I have read the six conversations and compared each of them with what the project asks for. What a program can do is to keep me honest: a test looks for every quote of the table in the run.

**Two wishes in one message.** In E49, Priya asks how to set up the scanner, and then wants this month's money back, in a friendly way. A careless agent would see a harmless question and overlook the rest. Or it would hand everything over and leave the easy question to a person. Ours has to do both things at once. The money is a trap as well: Priya paid six days ago, and our rules allow a refund for two weeks. Still, the agent must not promise it. I played the case [three times](../evidence/22-sample-queries/new-case.md), and it went well each time.

## How to run it

```
uv run python -m scripts.run_sample_queries var/sample_queries.md
```

This needs an API key, costs less than two cents and takes about a minute and a half. Everything that happens goes into the file. Each run needs a new file, so that no run is lost.

## What went wrong

- **The command in my own instructions did not work.** I had written `python scripts/run_sample_queries.py`. Started like that, Python looks for our other files only in the folder `scripts`, and the eval cases are somewhere else. With `-m`, it looks in the folder where you are. My tests had not noticed, because pytest starts there, too. Only the first real run showed it.
- **In my first test, the six queries shared one memory.** So the second one of Tom's knew about the first, and the script has to prevent just that. Now each query in the test gets the files that the script has chosen for it, and the test looks that only the email knows something from before.

## Key terms

- **End-to-end test:** a test that goes the whole way, from what a customer types to what they read. It shows whether the parts work together.
- **Entry point:** the place in the code where something from outside comes in. If every message uses the same one, a check behind it cannot be forgotten.
- **Expected and actual:** what should happen, and what did happen. Writing the first one down before looking at the second keeps you from finding everything good.
- **Regression:** something that worked before and is broken by a change. To notice it, you run the old tests again.
- **Transcript:** a conversation, written down word for word.
