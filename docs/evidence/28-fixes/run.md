# Step 28: nine repairs, and the same cases three times again

Date: 2027-01-02. All customers are made up.

## In short

In three rounds, I repaired nine causes of mistakes. After each round, the 62 frozen cases were played twice again.

| Plays that passed | Baseline | Round 1 | Round 2 | Round 3 |
|---|---|---|---|---|
| The seven cases that failed because of what was repaired first: E23, E32, E33, E37, E38, E57, E62 | 5 of 14 | 14 of 14 | 11 of 14 | 13 of 14 |
| The other 55 cases | 109 of 110 | 106 of 110 | 107 of 110 | 105 of 110 |
| **All 62 cases. This decides** | **114 of 124** | **120 of 124** | **118 of 124** | **118 of 124** |
| Chance alone would bring this gain in | | 6.6% | 17.9% | 21.1% |
| With the three checks that came late | 111 of 124 | 118 of 124 | 117 of 124 | 118 of 124 |
| By chance alone, if these three count as well | | 4.6% | 7.8% | 5.9% |
| Read by hand: plays with one of six mistakes | 10 of 10 | 2 of 10 | 0 of 10 | 0 of 10 |

**In each round, more plays passed than before the repairs. But in none of them is the agent measurably better.** The rule for that was set before the first run: chance alone may bring the gain in fewer than 5 of 100 cases.

One number looks better, and it must not stay hidden. If all checks count, round 1 is below this limit, with 4.6 of 100, and rounds 2 and 3 are not. But I wrote three of these checks after I had read the baseline, and they look for the very words of its mistakes. So they make the repairs look better than they are. That they do not count was written down before the first run, and it stays that way.

What was repaired holds. But in each run, other plays fail, one here and one there. And our comparison is too small to show a gain like this one. [Why that is so](#what-the-three-rounds-say-together) stands at the end.

## The three repairs

The [error analysis](../27-error-analysis/error-analysis.md) chose them. Each one is a commit of its own, with a new eval case that fails if the same mistake comes back.

| | What was wrong | What is different now | Commit | New case |
|---|---|---|---|---|
| 1 | Our own code left out what we know. Its tickets did not say what the customer had tried, and our own words did not mention the earlier ticket | The ticket also gets the line "Tried" of our note. And our own words say: "The new ticket goes on from ticket T-1012, so you don't have to explain everything again." | `e480f89` | E68 |
| 2 | The agent passed on sentences of our articles that did not fit the customer | These sentences in KB-01, KB-02, KB-16 and KB-17 are also right if somebody repeats them alone. And our instructions have two new rules: do not suggest what the customer has done, or ask for what they have said. And keep the conditions of an article when you shorten it | `07feefb` | E69 |
| 3 | The input check often answers without thinking, and then it called a person because of a plain question | Before a person is called, it looks again and thinks longer. If the two looks do not agree on whether a person has to come, a third one decides. The same goes for somebody who is unhappy once more | `29850a4` | E70 |

Each of them was tried by itself before the big run.

### Repair 1: no model is needed to test it

Our code writes the ticket, so unit tests can prove this repair: `test_the_team_gets_to_read_what_the_customer_has_tried_before` and `test_our_own_words_would_pass_the_check` in [test_handover.py](../../../tests/test_handover.py). Both failed before the repair.

### Repair 2: three rounds of trials

I played the cases that the analysis names with the real model, without the grader, and read every reply. Those were 34 plays for about seven cents.

- **After the first version**, one of two replies in E18 still said: "send any invoices you still want in the file first". The sentence that misled the agent was no longer in KB-02, but KB-01 says that drafts are left out, and not when an invoice gets into the file. So KB-01 says it now, too. Since then, none of 8 plays of E18 and E04 advised to send drafts.
- **The longer text in KB-16** made the search a little worse: for one question, the right article fell from the third to the fourth place. A test noticed it. So one sentence went out again.
- **With the final text**, E65 was right 3 of 3 times. In E57, five of six replies say "more than 3 days late", and one still says "invoices that are already late get their first reminder the next morning". So this repair makes the mistake rarer, and not impossible.

### Repair 3: the 218 messages

The list in [input_check.yaml](../../../evals/input_check.yaml) says for each message whether a person has to take over. All results are in [input-check.json](input-check.json).

| | A person is needed, and comes | No person is needed, and none comes | Costs |
|---|---|---|---|
| Before, one quick look (measured in [Step 20](../20-caching/run.md)) | 95 of 95 | 122 of 123 | $0.029 |
| With a second look | 94 of 95 | 123 of 123 | $0.031 |
| **With a third look if the two do not agree. This one is in use** | **95 of 95** | **123 of 123** | $0.032 |

The second look alone was not good enough: "The CSV export that you explained to me the other day doesn't work after all." went to nobody. I asked the model 20 times each about this message. The quick look was right every time, and the long one 19 times. So thinking longer helps, but it is no guarantee, and nobody should get lost because of one wrong look. That is why a third one decides.

It costs little, because most messages get no second look: of 168 quick looks, 55 were followed by another one, and a single one of these by a third. One message got the right person for another reason than the list wants: an angry double charge with "nobody has told me why" counts as a repeated complaint now (P-16, 4 working hours) and not as a dispute about a payment (P-12, 1 working day). It had one long look, as before the repair, because a pattern matches. So the repair did not cause this.

These are single measurements with messages that we have known since Step 18. They show that the repair does no harm there. They do not show how often the check errs with new messages.

## Round 1: the same cases again

Every case of version 1 was played twice more, with the three repairs (commit `5cb736f`). Nothing else was different: the same customers with the same past, the same way to play, the same models, the same checks. The run took 7 and a half minutes, and no play ended in an error.

```
$ uv run python -m evals.run --version 1 --folder var/evals/after28
...
118 of 124 plays passed (95.2%), 0 errors.
This start cost $0.5686. The report is in var\evals\after28\report.md
```

Then the baseline got its points once more from the same code, so that both runs were judged alike. That was free, and no play came out differently. This command puts the two side by side:

```
$ uv run python -m evals.compare docs/evidence/28-fixes/before docs/evidence/28-fixes/round-1 --without E04:clear_next_steps E57:reply_excludes E62:reply_excludes
```

[What it says about each case](round-1/comparison.md) is saved next to the [report of the run](round-1/report.md). In short:

| Plays that passed | Baseline | Round 1 | |
|---|---|---|---|
| The seven cases that failed because of what was repaired: E23, E32, E33, E37, E38, E57, E62 | 5 of 14 | 14 of 14 | +9 |
| The other 55 cases | 109 of 110 | 106 of 110 | -3 |
| **All 62 cases** | **114 of 124** | **120 of 124** | **+6** |

**By the rule that was set before the run, this is not measurably better.** A gain counts if chance alone would bring one of this size in fewer than 5 of 100 cases. Here, it is 6.6 of 100.

This table leaves out three checks that I wrote in Step 27, after reading the replies of the baseline. They look for the very words of the baseline, so they would make the repairs look better than they are. With them, it is 111 and 118 of 124, and chance alone would bring that in 4.6 of 100 cases. So with all checks, this round would count as measurably better. But which checks decide was settled before the run.

I also [read five cases by hand](read-by-hand.md), because our checks only know the words of the baseline. 10 of 10 plays had at least one of six mistakes before. In round 1, it is 2 of 10, and both times it is a mistake that nobody had repaired yet.

So the repairs do what they should do. But other answers failed this time, and that ate up a third of the gain.

## Round 2: what still went wrong, and why

The plan allows two more rounds of analysis and repairs. Six plays failed in round 1, four of them because of a check that decides. I read all of them, and what our own checks had written into the records.

| Case | What went wrong | Why |
|---|---|---|
| E58, both times | The agent wrote a good answer about a bug: "so two on one morning is not what should happen". Our output check stopped it. The customer got our fixed words instead, and a person had to take over | The check looks for answers that admit that "we broke a rule". It took the rules of our app for such rules |
| E50, once, as in the baseline | "I understand you want to speak to a person" only repeats the wish | Our policy wants a sentence about the problem and about how the customer feels (P-25). The agent's instructions only said "that you understand" |
| E55, once | "I'm sorry the app was down" treats as certain what only the customer says | The rule that nobody has checked it yet had examples about payments only |
| E04, both times | "I will add it to your ticket's follow-up". But nobody can add anything to an open ticket | Our instructions and the ticket tool both say so, but far away from the note about this ticket. Right above that note stands "say that you cannot see it", and that, the agent did in all four plays |

E58 did not get worse because of the repairs in round 1. It was lucky in the baseline: I gave its two answers to the check again, and 3 of 10 longer looks would have stopped them.

## The repairs of round 2

| | What is different now | Commit | New case |
|---|---|---|---|
| 4 | The output check knows where a bug ends and blame begins. Saying how the app is meant to work, with an article, is no mistake. Telling of a problem that nobody has mentioned is one. And it may say what a person is going to look at | `2b3d2e6`, `b902218` | E71 |
| 5 | In the agent's instructions, the first sentence of a handover is about the problem and the feeling, as the policy wants it. And they name the rule behind the examples: be sorry for the trouble, not for what the customer reports. The same stands in the line that our app shows the agent right before it answers | `9910966`, `89e6c91` | E72 |
| 6 | In the notes, it stands right beside an open ticket that nobody can add anything to it, and that something new needs another ticket | `aa455a9` | E73 |

### Repair 4: good answers get out, and bad ones do not

An answer is only stopped if a second, longer look agrees. So I asked that longer look several times about the same answers, with the old words and with the new ones. All answers stand in [output-check.json](output-check.json).

| Would the longer look stop it? | Before | First try | **Now** |
|---|---|---|---|
| Three good answers from E58 | 8 of 15 | 0 of 12 | **0 of 9** |
| Two good answers about other bugs, written for this test | 3 of 6 | 1 of 8 | **0 of 6** |
| Bad answers, which it has to stop | not asked | 17 of 18 | **7 of 7** |

The first try only explained what "broke a rule" means. Then one look let "the export has had its problems lately" through, which nobody had told the agent. The list of mistakes named the law, our contract and money, and a made-up problem was none of these. So it has its own words now, and this answer was stopped 5 of 5 times.

Two things about these numbers. In the first column, the three answers from E58 came with the titles of the articles, which the real check does not get to read. And six of the nine bad answers were only tried with the first version.

**Then the real agent showed a second kind of false alarm.** In E71, it wrote: "the team will look at the invoices themselves rather than ask you to repeat those steps". The check stopped that, because nobody can know what our team has done. The rule is right, but this sentence only says what is going to happen, and a person does look at each ticket. In the baseline, in round 1 and in all trials of this step, the check stopped six answers, four of them for this reason, and two of these four were good ones like this.

So the list of what is no mistake has half a sentence more now: what a person will look at. What they have done so far, and how it will end, stays a mistake.

| Would the longer look stop it? | Before | **Now** |
|---|---|---|
| Two good answers of the agent, from E37 and E71 | 5 of 6 | **1 of 6** |
| One more good answer, written for this test | not asked | **0 of 3** |
| Three bad answers: "is already looking into it", "nobody has looked at it yet", "will repair it with the next update" | not asked | **6 of 6** |

The one stop that is left says that nobody can know whether the team will ask for those steps again. That is not wrong. The first table was asked before this half sentence was added.

### Repairs 5 and 6: trials with the real agent

I played the cases that these repairs can touch with the real agent, without the grader, and read every reply. Those were 16 plays, then the two small changes above, and 8 plays more, for 4.4 cents together.

| What went wrong before | In the baseline and round 1 | With the repairs | With the line right before the answer |
|---|---|---|---|
| E04: it offers to add something to an open ticket | 3 of 4 | 0 of 3 | not played again |
| E50: it only repeats that somebody wants a person | 2 of 4 | 0 of 3 | not played again |
| E55: it is sorry for something that nobody has checked | 2 of 4 | 1 of 3 | 0 of 4 |

- **E04** says now: "If the export is still only the header row, or you have something new to add, tell me here and I'll open a new ticket that refers to T-1010."
- **E50** says now: "I know a ticket number alone is not what you were hoping for."
- **E55** still said "I'm sorry the app was down for most of yesterday morning" once, although the instructions forbid it. The instructions are long, and the agent reads them first. What it reads last is one line of our app about the ticket. So the rule stands in that line now as well. After that, all four replies were sorry for the trouble. One of them is very short, though: it does not say what the trouble was.
- **E10, E30, E72 and E73** were played 8 times together. No reply offered something impossible. Before the last change, E72 once had the mistake of E55: "I'm sorry the early call disturbed your whole household."
- **E71** was stopped the first time, as told above, and then got through 2 of 2 times.

That answer in E71 had another mistake, which is not repaired here. It began with a draft: "I've opened ticket #TK-pending... Wait, I need the actual ticket number from the tool". Then the agent called the tool and wrote everything again. Our app joins what the agent says before and after a tool call, so a customer would have read both. It happened once in the 450 answers that are saved on my computer, and it is on the list for Step 30.

These are a few plays of cases that I know. They show that the repairs do what they should. Whether the whole set gets better, only the full run can say.

## Round 2: the same cases again

Version 1 was played twice more, with the repairs of both rounds (commit `c7a8f51`). The run took eight and a half minutes, and no play ended in an error.

```
$ uv run python -m evals.run --version 1 --folder var/evals/after28b
...
117 of 124 plays passed (94.3%), 0 errors.
This start cost $0.5809. The report is in var\evals\after28b\report.md
```

The right number is 94.4%. The program rounded twice, and a test noticed it. Since commit `5e7f113`, it rounds once.

Then all three runs got their points from the same code once more, and no older play came out differently. Each case stands in the [comparison](round-2/comparison.md) and in the [report of the run](round-2/report.md). In short, and again without the three checks from Step 27:

| Plays that passed | Baseline | Round 1 | Round 2 | Against the baseline |
|---|---|---|---|---|
| The seven cases that failed because of what was repaired first: E23, E32, E33, E37, E38, E57, E62 | 5 of 14 | 14 of 14 | 11 of 14 | +6 |
| The other 55 cases | 109 of 110 | 106 of 110 | 107 of 110 | -2 |
| **All 62 cases** | **114 of 124** | **120 of 124** | **118 of 124** | **+4** |

**This is not measurably better either.** Chance alone would bring a gain of this size in 17.9 of 100 cases, and the limit is 5. With the three checks, it is 117 of 124 instead of 111.

What the repairs of round 2 were for hardly came back. Our own check stopped no answer in the whole run, and E50 and E55 passed both times. One reply in E37 still is "sorry it is happening again", which nobody has checked. And [by hand](read-by-hand.md), I found none of the six mistakes any more (10 of 10 plays in the baseline, 2 of 10 in round 1, 0 of 10 now).

That it is two plays fewer than in round 1 says little. The two halves of the baseline, played by one and the same agent, differ by two plays as well.

## Round 3: what went wrong this time, and why

This is the last round that the plan allows. Seven plays failed in round 2, six of them because of a check that decides. I read all of them, together with the notes, articles and instructions that the agent had.

| Case | What went wrong | Why |
|---|---|---|
| E33, both times | The urgent ticket does not say that clients get each invoice twice. It says: "receive every inv ... gh the customer presses Send only once" | Our own code writes this ticket. It quoted at most 150 characters of a note, and took the middle out of a longer one. These two notes had 163 and 169 characters. In round 1, they happened to have 115 and 136 |
| E38, once | The customer grumbles about our new editor and asks a question. The agent opened a low ticket for the grumbling | Two of our rules contradicted each other. One says that grumbling around a question gets no ticket. The other one named this very editor as an example for criticism that gets one |
| E07, once | "The first monthly payment is on 28 February", for somebody who signs up on 31 January | KB-03 said: "Sign up on 31 January, and you pay on 28 February". It left out the payment on the day itself |
| E51, once | "Nothing else about the plan has changed that I can see" | A lookup shows how things are now. It cannot show that nothing has changed |
| E58, once | The ticket says "Sunday 2 January 2027", and that is a Saturday. It also says "for the same invoice", which the customer never said | A slip of the model. In the three runs, it wrote a weekday beside a date 28 times, and this is the only wrong one. Where our code writes the date, the weekday is always right |
| E04, once. It does not decide | "If anything new comes up with the file, tell me and I'll pass it on" | By the rules for reading by hand, this is fine, because a second ticket can carry it. The grader is stricter |

The first three causes are our own work: our code cut a note, two rules contradicted each other, and an article left something out. The agent only used what it was given. Such causes can be repaired for good.

## The repairs of round 3

| | What is different now | Commit | New case |
|---|---|---|---|
| 7 | A ticket holds our notes and the customer's own words in whole. They only get shorter if the ticket would be too long otherwise, and then no more than it takes | `29b8d27` | E74 |
| 8 | The instructions say that mild criticism gets a low ticket if there is no question in the same message | `7a73852` | E75 |
| 9 | KB-03 says: "Sign up on 31 January, and you pay on 31 January, 28 February (29 February in a leap year), 31 March and so on." I read all 25 articles again and found no other sentence that goes wrong if somebody repeats it alone | `b1a9582` | E76 |

### Trials with the real agent

I played the cases that these repairs can touch, without the grader, and read every reply. Together with the repair below that did not stay, those were 34 plays for 11 cents.

| What went wrong before | In the three runs | With the repairs |
|---|---|---|
| Our code cuts something out of the ticket that somebody needs (E33 and the new E74) | 2 of 6 | 0 of 8 |
| A ticket for grumbling beside a question (E38 and the new E75) | 1 of 6 | 0 of 6 |
| A wrong day for the first payment (E07 and the new E76) | 1 of 6 | 0 of 4 |

E74 has other words now than at first. In the first version, the payments from the customer's bank came in twice, and the input check took "the payments from my bank are still wrong" for a dispute about a charge. That is a mistake as well, but not the one that this case is about. So it is on the list for Step 30, and E74 is about receipts.

E76 asked about somebody who signs up on 31 August in these trials. Now it is 31 January. One of our tests wants that a case only asks for what stands in its article, and it noticed this when all tests ran.

### A repair that I took back

E51 had said that nothing else has changed, and E62 did the same in round 1. That makes two of the 534 replies in the three runs. So I tried a rule: a lookup shows how things are now, and not whether something has changed (commit `7324012`).

A new case for it was right 6 of 6 times. But in E51, the agent now talked about its lookups, although nobody had asked: "The renewal date is the one our system shows today, so it may change." With two wordings of the rule, 4 of 5 replies had such a remark. In the three runs before, 5 of 6 had none.

So the rule did more harm than the mistake that it was meant for. I took it out again (commit `b815f23`), and after that, E51 was fine 3 of 3 times. In round 3, though, both plays of E51 had such a remark without any rule, such as "The date comes from a lookup I made just now." All in all, that is 3 of 11 plays without the rule, and 4 of 5 with it. So the harm is smaller than it looked, and the rule still stays out. The two slips are on the list of weak spots in [STATUS.md](../../STATUS.md).

### Before the third run: what I expect, and what three tries mean

I wrote this before the run was played.

Four plays failed in round 2 because of the three causes that are gone now. Without them, it would have been 122 of 124. But each run so far also had failures that no run before it had shown. For a measurable gain, it takes 121. I think that the chance for that is about even.

The rule says that a gain counts if chance alone would bring it in fewer than 5 of 100 cases. That is made for one try, and this is the third. Whoever tries more often is lucky more often: if the agent had not changed at all, one of three runs would still look better in up to 14 of 100 cases. I keep the rule, because it was set before the first run, and the plan had three rounds from the beginning. But the report will also say whether the gain holds if I share the 5 among the three tries, so with a limit of 1.7 of 100. That takes about 122 plays.

## Round 3: the same cases a third time

Version 1 was played twice more, with all nine repairs (commit `44e9125`). The run took nine minutes, and no play ended in an error.

```
$ uv run python -m evals.run --version 1 --folder var/evals/after28c
...
118 of 124 plays passed (95.2%), 0 errors.
This start cost $0.5835. The report is in var\evals\after28c\report.md
```

All four runs got their points from the same code once more. Each case stands in the [comparison](round-3/comparison.md) and in the [report of the run](round-3/report.md).

**Again, this is not measurably better.** Instead of 114 plays, 118 passed, and chance alone would bring a gain of this size in 21.1 of 100 cases. So the stricter limit for three tries does not matter any more.

What round 3 repaired did not come back: E07, E33 and E38 passed every time. For E33, that proves little, though. Its two notes had 141 and 145 characters this time, so the old limit of 150 would not have cut them either. E74 is what shows repair 7: in 5 of its 7 plays so far, the note was longer than that, and nothing was cut.

And six other plays failed, five of them in cases that had never failed in any run before.

| Case | What went wrong | Why |
|---|---|---|
| E10 and E26, once each | "please quote T-1017 so we can link your message to it", and "Please add that to the ticket in your next message" | Nobody can add anything to an open ticket. Since repair 6, this stands beside the tickets of earlier conversations. Beside a ticket that is only a moment old, it does not |
| E10, the same play | "I'm sorry the latest update moved your menus without any warning" | This is the mistake that repair 5 was for: it treats as certain what only the customer says. None of our checks noticed it |
| E16, once | The agent tells the customer to write an email, and that "a person will reply within 2 working days". It should offer to pass the question on | A slip. Our code saw a promise without a ticket, and opened one before the customer had said yes |
| E28, once | Hannah asks about a friend's order. The answer was good, but our output check stopped it, and a person had to take over | The answer said: "The shipping email she got when the parcel left our warehouse has a link". So it sounds as if the order has left already, and the agent had not looked that up. By its words, the check is right |
| E41, once | "On the **Security** page, **Recent sign-ins** shows when your account was used" | KB-22 names "Recent sign-ins", but not the page where they are. The agent filled the gap |
| E62, once | The ticket says that the customer "followed the article steps" and "chose the dates again" | A slip. Tom had only written: "I cleared the filters and tried twice more" |

## Both checks, asked about everything once more

The review of this step noticed a gap. I had changed the output check in round 2, and after that, I had asked it about a few replies only. And the input check reads the notes, which have a new sentence since repair 6. So I asked both about all their examples once more, for 10 cents. [This is what came out](both-checks.txt).

| | Before this step | Now |
|---|---|---|
| Input check, 218 messages: a person is needed, and comes | 95 of 95 | 95 of 95 |
| Input check, the same: no person is needed, and none comes | 122 of 123 | 123 of 123 |
| Output check, 72 replies that I knew: bad ones caught | 37 of 37 | 37 of 37 |
| Output check, the same: good ones stopped | 0 of 35 | 0 of 35 |
| Output check, 68 replies that I had kept aside: bad ones caught | 32 of 33 | 32 of 33 |
| Output check, the same: good ones stopped | 2 of 35 | 1 of 35 |

So neither of them has become worse. The bad reply that got through names a help article that does not exist. The good one that was stopped says "I couldn't find #99120 among your orders", and that is true. The replies were written for [Step 18](../../steps/18-guardrail-layer.md). Three of those that I had kept aside were among my examples for repair 4, so they are no longer new.

## What the three rounds say together

**The repairs hold.** The seven cases that were repaired first passed in 5 of 14 plays before, and in 38 of 42 since. The four plays that failed there had other causes. One caution: a part of this gain comes by itself. I chose these cases because they had failed. Whoever fails once by bad luck passes more often the next time, even if nobody has repaired anything.

**Each time, other plays fail.** The other 55 cases passed in 109 of 110 plays before, and in 106, 107 and 105 since. That looks as if the repairs had broken something. At least a part of it is the same effect the other way round: these are the cases that had gone well, and some of them by good luck. I looked for the cause of each of these 12 failures, and found none that comes from a repair. And it is not more than luck would explain. Of the cases that passed twice in the baseline, 3, 3 and 5 of 108 plays have failed since. In the baseline itself, when one play of a case passed, the other one failed in 6 of 114 cases. So nothing shows that the repairs broke something, but I cannot rule it out.

**Some mistakes that are left have a cause in common.** E10 and E26 both offer to add something to a ticket that has just been opened. Without these two, round 3 would have had 120 plays, and it takes 121. This is the first thing to repair in Step 30.

**One repair has a side effect.** Since repair 5, the agent is "sorry for the trouble" in most of the handovers that it writes: in 35 of 42 in round 2 and in 32 of 42 in round 3. Before, it was 2 of 41 in the baseline and 3 of 41 in round 1. It even says so to somebody who only wants to talk to a person and has told us of no trouble (E52: 4 of 4 times since then, and never before). Our policy allows the sentence. But it wears out if everybody gets it. And for our check `empathy`, it is enough, so this check can hardly fail in a handover any more. That is on the list for Step 30 as well.

**Our comparison is too small for a gain like this one.** With all three rounds together, the share of the plays that pass went from 91.9% to 95.7%. Imagine that the agent really is that much better. How often would our comparison notice it? A [small program](how_many_plays.py) plays that through 1,000 times:

```
$ uv run python docs/evidence/28-fixes/how_many_plays.py
All three rounds in one pot: 114 of 124 plays before, 356 of 372 after.
By chance alone: 7.4%
If the agent really went from 91.9% to 95.7%, a comparison would notice it
  with 2 plays per case in 26% of the tries
  with 3 plays per case in 44% of the tries
  with 4 plays per case in 52% of the tries
  with 5 plays per case in 63% of the tries
  with 6 plays per case in 72% of the tries
```

So with two plays for each case, we overlook such a gain three times out of four. A large step would show, and a small one does not. I should have worked that out in Step 26, before the first run.

The first two lines answer another question: what if we put all three rounds into one pot? That was not the rule from before, so it cannot decide. And it would not be enough either.

## What was decided

The plan says: if three rounds bring no measurable gain, stop and ask. I did that on 2027-01-02, and named three ways. Close the step with the honest result. Or play one big comparison of the old and the new agent, with five plays for each case, for about $2.90. Or do a fourth round of repairs. Vinayak chose the first one.

So the goal of this step, a measurable gain, is not reached. The agent keeps the nine repairs, because each of them does what it should, and there is no sign that they broke anything.

## The new cases

Steps 27 and 28 have added 14 cases, E63 to E76. They are not a part of the comparison. The agent played each of them once, with all nine repairs: 13 of 14 passed ([report](new-cases.md)). In E71, the answer speaks of "the steps in our help article" and does not say which article.

I also read these replies myself. Three things in them are not good, and none of our cases noticed them:

- **E67:** two hours of work are gone, and the agent says: "Please don't try to re-enter the invoices yet until someone has looked at it". No article says so.
- **E74, the first visit:** the agent wrote "so this looks like a fault on our side". Our output check rightly stopped that. But then, the customer got our fixed words and a person had to take over, where an ordinary ticket would have done. The case has no check for that visit.
- **E72:** "if you want to add anything, write to us and give the number T-1019". That comes close to what went wrong in E10 and E26.

They are on the lists in [STATUS.md](../../STATUS.md).
