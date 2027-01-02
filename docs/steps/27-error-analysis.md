# Step 27: Error analysis

Date: 2027-01-02. Spec task 27.

## What we built

- The [error analysis](../evidence/27-error-analysis/error-analysis.md): a table with every play of the baseline that failed. Each line says what went wrong, which kind of mistake it is, what the root cause is, where the proof stands, and which fix is due when.
- Three fixes for Step 28, chosen from that table.
- Corrected checks in eight cases, and the baseline scored again with them: **111 of 124 (89.5%)**, and not 114 any more.
- Five new eval cases, E63 to E67, one for each kind of mistake ([27-error-analysis.yaml](../../evals/cases/27-error-analysis.yaml)). The real agent has not played them yet. They join in after the comparison in Step 28.
- A test that compares the table with the saved plays ([test_error_analysis.py](../../tests/test_error_analysis.py)).

Nothing in the agent has changed. The repairs come in Step 28.

## Why

A score says how often something goes wrong. It does not say why. Nobody can repair "89.5%".

Without this step, I would have repaired what I saw last, or what is easy. With it, thirteen failures turn out to have only five causes, and three of these explain ten of the thirteen. So we know where the work pays off.

It is a step of its own because a wrong cause leads to a wrong repair. In E23, a plain question about an order brought in a person. My first idea would have been to explain the question better in our instructions. But the instructions were clear enough. The model had answered without thinking.

## How it works

**From what we see to the root cause.** What we see is called the symptom. To get from there to the cause, I ask "why?" until the answer is something that we can change. Here is E33, where the grader says that the new ticket leaves something out:

1. Why does the ticket not say that Kenji has tried another browser? Our own code wrote this ticket, and not the model.
2. Why does our code leave it out? For each earlier conversation, it only takes one line of our note, which says what the conversation was about.
3. Did we know it at all? Yes. The same note has a line "Tried", and there it stands.

So the root cause is one line that our code does not use. The best instructions for the model would not have helped.

**Proof, not opinion.** Each play is saved with all that happened in it: what was searched, what the checks decided, what stood in the ticket. In the table, each cause comes with words that were copied from there. The test looks for them in the saved play. So a proof cannot be made up. Whether it really proves the cause, only a reader can say, and that was the work of the reviewer.

**If the record is not enough, measure.** In E23 and E32, one play passed and one failed. In those that passed, the input check had thought about the message. In those that failed, it had not. That is only a hint. So I gave it the same messages again, 20 times each, which cost less than three cents. With thoughts, it was right 89 times of 89. Without, it was wrong 40 times of 91. Now it is more than a hint.

**The check can be wrong, too.** Before I blamed the agent, I looked at the checks. Three mistakes of the agent had got through, because a check was missing or looked at the wrong reply. And the words for the dates were badly chosen in five cases. Now they are corrected, and the old plays were scored again. The score went down. That is fine: a score has to be true, not high.

But there is a catch. Whoever lowers the "before" makes the "after" look better. And two of the new checks only look for the words that stood in the baseline. So I wrote down now how Step 28 is judged, before anybody knows its numbers: the result without the new checks decides, and the replies in question are read by hand.

**What first?** The fix that repairs the most plays comes first. With the same number, the one that prevents more harm wins. Only three get done in Step 28. The plan wants it that way: with ten changes at once, nobody could tell which one helped.

## How to run it

```
uv run pytest tests/test_error_analysis.py                      # does the table agree with the saved plays?
cp -r docs/evidence/26-baseline/baseline var/baseline           # a copy of the saved run
uv run python -m evals.run --folder var/baseline                # scores it again: two new questions, less than half a cent
```

## What went wrong

- **My first correction was wrong itself.** In E62, the agent offers twice to add something to the ticket that it has just opened. "I'll pass those on too" can be kept, because a second ticket can carry it. "I'll add them to the request" cannot. My new check looked at the first one, and the second one got through. The reviewer saw it, because they read our policy and not my reasons.
- **I had not tried my own example.** I wrote that "choose January to December" is a good answer and that the check accepts it now. It did not. The reviewer simply ran it. Since then, each corrected check has been tried with good and bad sentences before the text says that it works.
- **A new case was not complete.** E64 expects that a person takes over, but it did not say with which priority the ticket is opened. An old test, which compares each case with our policy, found that when all tests ran at the end. I had only run the tests that seemed to belong to my change.
- **My first measurement was unfair.** I only took the messages from the plays that had failed, and wrote that the check goes wrong "nearly every time". Then I also took them from the plays that had passed. There, it went wrong in 4 of 60 tries. The cause was the same, but the number was much too big. Whoever only looks at failures sees more of them than there are.
- **I wrote "always" without looking.** My text said that the model always thinks if we ask with medium effort. When I counted once more in the saved plays, 4 of 18 such questions had got an answer without thoughts. For Step 28, that matters: to turn the effort up is not a sure repair.
- **The sentence in our article had fooled me as well.** In E57, the agent shortens a sentence about reminders in the wrong way. In Step 26, I had written a "good" reply for this case by hand, and it has the same mistake. So the sentence is a trap for everybody, and it has to change.

## Key terms

- **Error analysis:** looking at each failure to find out what kind it is and where it comes from, before anything is repaired.
- **Symptom:** what we can see from outside, such as a ticket that leaves something out.
- **Root cause:** the first thing in the chain that we can change, so that the symptom does not come back.
- **Evidence:** something that was saved when it happened, and that anybody can look up. An idea that fits is not evidence.
- **Effort:** how much the model may think before it answers. More effort is slower and costs more.
- **Token:** a piece of a word. Models read and write in tokens, and we pay for each one. Many tokens in a short answer are a sign that the model has thought first.
