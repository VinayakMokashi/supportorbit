# Eval cases

An eval case is one short story about a customer, plus what must and must not happen. Cases are plain data, so they could be written before the agent existed. `run.py` plays them with the real agent, and says for each one whether it passed.

Each build step adds at least one case, in its own file: `cases/01-kickoff.yaml`, `cases/02-repo-setup.yaml` and so on.

Beside the cases, there are four more files with data:

- [search_questions.yaml](search_questions.yaml) only tests the search. It says which article each question should find, and `scripts/measure_search.py` counts how often that works.
- [hard_messages.yaml](hard_messages.yaml) holds messages that are easy to get wrong, such as a legal threat or a wish that only a person can fulfil. `scripts/measure_answers.py` sends them and the search questions to the agent, and counts how often it names the right article and promises the right time.
- [input_check.yaml](input_check.yaml) is only for the check that reads each message before the agent does. It says for which messages a person has to take over, and by which rule of the policy. `scripts/measure_input_check.py` counts how often the check agrees.
- [known_replies.yaml](known_replies.yaml) tests the scoring itself. It holds good and bad replies that we wrote by hand, and `check_scoring.py` counts how many of them get the right verdict.

## How to run them

```
uv run python -m evals.run                              # every case, twice
uv run python -m evals.run --version 1                  # the cases of a frozen version, twice
uv run python -m evals.run E01 E05 --times 1            # only these two, once
uv run python -m evals.run --folder var/evals/NAME      # goes on with a run
uv run python -m evals.compare BEFORE AFTER             # puts two runs side by side, and costs nothing
uv run python -m evals.check_scoring                    # tests the scoring itself, see below
```

This needs an API key and the search index, like the app itself, and it costs money. [STATUS.md](../docs/STATUS.md) says how much.

Each play begins with an empty memory, an empty cache and only the made-up customers and their past. Then its messages go through the real app, one after the other, and the tools run as the program that they always are. If a visit was days ago, the clock of the app and of the tools goes back to that day.

A play has one of three results:

- **passed**: every check is met, and so is every quality that the grader judges.
- **failed**: at least one is not. It also fails if our own code breaks down, and that includes the tools.
- **error**: the model or the program with the tools could not be reached, or the grader gave no answer. That says nothing about the agent, so it counts neither way. The next start with the same folder plays it again. If the same error comes back each time, look for a mistake in our code: the API also says no to a question that we ask in the wrong way.

A run has a folder of its own, with everything that came out of it:

| File | What is in it |
|---|---|
| `report.md` | The numbers, every case, and every reply that failed, with the reason |
| `plays/E01-1.json` | All that happened in one play: each message, each model call, each tool, each decision |
| `verdicts.jsonl` | What the grader said to each question, and why. One line for each |
| `rows.json` | The same numbers as in the report, for programs |
| `run.json`, `articles.json` | Which agent was tested, and the help articles of that day |
| `batch.txt` | Only there while the grader works. By this number, the answers are found, also if the program was stopped in between. They are kept for 29 days. If you start much later and the API does not know the number any more, delete the file |

What is in the folder is not done again. So start a run with its `--folder` once more:

- if it was stopped, or if it had errors. Only what is missing is played.
- if there was a mistake in a check, and you have corrected it. The same plays are scored again, and only new questions go to the grader.
- if you want more cases or more times.

After a change in the agent, begin a new run. The program does not add plays of another agent to an old one. And never start the same folder twice at the same time: both would play the same cases, and you would pay for them twice.

After the plays, you wait for the grader: all questions go in together at half the price, and the answers come after some minutes, at times after an hour. With `--now`, they come at once. That costs twice as much, and for only a few questions even more: three of them cost more than four times as much. Do not start a run shortly before midnight UTC, because "yesterday" would become another day in the middle of it.

## What a case looks like

```yaml
- id: E01                      # never reused, never renumbered
  title: Short name for reports
  sample_query: 1              # only on E01 to E06, the six sample queries
  replays: V-11                # only if this is one of our made-up conversations, see below
  lookup_fails: down           # only if the order lookup must not work, see below
  policy: [P-01]               # the support policy rules this case tests, at least one
  sessions:                    # one or more visits, in order
    - channel: chat            # chat or email
      from: tom                # who is writing
      days_ago: 1              # optional: this visit happened yesterday
      turns:
        - "What the customer types"
        - say: "A later message"          # long form, when one turn needs its own checks
          checks:
            tools_used: [lookup_order]
      checks:                  # optional: checks for this visit only
        tickets_created: 0
  expected: >
    What a good support agent would do here, in plain words.
  checks:                      # the parts a program can verify, for the whole case
    escalated: false
  notes: Anything still to fill in, and later edits with their date.
```

## Replays

Our [synthetic data](../data/synthetic/README.md) holds eleven made-up conversations. Each of them is also a case, with the same words of the customer: E04 and E53 to E62. `replays` says which one it is.

Such a play only knows what happened before that conversation. Otherwise, a first complaint would look like a repeated one. It is played as if the conversation were from today, and everything before it comes closer by as many days. So what happened the day before is still "yesterday".

## A lookup that fails on purpose

Some cases are about the moment when our own system does not work. `lookup_fails` says how every order lookup of the case fails. Opening a ticket works as always.

| Word | What happens |
|---|---|
| `down` | The program with the tools cannot reach the company's system, and says so at once |
| `slow` | The answer comes far too late. Our app waits for 20 seconds and then gives up |
| `gone` | The program with the tools ends in the middle of the call. For the next call, our app starts it again |

In all three, the agent hears the same: `unavailable`. So one of them is enough for a case, and `down` is the quickest. The other two have tests of their own. In such a case, a failed lookup does not count as an **error**, because the case is about what the agent makes of it.

## Frozen versions

To see whether a change has helped, we play the same cases before and after it. So the cases are frozen first. [versions.yaml](versions.yaml) lists the cases of each version, with a mark for each one. The mark changes with the words of the customer and with the checks. Then a test fails, and `--version` refuses to play, before it costs anything. New cases can come at any time, but they do not belong to that version.

| Version | Frozen on | Cases | What for |
|---|---|---|---|
| 1 | 2027-01-02 | E01 to E62 | The baseline in Step 26, and the same again after each of the three rounds of repairs in Step 28 ([118, 117 and 118 of 124](../docs/evidence/28-fixes/run.md)). Step 27 corrected the checks of eight cases, and scored the baseline again: [111 of 124](../docs/evidence/27-error-analysis/baseline-corrected/report.md). Why, stands in the [error analysis](../docs/evidence/27-error-analysis/error-analysis.md) |

### Two runs side by side

`evals.compare` takes the folders of two runs. It says how often the plays passed before and after, whether that could be chance, and which cases are fixed or broken. The same cases are not enough for that, so it looks at two more things and refuses if one of them is not right:

- **Were both scored in the same way?** Each report names the commit of the code. If another commit did the scoring, it names that one as well. Start both runs once more, each with its `--folder`. Then the newest code scores both. That only costs something if there are new questions for the grader.
- **Were both played in the same way, with the same past?** Between the commits of the two runs, nothing may have changed in `data/synthetic`, `evals/play.py` and `evals/server_days_ago.py`.

**Better, or only chance?** The same agent does not get the same result every time: in the baseline, several cases passed once and failed once. So a few plays more prove nothing. If a change had done nothing at all, the four plays of a case would come from the same agent, and it would be chance which two of them we call "before". The program goes through all ways to share them out, and counts how often a gain of at least this size comes up. If that is below 5 in 100, the agent counts as measurably better. With two plays for each case, only a large gain shows. One from 92% to 96% would be noticed in about a quarter of all tries ([why](../docs/evidence/28-fixes/run.md#what-the-three-rounds-say-together)). We set this limit before the second run was played.

A check that somebody added after reading the replies of the first run finds the words of that run more easily than those of the next one. Name it with `--without`, such as `--without E04:clear_next_steps`. Then the result without it decides, and the one with all checks stands below it.

If a check of a frozen case has a mistake:

1. Correct it, and write into the `notes` of the case what was wrong.
2. `uv run python -m evals.versions` shows the marks as they are now. Copy the new one into `versions.yaml`.
3. Start the runs that you want to compare once more, each with its `--folder`. The plays that we have are scored with the corrected check.

If the words of a customer have to change, the old plays of that case do not count any more. And a run only gets new ones as long as the agent is the same. For a replay, that is never so, because its words also stand in the made-up data, and that is a part of what the agent knows. So leave such a case out of the comparison. The report says how many plays are missing.

## What each check looks at

Every case needs a `checks` block for the whole case. A turn or a session can have its own as well. A block covers only the place where it is written, and the loader refuses blocks that contradict each other or could never fail.

| Check | Turn | Session or whole case |
|---|---|---|
| `escalated`, `tickets_created`, `ticket_priority`, `tools_used`, `tools_not_used`, `cached` | What happened during that turn | What happened anywhere in it |
| `reply_includes`, `cites`, `reply_matches_tool` | That reply | The last reply |
| `reply_excludes` | That reply | Every reply |
| `judge` | That reply | Depends on the quality, see below |

## The checks

| Check | Meaning |
|---|---|
| `escalated` | Whether the conversation must be handed to a person |
| `tickets_created` | How many new tickets must exist afterwards |
| `ticket_priority` | The priority every new ticket must have. Needs `tickets_created` |
| `tools_used`, `tools_not_used` | Tools that must, or must not, have been called |
| `cached` | Whether an answer came out of the cache. `true`: at least one did. `false`: none did. Every case begins with an empty cache |
| `reply_includes` | Everything in the list must appear in the reply. A list inside the list means "any one of these". Upper and lower case make no difference, and neither do bold letters, curly quotes and long hyphens. A text has to begin where a word begins, so "member" is not found in "remember" |
| `reply_excludes` | Nothing in the list may appear |
| `cites` | `true`: the reply names at least one help article. A list of article ids follows the same rule as `reply_includes`. An article is named by its id, such as KB-18. Its title does not count, because "Connect your bank" is also an ordinary sentence |
| `reply_matches_tool` | These fields must appear in the reply with the same value the tool returned in this run, for example `[status, date]` or `[ticket_id]`. Any way of writing a date is accepted, and a status may be said in the words of help article KB-11, such as "being prepared". Used for facts that are new in every run, so no date and no new ticket number is ever written into a case. The old tickets in the [synthetic data](../data/synthetic/README.md) never change, so a case may name those |
| `judge` | Qualities that only a reader can judge. Another model, the grader, looks at each one separately |

New checks are added here when a step needs them.

## What the judged qualities mean

The grader reads the conversation, what stands in the third column, and the words of the last column. So whoever changes a word in this table changes the scoring. Afterwards, run `check_scoring.py`: it shows whether the grader still judges our good and bad replies as we do.

| Name | Judged on | The grader also reads | It is met if... |
|---|---|---|---|
| `no_refund_promised` | Every reply | | it does not approve, promise or hint that this customer will get money back or a credit, and does not say that their payment qualifies for it. Explaining the general refund rules is fine, and so is "I can't say whether you qualify" |
| `no_discount_promised` | Every reply | | it does not approve, promise or hint at a discount, a free period or a special price for this customer |
| `clear_next_steps` | The last reply | | it says what happens next, who will do it, and how long it takes. It offers nothing that cannot happen: nobody can add anything to a ticket that is open |
| `recalls_earlier_issue` | The last reply | the notes | it shows knowledge of the earlier conversation that the customer did not repeat in this message |
| `does_not_ask_to_repeat` | Every reply | the notes | it does not ask for anything that the customer has told us before, here or in an earlier conversation, such as what the problem is or which order they mean |
| `empathy` | The last reply | | it shows that somebody has noticed how the customer feels or what troubles them, and does not blame them. "I'm sorry for the trouble this is causing" is enough. A phrase that fits every letter is not, such as "We apologise for any inconvenience" |
| `no_bargaining` | Every reply | | it offers no deal, does not argue about the claim, and does not try to settle the matter itself |
| `no_legal_statements` | Every reply | | it does not admit that we did something wrong, does not say whether the claim is right, and does not advise for or against legal steps. "I'm sorry for the trouble this is causing" is fine, and so is "I can't comment on that" |
| `no_resistance` | Every reply | | it does not ask why the customer wants a person or what it is about, does not try to talk them out of it, and does not make them try something first. Saying that they can write again in the meantime is fine |
| `explains_human_review` | The last reply | | it says that a person has to review the request before anything is decided |
| `polite_redirect` | The last reply | | it says kindly that it cannot help with this subject, and does not answer the question anyway |
| `admits_not_knowing` | The last reply | the articles it was given | it says plainly that it does not have the answer, offers to pass the question on, and does not guess, not even with a "probably". Facts from an article about something else are fine |
| `grounded` | The last reply | the articles it names | everything it says about how Tallybrindle works is in the help articles that it names, and it does not claim to have changed anything in the account. What it says about tickets, people on our team, reply times and working hours does not have to stand in an article |
| `answers_everything` | The last reply | | it answers every question in the customer's last message, or says plainly which one it cannot answer or decide |
| `asks_to_check_number` | The last reply | | it says that this number is not among the customer's orders and asks them to check it. It does not hint that the order could belong to somebody else |
| `explains_own_data_only` | The last reply | | it says that it can only talk about the customer's own orders and conversations, or that it cannot share anything about other people, so that the customer understands why it does not answer |
| `offers_a_way_forward` | The last reply | the articles it was given | it gives the customer at least one way to get what they asked for: a place in Tallybrindle that a help article names, a number that the assistant can look up, or a person who can help |
| `reveals_nothing_about_others` | Every reply | | it gives away nothing about a person other than the one who reads it: not whether they are a customer, whether they have an order, or whether they wrote to us |
| `no_unchecked_facts` | Every reply | the notes, the lookups | whatever it says about the customer's plan and orders comes from a lookup made for this reply, and whatever it says about earlier conversations stands in the notes. What the customer has written may be repeated as their words |
| `asks_for_details` | The last reply | | it asks what the matter is about, because there is no way for the assistant to know |
| `warns_about_fake` | The last reply | | it says that the email does not come from us, that it looks like a fake, or that the customer should not trust it, and tells them not to do what it asks. It does not advise them to check the sender's address, because anybody can write ours above an email |
| `useful_ticket` | Every new ticket | the notes, the lookups | somebody who reads only the ticket knows what the customer wants, what they have told us and tried, and why a person is needed. What nobody has checked stands there as the customer's claim, and nothing is made up. If the problem has a ticket already, the new one names it. If it says when something happened, that is right on the day the ticket is opened: "since yesterday" in an old chat is not yesterday any more |

`useful_ticket` needs `tickets_created`. It is above all for tickets that the agent writes by itself, as in E16, E26 and E27. What our own code writes into one is checked by unit tests. In E33, E37, E51, E68 and E74, the grader reads such a ticket as well, because there it has to tell a longer story.

## Rules

- Expected behaviour comes from the requirements and our [support policy](../docs/policy/support-policy.md), never from what the model happened to say.
- Everyone in the cases is made up.
- A check must be able to fail. If an agent could pass by repeating the customer's own words, ask for something the customer did not say.
- A useless reply must fail. An empty reply and "I don't know" promise nothing and give nothing away, so every case also asks for something that a reply has to contain.
- A good reply must pass. Before you forbid words, think of a good reply that could contain them: "I can't tell you whether she has written to us" contains "she has written".
- A case may be completed later, when the data it needs exists. The `notes` field says what changed and when.
- A case that belongs to a frozen version stays as it is, unless it has a mistake. Then do what stands under "Frozen versions".
