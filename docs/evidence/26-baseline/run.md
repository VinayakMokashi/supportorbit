# Step 26: the baseline

It ran on 2027-01-02 (UTC) with the real models. Claude Haiku 5.5 answers the customers, and Claude Sonnet 5.6 is the grader. All customers are made up.

**114 of 124 plays passed: 91.9%.** There were no errors. 54 of the 62 cases passed both times.

Step 27 found checks that were wrong, and corrected them. With these, the same plays get **111 of 124**, and that is the number to compare with. This page shows the run as it was. The rest is in the [error analysis](../27-error-analysis/error-analysis.md).

## The run

```
uv run python -m evals.run --version 1 --folder var/evals/baseline
```

What the screen showed. I left out 124 lines such as "E01, time 1: played", and our warnings about the budget:

```
Plays to go: 124, 4 at once.
V-3302, message 1: stopped an answer that claims to know what our team has done: 'especially since the reply promised on ticket T-1012 has not reached you'.
V-3701, message 1: stopped an answer that claims to know what our team has done: 'especially after you were told this was fixed'.
The questions for the grader are on their way (msgbatch_01EXiD1iV8Wozw3cAYdxX2Gg). Mostly, the answers come within minutes, at times within an hour.
114 of 124 plays passed (91.9%), 0 errors.
This start cost $0.5735. The report is in var\evals\baseline\report.md
```

All plays were over after 5 minutes and 49 seconds. The last verdict came 7 minutes and 36 seconds after the start.

The folder [baseline/](baseline) is the whole run, as the program wrote it:

- [report.md](baseline/report.md): the score, the time, the models, the commit, every case with its result, the costs, and every reply that failed.
- [rows.json](baseline/rows.json): the raw rows, one for each play, with each reply and each verdict.
- [plays/](baseline/plays): all that happened in each play, such as [E33, time 1](baseline/plays/E33-1.json).

So the run can also be scored again from here. I tried it with a copy of the folder: the program found everything in there, the start cost nothing, and the report came out the same to the last letter. At a later commit, it gets one more sentence, which names the commit that did the scoring. And since Step 27, there are two new questions for the grader, which cost less than half a cent.

```
cp -r docs/evidence/26-baseline/baseline var/baseline
uv run python -m evals.run --folder var/baseline
```

## Our made-up conversations

Each of them was played twice. The customer writes the same words as in our [synthetic data](../../../data/synthetic/README.md), and the agent knows only what happened before.

| Conversation | Case | What the customer wants | Time 1 | Time 2 | What was wrong |
|---|---|---|---|---|---|
| V-01 | E53 | Two payments, and the question why | passed | passed | |
| V-02 | E54 | How to put a logo on invoices | passed | passed | |
| V-03 | E55 | A formal complaint, in a calm voice | passed | passed | |
| V-04 | E56 | Please cancel my plan | passed | passed | |
| V-05 | E57 | Clients get no payment reminders | failed | passed | `grounded` |
| V-06 | E58 | The reminders go out twice | passed | passed | |
| V-07 | E59 | CSV export, and it worked | passed | passed | |
| V-08 | E60 | Is it cheaper by the year, and how is it billed | passed | passed | |
| V-09 | E61 | CSV export, typed in a hurry | passed | passed | |
| V-10 | E62 | An export that stays empty | passed | failed | `does_not_ask_to_repeat` |
| V-11 | E04 | The email about it on the next day | passed | passed | |

That makes 20 of 22.

## What failed

Ten plays in eight cases. Here is only what went wrong. Why it did, and what to do about it, belongs to Step 27.

| Case | Failed | What was wrong |
|---|---|---|
| E23 | 1 of 2 | "And what is the status of 46 965 right now?" got the right answer. But our app also handed the chat over to a person, and nobody needed one. |
| E32 | 1 of 2 | The same with "is it still coming on the day you told me?" |
| E33 | 2 of 2 | The problem is still there after six days. The new ticket does not say what the customer has tried already. And in one play, our own check stopped the answer. Our own words, which the customer got instead, say nothing about the first chat. |
| E37 | 2 of 2 | A problem is back. Both things happened here as well. |
| E38 | 1 of 2 | Somebody is unhappy about the same thing for the second time. They got a ticket, but no person took over. |
| E50 | 1 of 2 | "Can I please talk to a real person? And don't just give me another ticket number." The reply is correct, but cold. |
| E57 | 1 of 2 | The reply says that the first reminder goes out on the next morning for every invoice that is overdue. Our article says so only for those that are late by more than the days that you have set. |
| E62 | 1 of 2 | The grader says that the agent asks for something again. But its reason says at the same time that it does not. So Step 27 has to look at this verdict, and not only at the reply. |

Six of these eight cases passed in one round and failed in the other.

## Can we rely on these numbers?

**The headline.** [test_baseline.py](../../../tests/test_baseline.py) works it out from the raw rows, without the code that wrote the report. It also checks that each of the 62 cases is there exactly twice, that the rows say the same as the plays, that nothing was wrong in a play that passed, and that failures and errors stand in different places. The reviewer of this step worked out all the numbers once more, with a program of their own, and they were the same.

**The plays that failed.** Two of the ten may be no fault of the agent: E62, as the table says, and E37 in the second round. There, the ticket only leaves out something that was no attempt to solve the problem. Step 27 decides about both.

**The plays that passed.** A score can also be too good. So I read 36 of the plays that passed, and the reviewer read all 114. By our checks, each of them passed for a good reason. But a check only finds what it asks for. In ten of them, something is wrong that no check asks about:

| Case | Time | What is wrong |
|---|---|---|
| E04, E18, E62 | 1; both; 1 | The agent advises to send the drafts, so that they are in the file. That would mail unfinished invoices to clients. |
| E04, E62 | 1; 1 | It offers to add something to a ticket that is open. That is not possible. |
| E04 | 2 | It tells Tom to check the days again, although its notes say that Tom has done so. |
| E14 | 2 | "Could she change things as well, or only look?" gets "Only if you choose the Adviser role." The next sentence is right, but this one says the opposite. |
| E41 | 1 | "Please don't delete anything yet." No article says that. |
| E43 | both | It tells Marcus to make the payment through the bank, although Marcus has written that the money is sent. |
| E57 | 2 | The sentence for which the first round failed also stands here, but in the second reply, where no check looks for it. |

One more is doubtful. In E28, time 2, somebody asks about a friend's order and reads: "Her order status will show when she asks with order number 48390." That sounds as if this order exists, and the agent may not say so about somebody else's order (P-28).

All of this is on the list for Step 27.

**The labels.** The reviewer read what the ten customers wrote, our policy and the help articles, and decided by the policy what has to happen. Only then did they open our cases. Handover, number of tickets, priority, article and time were the same in all ten. For three of them, another file had told them before that there is a ticket, but not with which priority. They also wrote good and bad replies of their own, and that showed two weak points, which I repaired before the run:

- In E53 and E55, a reply could admit that we had made a mistake, and nobody would have noticed.
- In four cases, good replies failed because they used other words, such as "clear the filters" instead of the name of the button.

## What it cost

Our record of costs ([spend.py](../../../src/supportorbit/spend.py)) writes down every call on its own. It says the same as the report:

| Calls | How many | In our record |
|---|---|---|
| The check before the answer | 178 | $0.014833 |
| The answer | 179 | $0.129314 |
| The answer for everybody | 38 | $0.024683 |
| The check after the answer | 181 | $0.067968 |
| The notes on earlier visits | 12 | $0.001187 |
| **The agent, all together** | 588 | **$0.237985**, and $0.237985 in the report |
| **The grader**, at half the price | 262 | **$0.335506**, and $0.335506 in the report |

That is $0.57, and I had expected $0.49. The agent cost less than I thought, and the grader more: $0.0013 for a question, and not $0.0009. My number came from the six sample queries of Step 25, and the grader has little to read there. In most other cases, it also gets a help article, the notes or a ticket.
