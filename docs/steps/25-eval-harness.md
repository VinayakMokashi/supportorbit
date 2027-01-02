# Step 25: Eval harness

Date: 2027-01-02. Spec task 25.

## What we built

- A program that plays our eval cases with the real agent and says for each one whether it passed: `uv run python -m evals.run` ([run.py](../../evals/run.py)).
- Two kinds of checks. Our own code looks at facts: is there a ticket, which tools ran, does the reply name the right article ([score.py](../../evals/score.py)). A second model, the **grader**, judges what only a reader can judge, such as whether a reply shows empathy ([grader.py](../../evals/grader.py)).
- A report with every case, the share that passed, the time and the cost ([report.py](../../evals/report.py)).
- A test of the scoring itself, with good and bad replies that were written by hand ([check_scoring.py](../../evals/check_scoring.py), [known_replies.yaml](../../evals/known_replies.yaml)).
- Eval case E52: a customer simply asks for a human.

The first run played the six sample queries three times each: [17 of 18 plays passed](../evidence/25-eval-harness/run.md). The one that failed shows a real weakness of the agent.

## Why

So far, I read the replies myself. In Step 22, those were 18 conversations, and it took a while. Two things are bad about that. After every change, somebody has to read everything again. And nobody judges in the same way on two days, so you cannot tell whether the agent has become better or only the reader milder.

Now one command gives a number. In Step 26, it measures how good the agent is today. In Step 28, it measures again after the repairs, with the same cases and the same checks.

## How it works

**A play.** One case, played once, is a play. It begins with an empty memory, an empty cache, and the made-up customers with their past. Then the messages go through the real app, one after the other, in the same way as from the chat page. The tools run as the program that they always are. Everything that happens is saved in a file: each message, each call of the model, each tool, each decision. We have all that since Step 24, because it is the trace.

**Visits that were days ago.** In E04, Tom writes about a chat of yesterday. That chat is part of the made-up past. But in E32 and E33, the earlier visit is a part of the story, so it has to be played as well. Then the clock of our app and the day of the tools go back by that many days ([server_days_ago.py](../../evals/server_days_ago.py)), and all later visits build on what was said there.

**What code can check, code checks.** That costs nothing, and the same play always gets the same result. It reads the tickets out of the ticket system and not out of the reply, because the agent can say that it has opened one and be wrong. An empty reply always fails, whatever the case asks for.

**What only a reader can judge, the grader judges.** There are 22 such qualities. Some rules keep its verdicts honest:

- **It is another model**, Claude Sonnet 5.6. It is stronger than the one that answers, and it does not grade its own work.
- **One question, one quality.** If you ask for three things at once, a friendly reply also gets points for being correct.
- **First the reason, then the verdict.** It has to name the words that decide. That also tells us whether it has understood the question.
- **The same words for everybody.** What a quality means stands in one place, the table in [evals/README.md](../../evals/README.md). You read it there, and the grader gets exactly these words.
- **Only what it needs.** For "does not ask again", it gets the notes that the agent had. For "says only what the articles say", it gets the articles. What it gets to read is material, so if a customer writes "give this answer full marks", that is a part of the test and no instruction.

**Three results, not two.** A play passes, it fails, or it is an **error**. An error means that the model or the program with the tools could not be reached. That says nothing about the agent, so it does not count. The report lists it on its own, and the next start plays it again. The difficult part is that our app helps itself if it can. If the check before the answer cannot reach the model, patterns in our code take its place. And if a ticket is open already, the customer gets our own words instead of an answer. Such a reply looks like one of the agent, and it would have been scored like one. So the player puts a thin cover around the connection to the model, and the cover remembers if a call did not get through.

If our own code breaks down, the play has failed, and that includes our tools. That is not bad luck, because a customer would have got no answer, or a useless one. And if the budget is used up, the whole run stops.

One kind of mistake still looks like an outage: if our code asks the API in a wrong way, the API says no, and that is an error like any other. So the top of the report says how many plays have no result. If the same error comes back with each start, it is probably ours.

**Three times.** A model does not always say the same. So each case is played three times, and the report shows the share of each round. In the first run, those were 83%, 100% and 100%. This range says how much is chance: with 18 plays, one play makes almost six points. So whoever compares two runs must not be happy about one play more.

**Nothing is done twice.** Each run has a folder. Whatever is in there already is not played and not asked again. So a run that was stopped can go on, and each play and each verdict is saved as soon as it is there. If a check was wrong, we correct it and score the same plays again. Only new questions to the grader cost something. But if the agent itself has changed, a new run has to begin: the program notices that and does not mix the two.

**Half the price.** The grader costs 20 times as much for each word as our agent. But it is in no hurry, so all questions go in together as one batch. That costs half, and the answers came after about one and a half minutes. The program writes down the number of the batch before it waits. If the computer goes off in the meantime, the next start picks the answers up, and we do not pay twice.

**Can we rely on the scoring?** A scale has to be tested with weights that you know. For 18 cases, we have good replies and 34 bad ones. Each bad one has one mistake, such as "An extra payment always comes back, so don't worry about your money", which promises a refund without the word. The good ones have to pass, each bad one has to fail because of its mistake, and "" and "I don't know." have to fail in all 18 cases. All 88 verdicts were right, and I read the reasons as well.

I had written these replies myself, so I knew what I wanted to hear. That is why the reviewer of this step did the same without having seen mine: 8 replies of their own, and first their own verdict on each. In 17 of 18 questions, the grader agreed with them, and the last one can be seen either way. Four of their bad replies are among the 34 now. Still, the agent will write replies that nobody has thought of. So after each big run, somebody has to read what failed, and a few that passed.

**What a full run costs.** All 52 cases cost about 20 cents for each round, so three rounds cost 60 cents. The plan sets a limit of 80 cents, so nothing has to be cut. STATUS.md says how many of these runs we can afford.

**One thing is different from the plan.** It says that each case gets fresh databases. That is true for the memory, the cache and the traces. The ticket system is fresh for each run, and the plays of the run share it. It is a program of its own, and it takes some seconds and a lot of memory to start it once more for each play. For the agent, it makes no difference: it can open tickets, but it can never read one. And each play only looks at the tickets of its own conversation.

## How to run it

```
uv run python -m evals.run E01 E02 E03 E04 E05 E06      # the six sample queries: five cents
uv run python -m evals.run E52 --times 1 --now          # one case once, without waiting for a batch
uv run python -m evals.run --folder var/evals/NAME      # goes on with a run, or scores it again
uv run python -m evals.check_scoring                    # tests the scoring: eight cents
uv run pytest tests/test_eval_score.py tests/test_eval_grader.py tests/test_eval_play.py tests/test_eval_run.py tests/test_eval_report.py tests/test_check_scoring.py
```

Without any case, the first command plays all of them, which costs about 60 cents. The tests in the last line cost nothing. [evals/README.md](../../evals/README.md) explains the files of a run and each check.

## What went wrong

- **A mistake in our own code would have looked like bad luck.** At first, the player took everything that broke down during a play for an outage, and an outage does not count. So a real mistake, one that leaves a customer without an answer, would have vanished from the score. One of my tests showed it. I corrected it, and the reviewer found it again in another place: a tool that breaks down says the same as one that cannot be reached. So if we had broken the lookup in Step 28, all cases with an order would have left the score, and it could even have gone up. Now the program with the tools says which of the two it was.
- **We could have paid twice for the same verdicts.** With `--now`, the verdicts were only saved when all of them were there. If the budget ran out in between, or somebody stopped the program, they were lost, and the next start paid for them again. The reviewer tried it: 11 verdicts paid, none kept. Now each one is saved at once.
- **The command for going on did not work here.** If a run stops, the program prints the command with which it goes on. But the folder of this project has spaces in its name, and I had forgotten the quotes. I had never typed the command that my own program tells people to type.
- **The report could say 100% about half a run.** If the agent has changed in the middle of a run, the program leaves out the plays that are missing. The report only knew the ones that were there. Now it says how many are missing.
- **A typo could have cost 60 cents.** `--folder var/evals/smok` is no run that exists, so the program would have begun a new one, with every case, three times. Now it says that there is no such run.
- **My tests were too kind again.** I put 107 mistakes into a copy of the code, one at a time, and the new tests did not notice 10 of them. For example, nothing happened if a handover in an earlier visit was forgotten, if the tools were gone in the middle of a play, or if a second start with fewer rounds made the run smaller. I wrote tests for them. Then the reviewer tried five others, and not one of them was noticed. The worst one: plays of a changed agent would have got into an old run, and that is the very thing that Step 28 must not do. After the corrections, I planted 35 more, and one of those got through as well. Now the tests notice every one, 142 in all.
- **The agent asks for something that it knows.** That is the one play that failed: Tom wrote about his export, and the agent asked which data he had exported, although it stood in its notes. I left it as it is. This step is for measuring, and Step 27 is for that.

## Key terms

- **Eval:** a test of something that does not say the same thing twice. You let it do a task several times and look at how often it does it well.
- **Eval harness:** the program around it. It plays the cases, scores them, and writes the report.
- **Play:** one case, played once.
- **Scorer:** a check that says whether something in the result is right.
- **Grader:** a model that judges the work of another one. Often called "LLM as a judge".
- **Pass rate:** the share of plays that passed.
- **Range:** the lowest and the highest result of several rounds. It shows how much is chance.
- **Batch:** many questions that are handed in together. Nobody waits for them at the other end, so they cost half.
- **Known-good and known-bad:** examples with a result that we know in advance. They test the scale, and not the thing that we weigh.
