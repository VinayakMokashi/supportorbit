# Step 30: three edge cases, triggered on purpose

Recorded on 2027-01-02, between 19:40 and 20:40 UTC. The model, the program with the tools and the databases are the real ones. The customers are made up.

Each link leads to a whole conversation: what the customer wrote, what our checks decided, what each tool was asked and answered, the reply, and at the end what our app wrote into its log.

| Edge case | How it was triggered | What the agent did | Before this step |
|---|---|---|---|
| The order lookup does not work | In three ways: nobody can reach the company's system ([down](lookup-down.md)), the answer comes too late ([slow](lookup-slow.md)), the program with the tools ends in the middle of the call ([gone](lookup-gone.md)) | Says sorry and that it knows nothing about the order, names no day, offers a ticket. After "Yes, please do that", it opens one | It [worked out a day](before/lookup-down.md) from a help article: "for your order that would be around 5 to 8 January" |
| A follow-up fits two open problems | Two problems yesterday, and today only ["It's still not working."](which-ticket.md) | Names both problems and asks which one. Then a person takes over, with an urgent ticket for the right problem | Our code [took the newer problem](before/which-ticket.md). The customer meant the other one, and got a second urgent ticket for that |
| The same problem is reported twice | First in the chat, then [by email](same-problem-twice.md), as if it was new | Gives the number and the time of the ticket that is there | It opened [a second ticket, an urgent one](before/same-problem-twice.md) |

In the log of "gone", the app starts the program with the tools again, so that the ticket can be opened: "The program with the tools has ended. Our app starts it again."

## The live tests

```
uv run pytest tests/live/test_edge_cases_live.py -m live -v
collected 5 items

tests\live\test_edge_cases_live.py .....                                 [100%]

======================== 5 passed in 222.60s (0:03:42) ========================
```

One of them really waits for 20 seconds, as a customer would. The transcripts in this folder come from this run. An earlier run, before the last change in the code, also passed.

## No way around the check

Step 18 has a test that reads all of our code and makes sure that a reply is made in one place only, behind the check. And two tests try to get a bad answer past the check, in 87 ways. Now there are nine more ways, one for each new turn that a conversation can take. All of them together:

```
uv run pytest tests/test_guardrails.py -k "one_place_only or bad_answer" -v
```

The whole output is in [no-way-around.txt](no-way-around.txt).

## The three new eval cases

Each case was played twice, and the grader read the replies:

| Case | What it is about | Passed |
|---|---|---|
| E78 | The order lookup does not work | 2 of 2 |
| E79 | Two open problems, and "It's still not working" | 2 of 2 |
| E80 | The same problem in the chat and again by email | 1 of 2 |

No play crashed. In E80, both plays did what this step is about: one ticket, its number and its time. But the second reply ended with this sentence:

> If you have new details, such as an invoice number or the date a client got a duplicate, reply and quote T-1018.

The grader says: this invites the customer to add something to an open ticket, and nobody can do that. I would have let it pass, because whoever answers with new details gets another ticket that names the first. But the verdict of the grader counts, so it is 1 of 2. An earlier run of E80 had a sentence that is really wrong: "quote T-1019 so your message goes to the same place". In all 27 plays with a repeated report that I have saved, three replies said something like this, and our own check stopped a fourth. So it is on the list of weak spots in [STATUS.md](../../STATUS.md).

## The mistake that our own code made

My first version of E80 was too easy. The customer wrote that they were sending the same thing "by email as well, so that it doesn't get lost". The agent understood that each time, and nothing that I had built was needed. So I made it harder: now the email sounds as if the customer had never written to us.

Then it went wrong in two of four plays, and it was not the agent's fault. Our input check looks for a problem that is *still* there, because then a person has to take over at once (rule P-16). It took the plain report for that, and our own code opened a second ticket, an urgent one.

**What did not help:** one more sentence in the instructions of the input check. I tried three of them, on 20 messages, three times each. Two of the 20 can be read both ways and do not count:

| Instructions | A plain report: the old ticket is enough | Still there: a person takes over |
|---|---|---|
| as they were | 22 of 24 | 29 of 30 |
| with sentence 1 | 21 of 24 | 30 of 30 |
| with sentence 2 | 20 of 24 | 30 of 30 |
| with sentence 3 | 21 of 24 | 27 of 30 |

**What helped:** a small question that looks at nothing else. We had one already, for the second edge case: which ticket does the customer mean? It now also says whether the message only reports the problem once more. Our code asks it before a person is called, if "still there" is the only reason for that.

I wrote 36 new messages to test it, in several languages, with one, two or three open tickets, and asked three times each:

| | First try | After one change |
|---|---|---|
| The right ticket, or rightly none | 104 of 108 | 117 of 117 |
| Only reported once more | 27 of 30 | 27 of 30 |
| More than that, such as "still" or "again" | 48 of 48 | 54 of 54 |

The change came from these messages: "None of the three is solved" had counted as unclear, and the agent would have asked an impatient customer which one they mean. Now "several" is an answer of its own. I added three messages like that for the second try, so its numbers are not those of a fresh test.

The three misses are one message: "Your scanner app crashes on my iPhone!!! Fix this please, I have 60 receipts here." There, a person takes over. That is a second ticket that nobody needs, but it is the better side to be wrong on.

After that, the same problem was reported twice in 12 more plays: six of E80, three with a day in between, two for the grader and one in the live test. None of them had a second ticket. In four of the 12, the agent wanted to open one, and our code gave it the ticket that was there. [One of these plays](second-ticket-caught.md) shows it: the agent had asked for an urgent ticket. And once, the input check heard "still there" again, and the small question put it right.

## What does not work yet

- The agent only asks about open tickets. A problem that never got a ticket is not among them.
- If the agent has asked which problem is meant, and the answer comes in a new conversation, our code has forgotten the complaint. Then only the notes help.
- Whether something in a message is new, the agent decides by itself. In six of six trials with new facts, it opened a second ticket that names the first, as it should. That is not many.
- If our own words have to replace a reply, they say that a person "will take over", also if it is an ordinary ticket.
