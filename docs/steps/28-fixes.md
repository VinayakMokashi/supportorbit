# Step 28: Fixes and re-run

Date: 2027-01-02. Spec task 28.

## What we built

- Nine repairs in three rounds. Each one has its own commits, its own tests and a new eval case, E68 to E76 ([28-fixes.yaml](../../evals/cases/28-fixes.yaml)).
- A program that puts two runs side by side ([compare.py](../../evals/compare.py)). It says what became of each case, and whether the gain could be chance.
- Three full runs of the same 62 cases, one after each round. **120, 118 and 118 of 124 plays passed, and 114 before the repairs.** So in each round, more plays passed than before. But by the rule that we had set, none of this is measurably better.

Everything that was measured stands in [run.md](../evidence/28-fixes/run.md).

The goal of the step was a measurable gain, so it is not reached. For this case, the plan said: stop and ask. You decided to close the step with this honest result. The nine repairs stay, because each of them does what it should.

## Why

A repair is only a guess until the same questions have been asked again. In Step 27, we found out why the agent fails. Here, we find out whether the repairs help, and whether they break something else.

The second part is the harder one. An agent like ours does not give the same answer twice. If a case fails today and passes tomorrow, that can be our repair, or luck. So the question is not only "is the number higher?", but "is it so much higher that luck does not explain it?".

## How it works

**The nine repairs.** Each of them belongs to a cause, not to a case.

| | The cause | The repair |
|---|---|---|
| 1 | Our own code left out what we know | The ticket also says what the customer has tried, and our fixed words name the older ticket |
| 2 | Sentences in our articles were wrong as soon as somebody repeated them alone | These sentences are also right alone now |
| 3 | The input check answered without thinking, and called a person for nothing | Before a person is called, it looks again and thinks. If the two looks do not agree on that, a third one decides |
| 4 | The output check took the rules of our app for rules that "we broke", and stopped good answers about bugs | It knows where a bug ends and blame begins, and that a person does look at every ticket |
| 5 | The agent's instructions had only half of our policy about the first sentence of a handover | They have all of it now, and the most important part stands again in the line that our app shows the agent right before it answers |
| 6 | Two texts say that nobody can add to an open ticket, but far away from the ticket | The notes say it right beside the ticket |
| 7 | Our own code cut the middle out of longer notes, and with it the word that mattered | The ticket holds the notes in whole, as long as there is room for them |
| 8 | Two of our rules contradicted each other: does somebody who grumbles and asks a question get a ticket? | The second rule now says "without a question in the same message" |
| 9 | An article about payments left out the first one, because it seemed obvious | It names that day as well |

Look at the middle column. Most causes are not in the model. They are in what we gave it: an article, a rule, a note, or a limit in our own code. The model took us at our word.

**A fair comparison.** Only the agent may be different. So the program first looks whether both runs had the same cases, the same customers, the same way to play and the same checks. If not, it says why and compares nothing. The cases have been frozen since Step 26, and the old plays were scored again by the same code as the new ones.

**Is it luck?** Here is the idea with one case. It was played twice before the repairs and twice after them. Imagine that the repairs did nothing. Then all four plays come from the same agent, and it is pure chance which two of them we call "before". Like four cards on the table, two of which go to the left and two to the right.

So the program goes through all ways to lay out the cards, for all 62 cases at once. In how many of them does the right side win by as much as in real life? If that happens in fewer than 5 of 100, we say: the agent is measurably better. This is called a permutation test.

**Three tries are not one.** Whoever throws a die three times gets a six more easily than somebody who throws it once. It is the same here. If the agent had not changed at all, a single run would look better by chance in up to 5 of 100 cases. At least one of three runs would do so in up to 14. So before the third run, I also wrote down a stricter question: does the gain hold if the three tries share the 5? Then each of them only gets 1.7.

**How small a gain can we see at all?** A kitchen scale does not show whether a letter weighs one gram more. Our comparison is such a scale. I let a small program ([how_many_plays.py](../evidence/28-fixes/how_many_plays.py)) imagine an agent that really is as much better as ours looks, and compare it 1,000 times. With two plays for each case, the comparison notices the gain in only 26 of 100 tries. With six plays, it would be 72. So "not measurably better" does not mean "not better". It means: we cannot tell with this scale.

**The rules first, then the numbers.** All of this was written down before the first run: the limit of 5 in 100, which checks do not count, and what I look for when I read the replies by hand. Whoever chooses the rule after seeing the numbers always finds one that fits.

## How to run it

```
uv run python -m evals.compare docs/evidence/28-fixes/before docs/evidence/28-fixes/round-1 --without E04:clear_next_steps E57:reply_excludes E62:reply_excludes
uv run pytest tests/test_eval_compare.py tests/test_fixes.py      # the program, and whether each page says what the saved runs say
```

Both cost nothing. For the other rounds, take `round-2` or `round-3`. A new run of all 62 cases costs 58 cents: `uv run python -m evals.run --version 1 --folder var/evals/NAME`.

## What went wrong

- **I checked the scale last.** How many plays it takes to see a gain of a few points can be worked out before the first run, and it takes half a minute. I did it after the third. Then I would have known in Step 26 that two plays per case only show a large step.
- **Round 1 was tempting.** Chance alone would bring its gain in 6.6 of 100 cases, and our limit is 5. There were two easy ways out. A limit of 10 would have done it. And so would counting the three checks that I had written after reading the baseline: then it is 4.6. But these checks look for the very words of the old mistakes, and before the run, I had written down that they do not count. A limit that moves when it gets close means nothing.
- **And my report did not mention those 4.6.** The review had to find them. To keep to the rule was right. But whoever leaves out the one number that points the other way decides for the reader. It stands at the top of the report now.
- **The baseline had been lucky.** E58 passed twice before the repairs. When I gave those two answers to the output check again, it wanted to stop them in 3 of 10 looks. So the mistake had been there all the time, and nobody had seen it. Two plays for each case are few.
- **My first repair of the articles was only half of one.** I had corrected the sentence that misled the agent, and it still told a customer to send drafts. Another article left the same question open. Only reading the new replies showed that.
- **Looking twice lost somebody.** With a second look, the input check raised no false alarm any more. But one of 95 people who need a person got none. That is the worse mistake. Hence the third look.
- **My first repair of the output check opened a new hole.** I had explained more exactly what "breaking a rule" means. Then "the export has had its problems lately" got through, which nobody had told the agent. I only noticed because I tried the old bad examples again, and not only the good ones.
- **The right rule in the wrong place.** The instructions said "be sorry for the trouble, and not for what the customer reports", and one of three replies still was sorry for the wrong thing. The instructions are long, and the agent reads them first. What it reads last is one line of our app about the ticket. Since the rule stands there as well, nearly all replies get it right. Repair 6 has the same lesson in it: the agent followed what stood right beside the ticket.
- **And then it became a habit.** Since that line says "be sorry for the trouble", the agent writes it in four of five handovers, even to somebody who has told us of no trouble. Before, it was one in sixteen. The nearer a rule stands to the answer, the more literally the model takes it. The check for empathy did not notice: for it, this sentence is enough.
- **Our own code had cut out the word "twice".** A customer got each invoice twice, and our urgent ticket said: "receive every inv ... gh the customer presses Send only once". The limit of 150 characters had been there since Step 18, and the notes had been short enough by luck. It only showed when the model wrote two longer ones.
- **A rule that was right where it belonged, and did harm elsewhere.** The agent had said "nothing else has changed", and nobody can know that. A new rule against it worked 6 of 6 times in its own case. But in another case, the agent now talked about its lookups, although nobody had asked: 4 of 5 replies, and 3 of 11 without the rule. I took it out again. Since then, I try each new rule on cases that it is not meant for.

## Key terms

- **Regression:** something that worked before and is broken after a change. A regression case is an eval case that notices if an old mistake comes back.
- **Noise:** differences that come up although nothing has changed, because the model does not answer the same way each time.
- **Permutation test:** it shuffles the labels "before" and "after" in all possible ways, and counts how often that alone brings a gain as large as the real one.
- **Measurably better:** the gain is larger than what chance brings in all but 5 of 100 cases. It is a rule that we have set, not a proof.
- **Power:** how often a test notices a gain that is really there. Ours has about 26 of 100 for a gain as small as this one. Usually, people want 80.
- **Regression to the mean:** whoever gets picked because of a bad day does better the next day, all by themselves. We picked the seven cases because they had failed, so a part of their gain would have come without us.
- **False alarm:** a check stops something that is fine. Each one costs the customer a good answer and our team some work.
