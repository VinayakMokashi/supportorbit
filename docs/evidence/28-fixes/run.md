# Step 28: three repairs, and the same cases again

Date: 2027-01-02. All customers are made up.

## The three repairs

The [error analysis](../27-error-analysis/error-analysis.md) chose them. Each one is a commit of its own, with a new eval case that fails if the same mistake comes back.

| | What was wrong | What is different now | Commit | New case |
|---|---|---|---|---|
| 1 | Our own code left out what we know. Its tickets did not say what the customer had tried, and our own words did not mention the earlier ticket | The ticket also gets the line "Tried" of our note. And our own words say: "The new ticket goes on from ticket T-1012, so you don't have to explain everything again." | `e480f89` | E68 |
| 2 | The agent passed on sentences of our articles that did not fit the customer | These sentences in KB-01, KB-02, KB-16 and KB-17 are also right if somebody repeats them alone. And our instructions have two new rules: do not suggest what the customer has done, or ask for what they have said. And keep the conditions of an article when you shorten it | `07feefb` | E69 |
| 3 | The input check often answers without thinking, and then it called a person because of a plain question | Before a person is called, it looks again and thinks longer. If the two looks do not agree, a third one decides. The same goes for somebody who is unhappy once more | `29850a4` | E70 |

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
