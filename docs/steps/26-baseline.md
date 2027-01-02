# Step 26: Baseline

Date: 2027-01-02. Spec task 26.

## What we built

- Ten new eval cases, E53 to E62. Each one replays a conversation from our made-up data, with the same words of the customer ([26-baseline.yaml](../../evals/cases/26-baseline.yaml)). The eleventh conversation is E04, which we already had.
- A past that fits. A replay knows only what happened before that conversation ([play.py](../../evals/play.py)).
- Version 1 of the eval set: 62 cases, frozen ([versions.yaml](../../evals/versions.yaml)).
- The **baseline**, which is the first full run. It is the number that every later change is measured against.

**114 of 124 plays passed: 91.9%.** [This is what came out](../evidence/26-baseline/run.md). Step 27 then corrected some of the checks, and with these, the same plays get 111 of 124.

## Why

In Step 28, we repair the agent and want to say: "It is better now." For that, we need to know how good it was before. Whoever only measures afterwards has a number, but nothing to compare it with.

The score has to come first, before we look for reasons and repair anything. Otherwise it is tempting to measure a little later, when the worst is already gone, or to drop a case that looks bad.

## How it works

**A replay.** In Step 4, we made up eleven conversations. They are the past of our customers. Now the same customers write the same words once more, and the real agent answers. For each conversation, I wrote down what should happen. This is called a label. It comes from our support policy, and not from the old answer in the data, because that one was made up too.

**Only what happened before.** Normally, each play begins with the whole past. For a replay, that would be wrong. Priya complains about two reminders, and the past already holds this very complaint, with its ticket. Then a first complaint looks like a repeated one, and the agent would be right to treat it as urgent. So the player cuts the past off where the conversation begins. And it moves the rest closer, because the replay is played as if it were from today. What happened the day before is still "yesterday".

**Frozen.** In Step 28, we play the same cases again. If somebody changes one of them in between, the two scores say nothing. So each case gets a mark of twelve letters and digits, which is worked out from the customer's words and the checks. If one letter changes, the mark is another one, and a test fails. New cases are welcome, but they do not belong to version 1.

A mistake in a check can still be repaired. Then the old plays are scored again with the right check, which costs next to nothing. [evals/README.md](../../evals/README.md) says how.

**Twice, not three times.** The plan said three times. But one round of all cases costs about 29 cents. Three rounds now and three in Step 28 would be $1.72, and $1.27 was left when this step began. So each case is played twice, now and in Step 28. I decided that before I had seen any result.

**What the score says, and what it does not.**

- It wobbles. The first round had 94% and the second one 90%. Six of the eight cases with a failure passed once and failed once. So a score that is two or three points higher proves nothing yet. In Step 28, we look at each case as well.
- It is no promise for real customers. These are the cases that we have thought of, and the agent was built with most of them in view.
- It only knows what the checks ask for. The reviewer read all 124 plays and found ten that passed although something in them is wrong. In four of them, the agent advises to send the drafts, and that would mail unfinished invoices to clients. No check asks about that yet.
- The average hides something. Two cases failed both times, E33 and E37. In both, somebody comes back because a problem is still there. For such a customer, it does not matter that the export question works every time.

**Errors stand apart.** If the model cannot be reached, that says nothing about the agent. So the report has a list of its own for that. In this run, it is empty.

**The number can be checked.** The whole run is in the repo: each message, each call of the model, each verdict with its reason. A test works the score out again from the raw rows, without the code that wrote the report ([test_baseline.py](../../tests/test_baseline.py)). That is also our safe copy. Steps 27 and 28 need these plays, and to play them again would cost 57 cents.

## How to run it

```
uv run python -m evals.run --version 1                          # version 1, each case twice: 57 cents, 8 minutes
uv run python -m evals.versions                                 # the mark of each case, as it is now
cp -r docs/evidence/26-baseline/baseline var/baseline           # a copy of the saved run
uv run python -m evals.run --folder var/baseline                # scores it again
uv run pytest tests/test_baseline.py tests/test_eval_versions.py tests/test_eval_cases.py tests/test_eval_play.py
```

The last three lines cost nothing, as long as no check has changed.

## What went wrong

- **A conversation got a number that was taken.** Before I paid for a run, I played the ten new cases with replies that I had written by hand. The very first one had two tickets, and not one. V-01 is our oldest conversation, so its replay has no past at all. And our database only begins to count when the first conversation is written. So the new one got the number V-01 again, and with it the old ticket of V-01. The real app always has a past, so no customer could have met this. It is repaired, with a test.
- **A mark looked like a number.** The mark of E31 was `518474302292`. YAML takes that for a number, and a number is not equal to a text. So my program did not recognise version 1 in its own list. Now the marks stand in quotation marks.
- **Four checks were too strict, and two were too kind.** The reviewer wrote replies of their own. Good ones failed because they said "clear the filters" and not "Clear filters", which is the name of the button. And "We should have written to you in the morning" passed, although our policy forbids to admit a fault before somebody has looked into it. I repaired both before the run. When I check my own labels, I read the words that I have in mind. Somebody else reads the ones that are there.
- **A new kind of check would have changed every mark.** The mark also held everything that a case does not use. So with the first new check, all 62 marks would have been new, and nobody would have seen that one case had really changed. And the command played version 1 without looking at the marks first. The reviewer found both.
- **My test of the tests was wrong at first.** I put 50 mistakes into a copy of the code, one at a time, to see if a test fails. In the first try, all mistakes in the player were noticed, but always by the same test, and it had nothing to do with most of them. Something was left over from one copy to the next, so this test failed in any case. If I had only counted, I would have been happy. With that put right, seven mistakes got through, and I wrote tests for them. Then the reviewer planted five others, and not one was noticed. Now the tests notice all of them but one: a wrong label. Only somebody who reads the policy can find that, and the reviewer did so for all ten cases.
- **The run cost more than I had worked out:** 57 cents, and not 49. My number came from the six sample queries, where the grader has little to read. In most other cases, it also gets an article, the notes or a ticket.

## Key terms

- **Baseline:** the first measurement, taken before any change. Later results are compared with it.
- **Label:** what should happen in a case, written down by a person before anybody sees the result.
- **Replay:** an old conversation that is played again, with the same words of the customer.
- **Frozen set:** test cases that nobody may change, so that two measurements can be compared.
- **Fingerprint:** a short text worked out from a longer one. If one letter of the long text changes, the fingerprint is another one. Our marks are made this way.
- **Noise:** the part of a result that is chance. If you measure twice and nothing has changed, the two numbers still differ a little.
- **Raw data:** the single results behind a number. With them, anybody can check it.
