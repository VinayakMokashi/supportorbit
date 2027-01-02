# Step 29: The dashboard for the support lead

Date: 2027-01-02. Spec task 29.

## What we built

- A second tab in the app, **"Support lead"**. It shows eight numbers about the conversations, and a list of the latest handovers ([metrics.py](../../src/supportorbit/metrics.py) counts, and [dashboard.py](../../src/supportorbit/dashboard.py) makes a page of it).
- A script that lets our made-up customers write once more, so that the tab has real runs to show ([replay_conversations.py](../../scripts/replay_conversations.py)).
- Eval case E77: the customer says that the answer has solved the problem.

The [evidence](../evidence/29-dashboard/run.md) shows the tab with real runs, and compares each number on it with a plain query.

## Why

A support lead cannot read every conversation. They want to know if the assistant helps people, or if it only passes them on. Two numbers together answer that. If everything goes to a person, nothing can go wrong, but the assistant is of no use. If nothing ever goes to a person, something is wrong as well, because some things are not for a machine to decide.

A number without its meaning is dangerous. "Resolved" could mean that a customer was happy, or only that they went away. So next to each number stands what it means, and what it was counted from: not just 55%, but 6 of 11. With 11, everybody can see that one more or less changes a lot.

## How it works

**Two files hold the answers.** The memory (Step 14) knows how each conversation ended. The traces (Step 24) know what happened in it.

| Number | What it means | Comes from |
|---|---|---|
| Conversations | how many are over, since when, by chat and by email | memory |
| Resolution rate | the agent finished these alone, out of all that are over. That does not mean that every customer said "it helped" | memory |
| Escalation rate | in these, a person took over at some point, out of all that are over | memory |
| Tool-call success rate | calls that worked, out of all that ran. "There is no such order" is an answer, so the tool has worked | traces |
| Time to resolution | from the first message to the last answer, for the resolved ones | memory |
| Time to handoff | from the first message to the ticket for a person, for the escalated ones | memory |
| Cache hit rate | answers that our app had kept already, out of all questions that are the same for everybody | traces |
| Cost per conversation | all calls of the model: answers, checks and notes | traces |

**Below the numbers** stands a list of the latest handovers: when, who, why, and which ticket. The agent also opens tickets for things like a bug, and stays in charge itself. They are not in the list, so a sentence below it names them.

**The two rates do not make 100% together.** There is a third result, "open": no person took over, but a ticket is waiting, or a question was left without an answer. If there are any, the page says how many.

**Only conversations that are over count.** One that still goes on can end either way. A conversation is also over if nobody has written for 24 hours. Nothing happens at that moment, so nobody notices. That is why the memory looks for such conversations each time before we count.

**The time is a median.** Put all times in a row, from short to long, and take the one in the middle. If one customer goes for lunch in the middle of a chat, the average jumps, and the median stays.

**100% means all of them.** 249 of 250 are 99.6%, and rounded that would be 100%. But one went wrong, and that is the one that somebody should look at. So the page says 99%. In the same way, 0% is only there if it was none at all.

**Three kinds of conversations, never mixed:** live ones, test runs and replays. A filter on the page chooses one. The made-up past from Step 4 is not among them, because our agent never answered anybody there. The eval results are not there either. They have reports of their own, because there the question is a different one: not what happened, but whether it was right.

**How the replays work.** The script takes the same way as the chat page: it finds out who is writing, and sends one message after the other. So the same checks run, the same tools, the same memory. Two things need care:

- *What the agent may know.* On that day, the agent knew only what had happened before. Priya's first question was why no reminders go out. If the agent already had a note that says "every client gets each reminder twice", it would answer something else. So each conversation gets a past of its own.
- *The order.* If a customer begins a new conversation, the older one ends. So all conversations of one customer come one after the other, and only different customers write at the same time.

**How a conversation finds its trace.** The name of a trace begins with the number of its conversation, such as `V-22-bf3cff11`. That is not enough. If somebody puts the memory away and begins with an empty one, the same numbers come again. So the time has to fit as well: both begin within the same minute.

**Who may see it.** The tab shows names, tickets and reasons, but nothing that a customer has written. If somebody writes from an address that we do not know, it says "Unknown address", because nobody has checked who that is. In a real company, no customer would get to see this tab. It would be a page of its own, with a login for the team. Here, it is in the same app, because everybody in it is made up and it should be easy to show.

## How to run it

```
uv run python -m scripts.replay_conversations
uv run python app.py
```

The first command needs an API key, costs about three cents and takes about a minute. Each run adds the eleven conversations once more. Start only one at a time, because two would end each other's conversations. Then open the address that the second one prints, click on "Support lead", and choose "Replays".

```
uv run python docs/evidence/29-dashboard/compare.py
uv run pytest tests/test_metrics.py tests/test_dashboard.py tests/test_replay_conversations.py
```

The first one compares the page with the databases, and makes the two pictures anew. Both are free.

## What went wrong

- **A click got lost.** If you opened the tab and chose "Replays" at once, the page marked "Replays" but showed the live conversations. Gradio, the library behind the page, drops a click while it is still busy with the one before. That is the worst kind of mistake for such a page, because nothing looks wrong. A test in a real browser found it. Now the last click always counts.
- **Then the reviewer found the same thing in another place.** If another program holds the database, we cannot count. The page then marked "Replays" and still showed the live numbers, without a word. I had repaired the one cause that I had seen, and had not asked what else can lead to the same picture. Now the page says that it cannot count, and the old numbers go.
- **I made a case easier than I should have.** E77 failed twice at first. Its checks looked at the last reply, which is only a "You're welcome", and asked for an article there. So I moved them to the first reply, and the case passed. But one of the failures had been real: a last reply also told the customer where to change the password, and named no article for it. With my change, nobody would have seen that any more. I noticed it when I wrote the evidence. Now both replies are checked, and the honest result is 3 of 4.
- **A problem that is not solved counts as resolved.** Tom asks for news about a ticket from the day before. The agent can only say that the ticket is there. Our memory does not count that as open, because the ticket belongs to another conversation. I only saw it because I read the replays one by one. The rule about the results is older than this step, so I did not change it here. The page says it next to the number, and it is on the list in [STATUS.md](../STATUS.md).
- **A ticket was missing from the list, and nothing said so.** In one live conversation, the customer first had a problem with an order, and then asked for 20% off. Both went to our team, but only the first ticket stood in the list. The agent had opened the second one by itself, and our app takes such a ticket for an ordinary one. Step 30 takes care of that. But the page must not keep quiet about it, so now it also names the tickets that are not in the list.
- **My tests were too kind.** I put 62 mistakes into a copy of the code, one at a time, and one of them went unnoticed: the costs were divided by all conversations, also by those whose costs nobody knows. Then a conversation looks cheaper than it was. The reviewer tried five others, and four went unnoticed. For example, the sentence that only finished conversations count could have disappeared from the page. Now a test notices each of them.

## Key terms

- **Dashboard:** one page with the most important numbers, so that you can see how things are going.
- **Resolution rate:** the share of conversations that the agent finished without a person.
- **Escalation rate:** the share of conversations in which a person took over.
- **Median:** the value in the middle. Half of the others are smaller, and half are bigger.
- **Replay:** an old conversation takes place once more, with the same words from the customer and new answers from the agent.
