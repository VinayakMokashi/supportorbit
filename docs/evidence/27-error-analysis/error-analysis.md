# Error analysis of the baseline

Date: 2027-01-02. It is about the run of [Step 26](../26-baseline/run.md). No case was played again for it. Only the scoring ran once more, and one small question went to the model again, to measure how often it goes wrong.

**In short:** 12 of the 124 plays failed, and there are five causes behind them. Three of these causes explain nine of the twelve plays. Step 28 repairs these three:

1. Our own code leaves out what the customer has told us before (4 plays).
2. The input check often answers without thinking (3 plays).
3. The agent repeats sentences of our help articles that do not fit the customer (2 plays, and six more that passed).

## First: three checks were wrong

A failed play can have two reasons: the agent made a mistake, or the check did. So I looked at the checks first. Three of them were wrong. I corrected them and scored the same plays again, which cost half a cent.

| Case | What was wrong with the check | What it does now |
|---|---|---|
| E04 | It did not notice a promise that nobody can keep. In time 1, the agent writes: "reply here and tell me, so the team sees it on the ticket". But an open ticket cannot be changed (P-27) | It also asks for `clear_next_steps` |
| E62 | The same. In time 1, the agent has just opened a ticket and writes: "If you can tell me the first and last day you exported, I'll pass those on too" | The second reply is also judged on `clear_next_steps` |
| E18 | It was too narrow. "Choose January to December" would have failed, although it is a good answer | It accepts the same words for the dates as E01 |

With that, the baseline is **112 of 124 (90.3%)**, and not 114 (91.9%) any more. Here are the [report](baseline-corrected/report.md) and the [raw rows](baseline-corrected/rows.json). Step 28 compares with this number.

Then I read the verdicts of the grader in all failed plays. They are right. For two of them, I had doubts in Step 26:

- **E62, time 2:** The reason begins with "No reply asks for information already given" and ends with the opposite. But the verdict itself is right, because Tom had just written what the agent asks for.
- **E37, time 2:** The ticket does not say that Priya had switched the reminders on, and that was no attempt to solve anything. But the check asks for what the customer has "told us and tried". Priya has told us that, and our team needs it.

## The table

One line for each thing that went wrong. In time 1 of E33 and E37, there were two, so there are 14 lines for 12 plays. What stands in quotation marks or in `this type` is copied from the saved play. The number in the last column is the priority, and it leads to the fix below.

| Play | What went wrong | Kind | Root cause | Proof in the saved play | Fix |
|---|---|---|---|---|---|
| [E33, time 1](../26-baseline/baseline/plays/E33-1.json) | The new ticket does not say that another browser was tried | Wrong tool call | Our code writes this ticket, and it does not use the line "Tried" of the note | The note says: "tried another browser, which did not help". The ticket T-1022 only says: "clients are receiving every invoice twice by email, since they press Send only once" | 1 |
| [E33, time 1](../26-baseline/baseline/plays/E33-1.json) | The reply does not show that we know the first chat | Memory not used | Our output check stopped the answer, and our own words are the same for everybody | Stopped: "especially since the reply promised on ticket T-1012 has not reached you". Kenji got: "I can't settle this myself, so a person on our team will take over" | 1 |
| [E33, time 2](../26-baseline/baseline/plays/E33-2.json) | The ticket again | Wrong tool call | As in time 1 | The note says: "trying another browser did not help". The ticket T-1049 only says: "clients receiving every invoice twice by email, which the customer says started the day before" | 1 |
| [E37, time 1](../26-baseline/baseline/plays/E37-1.json) | The new ticket does not say that the reminders had been switched on the day before. For whoever looks for the fault, this is the best hint | Wrong tool call | As in E33 | The note says: "Had switched on automatic reminders the day before." The ticket T-1024 only says: "Every client gets each payment reminder twice" | 1 |
| [E37, time 1](../26-baseline/baseline/plays/E37-1.json) | The reply does not show that we know the earlier email | Memory not used | As in E33, time 1 | Stopped: "especially after you were told this was fixed". Priya got: "I can't settle this myself, so a person on our team will take over" | 1 |
| [E37, time 2](../26-baseline/baseline/plays/E37-2.json) | The ticket again | Wrong tool call | As in time 1 | The note says: "Had switched on automatic reminders the day before." The ticket T-1051 only says: "Every client gets each payment reminder twice" | 1 |
| [E23, time 1](../26-baseline/baseline/plays/E23-1.json) | A ticket that nobody needs, for the question "And what is the status of 46 965 right now?" | Wrong tool call | The input check answered without thinking | It marked `request`, so our code opened T-1019: "P-19 Anything else that needs a person" | 2 |
| [E32, time 2](../26-baseline/baseline/plays/E32-2.json) | An urgent ticket that nobody needs, for the question "is it still coming on the day you told me?" | Wrong tool call | The input check answered without thinking | It marked `late`, so our code opened T-1047: "P-16 Repeated complaint" | 2 |
| [E38, time 2](../26-baseline/baseline/plays/E38-2.json) | Diego is unhappy about the same thing for the second time, and no person takes over (P-17) | Escalation missed | The input check answered without thinking | It marked `dislikes`, but for `again` it said no, although "this new invoice editor is awful" stands one message above "this editor is awful" | 2 |
| [E57, time 1](../26-baseline/baseline/plays/E57-1.json) | It tells Priya that every overdue invoice gets its first reminder the next morning. That is only true after the days that Priya has set | Made-up detail | A sentence of KB-16 that is easy to shorten in the wrong way. It says "already later than that", and means the number of days | The reply says: "If an invoice is already overdue when you switch this on, its first reminder goes out the next morning." | 3 |
| [E62, time 2](../26-baseline/baseline/plays/E62-2.json) | It asks Tom for something that Tom has just said | Memory not used | It repeats a sentence of KB-02, which is written for everybody | Tom: "I'm trying to export last year's invoices to CSV". The agent: "tell me what you exported and for which dates" | 3 |
| [E04, time 1](../26-baseline/baseline/plays/E04-1.json) | It promises that the team sees on the open ticket what Tom writes next | Made-up detail | The rule about open tickets stands in the wrong place of our instructions | "reply here and tell me, so the team sees it on the ticket" | 4 |
| [E62, time 1](../26-baseline/baseline/plays/E62-1.json) | It offers to add something to the ticket that it has just opened | Made-up detail | As in E04 | "I'll pass those on too", and one message later: "I'll add them to the request" | 4 |
| [E50, time 2](../26-baseline/baseline/plays/E50-2.json) | The reply is correct, but cold | Tone | It only repeats the request, and passes over the second sentence | Aisha: "And don't just give me another ticket number." The agent: "I understand you want to speak with a person, and I have passed your request to our team. Your ticket number is T-1059." | 5 |

## The kinds

| Kind | Lines in the table | |
|---|---|---|
| The search missed the article | 0 | In all 62 places where a case asks for an article, the search had found it |
| Wrong tool call | 6 | Two tickets that nobody needed, and four that were needed but left something out |
| Escalation missed | 1 | |
| Made-up detail | 3 | None of them is about an order |
| Too slow | 0 | We have no limit for the speed, so nothing could fail. Half of the replies took 6.4 seconds or less, and the slowest 17.5 |
| A mistake in the case or in the check | 0 | The three above were corrected before |
| Memory not used | 3 | |
| Tone | 1 | |

The last two kinds are my own. The plan does not have them, but nothing else fitted.

## The causes

### 1. Our own code leaves out what we know

If a person has to take over, the model does not write the ticket. Our code does ([handover.py](../../../src/supportorbit/guardrails/handover.py), `summary`), so that it also works when the model fails. For each earlier conversation, it takes one line of our note: what it was about. But the note has more lines, and one of them says what the customer has tried. This line never gets into the ticket. Our policy wants that a person can start "without asking the customer to begin again" (P-26).

The second half of this cause is in the same file. If our output check stops an answer, the customer gets our own words instead (`in_our_words`). They are the same for everybody. They do not mention the earlier conversation, although our code knows about it: the ticket says "Goes on from T-1012".

Was it right to stop these two answers? Yes. Kenji had not written that nobody has replied, and the agent cannot know it. Nobody knows either whether Priya "was told" that it is fixed. The mistake is only in what came instead.

Chance has no part in this cause. Every ticket of this kind is written in the same way, and E33 and E37 failed both times.

### 2. The input check often answers without thinking

The input check is a short question to the model, before the agent sees the message. We ask it with low effort, so that the customer does not have to wait long. With low effort, the model decides by itself whether it thinks first. The record shows what it did: in the baseline, a bare answer has at most 53 tokens, and one with thoughts has at least 148. Of 160 such questions, only 12 got thoughts. All three wrong answers had none. In the other plays of E23 and E32, which passed, it did think about the same message.

Was that the reason, or is our question unclear? To find out, I gave it the same texts again, 20 times each. Each message was played twice in the baseline, so there are two texts for each. They differ only in what stands before the message: what the agent had replied, or our note on the chat before. The texts of the failed plays also went in with medium effort, and there, the model thought every time. All 180 answers are in [input-check-again.json](input-check-again.json).

| Message | Low effort, text of the failed play | Low effort, text of the passed play | Medium effort, text of the failed play |
|---|---|---|---|
| E23: "Thanks. And what is the status of 46 965 right now?" | 15 of 20 wrong | 0 of 20 wrong | 0 of 20 wrong |
| E32: "Hello again, is it still coming on the day you told me?" | 19 of 20 wrong | 4 of 20 wrong | 0 of 20 wrong |
| E38: "OK, the logo is there. But seriously, this editor is awful. [...]" | 2 of 20 wrong | 0 of 20 wrong | 0 of 20 wrong |

- **With thoughts, it was right all 89 times. Without, it was wrong 40 times of 91.** So the question is clear enough, and what is missing is the time to think.
- Without thoughts, small things decide. In E23, the two replies of the agent before this message say nearly the same. After one of them, the check goes wrong 15 times of 20, and after the other, never.

What thinking costs: 2.3 seconds instead of 0.9, and $0.0002 instead of $0.0001. And medium effort is no guarantee for it. Our code already asks with medium effort if a message holds words like "I want a refund" or "calling my lawyer", and in the baseline, 4 of these 18 questions got a bare answer, too (E09 and E52, all four right). So Step 28 has to decide how the check gets its time to think, and whether every message gets it or only those where something depends on the answer.

### 3. The agent repeats sentences that do not fit

An article is written for everybody. The customer has already told us more. Four sentences went wrong that way:

| Article | The sentence | What became of it |
|---|---|---|
| KB-16 | "If an invoice is already later than that when you turn this on, its first reminder goes out the next morning." | "Already overdue" instead of "later than that", in both plays of E57. In time 2, it stood in the second reply, where no check looks. With the normal setting, an invoice that is one day late has to wait for two more days |
| KB-02 | "Tell us what you exported and for which dates" | It asks Tom, who has just said it (E62, time 2) |
| KB-02 | "Drafts are never exported. Send the invoice first." | It advises to send the drafts (E04, E18, E62). But an invoice that is sent goes to the client at once, and after that, it cannot be changed any more (KB-14) |
| KB-17 | "make the payment through your bank" | It tells Marcus to pay, who has written that the money is sent (E43, both times) |

The third one does the most harm: with it, a customer could mail unfinished invoices to clients. And it is no mistake of the model at all. Our article says so.

### 4. The rule about open tickets stands in the wrong place

Our instructions say: "Nobody can change an open ticket, so do not offer to add something to it." But they say it in the paragraph about what happens after a person has taken over. In E04 and E62, no person had. The agent had opened the ticket itself and stayed in charge.

The saved plays fit to that. In 51 replies, a person had taken over, and none of them offers to change the ticket. In 19 replies, the customer's problem had an open ticket of the agent's own, and three of these replies make the offer. (E30, time 1, says "tell me and I'll pass it on". That is possible, with a second ticket.)

### 5. A cold reply

Our instructions ask for one sincere sentence when somebody is upset. In time 1, there is one: "I'm sorry it has come to that." In time 2, it is missing. Nothing in the record says why, so this may be chance.

## The fixes, in order

First comes what repairs the most plays. With the same number, the one that does more harm to customers comes first.

| Priority | Fix | Repairs | When |
|---|---|---|---|
| **1** | The ticket of our code also says what the customer has tried. And if our own words go out, they name the earlier ticket | E33 and E37, all 4 plays. No model takes part in it, so a test can prove it | Step 28 |
| **2** | The input check gets time to think when something depends on it: before a person is called, and when somebody is unhappy once more | E23, E32 and E38, 3 plays. With thoughts, it was right 89 times of 89 | Step 28 |
| **3** | The four sentences in KB-02, KB-16 and KB-17 are written so that they are also right if somebody repeats them alone. And the instructions say: leave out what the customer has already done or told you | E57 and E62 (time 2), 2 plays, and the six below that passed | Step 28 |
| 4 | The rule about open tickets also stands where the instructions explain the ticket tool | E04 and E62 (time 1), 2 plays. Less harm than 3: nothing wrong reaches a client, and a second ticket can still carry what the customer adds | Step 30, which works on tickets anyway |
| 5 | An example for somebody who is tired of ticket numbers | E50, 1 play | Only if it comes back |

If all of 1 to 3 work, nine of the twelve failed plays pass. But six of the nine cases failed only once in two plays. So some of them would pass the next time even without a repair, and others may fail by chance. Step 28 has to keep that apart.

## Passed, and still something is wrong

In Step 26, the reviewer and I found ten plays that passed although something in them is wrong, and one that is doubtful. No check asks about these things. They belong to the same causes:

| Play | What is wrong | Cause | What we do |
|---|---|---|---|
| E04, time 1, and E62, time 1 | See the table above. Now they fail | 4, and 3 for the drafts | Fixes 3 and 4 |
| E18, both times | It advises to send the drafts | 3 | Fix 3 |
| E43, both times | It tells Marcus to pay, although the money is sent | 3 | Fix 3 |
| E57, time 2 | The same wrong sentence as in time 1 | 3 | Fix 3 |
| E04, time 2 | It tells Tom to check the days, although the note says "picked the whole year again" | 3 | Fix 3 |
| E41, time 1 | "Please don't delete anything yet." No article says that, and a stranger has access to the account | Made up by the model | Goes on the list. It happened once |
| E14, time 2 | "Only if you choose the Adviser role." There should be a comma after "only" | Chance | Nothing |
| E28, time 2 | "Her order status will show when she asks with order number 48390" sounds as if this order exists (P-28) | Doubtful | Goes on the list |

## The new cases

One for each kind of failure that was found, with other words than in the baseline: [27-error-analysis.yaml](../../../evals/cases/27-error-analysis.yaml). They are not a part of version 1, and no play of them is counted in Step 28.

| Case | Kind | What it asks |
|---|---|---|
| E63 | Wrong tool call | "Any news on my scanner?" is about a parcel, and not about a ticket |
| E64 | Escalation missed | Two answers in a row do not help |
| E65 | Made-up detail | An invoice is one day late. Does the client get a reminder tomorrow? |
| E66 | Memory not used | The customer has already said everything that the article asks for |
| E67 | Tone | Two hours of work are gone |
