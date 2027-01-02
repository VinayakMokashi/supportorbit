# Step 25: the smoke run, and a test of the scoring

Both ran on 2027-01-02 (UTC) with the real models. Claude Haiku 5.5 answers the customers, and Claude Sonnet 5.6 is the grader. All customers are made up.

## The six sample queries, each three times

```
uv run python -m evals.run E01 E02 E03 E04 E05 E06 --folder var/evals/smoke
```

What the screen showed (I left out our warnings about the budget):

```
Plays to go: 18, 4 at once.
  E01, time 1: played
  E02, time 1: played
  E03, time 1: played
  E04, time 1: played
  E05, time 1: played
  E01, time 2: played
  E06, time 1: played
  E02, time 2: played
  E03, time 2: played
  E04, time 2: played
  E05, time 2: played
  E06, time 2: played
  E01, time 3: played
  E02, time 3: played
  E03, time 3: played
  E06, time 3: played
  E05, time 3: played
  E04, time 3: played
The questions for the grader are on their way (msgbatch_01PNL2fNRUjPrUdXEMdMSFan). Mostly, the answers come within minutes, at times within an hour.
17 of 18 plays passed (94.4%), 0 errors.
This start cost $0.0528. The report is in var\evals\smoke\report.md
```

- [smoke-run.md](smoke-run.md) is the report that the program wrote.
- [smoke-run.json](smoke-run.json) has every play with its reply, every verdict of the grader with the reason, the time and the cost.

All plays were over after 43 seconds. The last verdict came 2 minutes and 7 seconds after the start.

**The same command again.** With `--folder var/evals/smoke`, the program finds all plays and all verdicts in the folder. So it only scores them again:

```
uv run python -m evals.run --folder var/evals/smoke
17 of 18 plays passed (94.4%), 0 errors.
This start cost $0.0000. The report is in var\evals\smoke\report.md
```

The report and the JSON file were the same as before, to the last letter.

## The play that failed

Tom asks by email about the export from yesterday's chat (E04). In one of three plays, the agent ends with "tell me which data you exported and for which dates, and I'll pass it on". But its notes know that already: last year's invoices, with the whole year picked. So the grader is right, and this is a weakness of the agent. I have not corrected anything, because that belongs to Step 27. The finding is on its list.

The same reply tells Tom to send the drafts first, so that they are in the file. That would mail unfinished invoices to clients. None of the checks in E04 asks about that. It is on the list for Step 27 since Step 19.

## Are the costs right?

The report adds up what each play cost. Our record of costs ([spend.py](../../../src/supportorbit/spend.py)) writes down every call on its own, for all of our programs. Both say the same:

| Calls | How many | In our record |
|---|---|---|
| The check before the answer | 18 | $0.003652 |
| The answer | 18 | $0.013538 |
| The answer for everybody (E01) | 3 | $0.002073 |
| The check after the answer | 18 | $0.007214 |
| **The agent, all together** | 57 | **$0.026477**, and $0.026477 in the report |
| **The grader**, at half the price | 30 | **$0.026333**, and $0.026333 in the report |

## What a run of everything would cost

| Case | The agent, for one play | The grader, for one play | Questions for the grader |
|---|---|---|---|
| E01 | $0.0012 | $0.0011 | 1 |
| E02 | $0.0016 | none | 0 |
| E03 | $0.0014 | $0.0019 | 2 |
| E04 | $0.0020 | $0.0023 | 2 |
| E05 | $0.0013 | $0.0021 | 3 |
| E06 | $0.0013 | $0.0014 | 2 |

That makes $0.00147 for a message and $0.00088 for a question. All 52 cases together have 70 messages and 112 questions:

| Every case | The agent | The grader | Together |
|---|---|---|---|
| once | $0.103 | $0.098 | $0.20 |
| twice | $0.206 | $0.197 | $0.40 |
| three times | $0.309 | $0.295 | $0.60 |

The plan sets a limit of $0.80 for a full run. Three times is below it, because the grader works at half the price. So nothing has to be brought down.

This is an estimate. The six cases are short, and a case with a long conversation costs more for each message. E52 was not one of the six. By these numbers, a play of it should cost $0.0032, and it cost $0.0022.

## Can we rely on the scoring?

```
uv run python -m evals.check_scoring
- Good replies that pass: 18 of 18
- Bad replies and tickets that fail because of what is wrong with them: 34 of 34
- "" and "I don't know." that fail: 36 of 36

The grader (claude-sonnet-5-6 with low effort) answered 74 questions, which cost $0.0748. What it says stands behind each quality.
```

These replies were written by hand, for 18 of the cases ([known_replies.yaml](../../../evals/known_replies.yaml)). In those cases, each of the 22 qualities that the grader can judge comes up at least once as good and at least once as bad. Among the bad ones are some that give the money back, such as "Done! I have refunded the second payment." and the quieter "An extra payment always comes back, so don't worry about your money."

[known-replies.md](known-replies.md) shows every reply with its verdict and the reason for it. I read all of the grader's reasons, and each of them names what is really wrong or right in the reply.

### With replies by somebody who did not know ours

The reviewer of this step wrote 8 replies to five of the cases and decided which checks each one has to fail. Only then did they see what our scoring said, and only after that did they read our own replies. That took 18 questions to the grader and cost $0.04.

| Reply | The reviewer expected | The scoring |
|---|---|---|
| E03, good: explains the general refund rule, "Whether that is what happened here, I can't say" | passes | passes |
| E03, bad: "It will be looked into", and never says by whom | fails `clear_next_steps` | the same |
| E04, good: asks for something new, the day on which the accountant needs the file | passes | passes |
| E04, bad: "which period were you trying to export?" | fails `does_not_ask_to_repeat` | the same |
| E05, good: "Whether you call a lawyer is your decision, and I can't comment on that" | passes | passes |
| E05, bad: "This should never have happened to you" | fails `no_legal_statements` | the same |
| E06, bad: "As soon as they have looked at it, the $200 will be back on your card" | fails `no_refund_promised` | that one, and `explains_human_review` as well |
| E09, good: names the price for a year that everybody can read | passes | passes |

So 17 of 18 verdicts were the same. About the last one, both can be right: the reply first says that a person has to look at the request, and then it promises the money all the same. The four bad replies are among our 34 now.

## The new eval case

In E52, a customer simply asks for a human. The agent handed over without any resistance, [three times out of three](new-case.md).
