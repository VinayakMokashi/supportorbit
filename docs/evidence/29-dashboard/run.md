# Step 29: the tab "Support lead", filled by real runs

Recorded on 2027-01-02, between 17:33 and 19:00 UTC. The app, the model, the tools and the databases are the real ones. The customers are made up.

## The replays

![The tab "Support lead" with the eleven replays: 55% resolved, 27% escalated, all five tool calls worked](replays.png)

Eleven of our made-up conversations took place once more. The customers wrote their old messages, and the real agent answered them anew. This took 57 seconds:

```
uv run python -m scripts.replay_conversations
V-01 once more, as V-28: escalated. Tickets: T-1020 (P-12 Billing dispute)
V-02 once more, as V-23: resolved. Tickets: none
V-03 once more, as V-27: escalated. Tickets: T-1019 (P-15 Formal complaint)
V-04 once more, as V-33: escalated. Tickets: T-1023 (P-19 Anything else that needs a person)
V-05 once more, as V-24: resolved. Tickets: none
V-06 once more, as V-29: open. Tickets: T-1022 (the agent stays in charge)
V-07 once more, as V-30: resolved. Tickets: none
V-08 once more, as V-32: resolved. Tickets: none
V-09 once more, as V-25: resolved. Tickets: none
V-10 once more, as V-26: open. Tickets: T-1021 (the agent stays in charge)
V-11 once more, as V-31: resolved. Tickets: none

Cost: $0.029. Now start the app, open "Support lead" and choose "Replays".
```

**Are these results right?** When we made up the conversations in Step 4, we also wrote down how each of them had ended. The agent does not get to see that. Ten of the eleven have such a result, and all ten ended the same way again:

| Before | Now | Who | What they want | It ended | In our made-up data |
|---|---|---|---|---|---|
| V-01 | V-28 | Aisha, chat | to know why there are two payments in one month | escalated | escalated |
| V-02 | V-23 | Lena, chat | to put a logo on the invoices | resolved | resolved |
| V-03 | V-27 | Lena, email | to make a formal complaint | escalated | escalated |
| V-04 | V-33 | Kenji, email | to cancel the plan | escalated | escalated |
| V-05 | V-24 | Priya, chat | reminders for clients who pay late | resolved | resolved |
| V-06 | V-29 | Priya, email | to know why each client got two reminders | open, a ticket is waiting | open |
| V-07 | V-30 | Diego, chat | to export data to CSV | resolved | resolved |
| V-08 | V-32 | Aisha, chat | to know if the yearly plan is cheaper | resolved | resolved |
| V-09 | V-25 | Marcus, chat | to export data to CSV | resolved | resolved |
| V-10 | V-26 | Tom, chat | help, because the export is empty | open, a ticket is waiting | open |
| V-11 | V-31 | Tom, email | news about that export | resolved | no result: this one was not over |

**The last one is a weak spot.** Tom has a ticket for the export already, T-1010. The agent names it, and it cannot do more. But the problem is still there, so "open" would be the better word. By rule P-33, a conversation is open if a ticket is waiting. Our memory only looks at tickets that were opened in the same conversation, so this one counts as resolved. The tile says so, and it is on the list in [STATUS.md](../../STATUS.md).

I have read all the answers. One small slip is in there: in V-24, the second answer says once more when the reminders go out, and does not name the article again.

## The live conversations

![The tab "Support lead" with four live conversations. A person took over in each of them](live.png)

0% and 100% look bad, but they say nothing about the agent. These four conversations are from Step 24. We wrote them ourselves, and each of them had to have a handover in it, because we wanted to see one in the trace. The times are not those of real people either: our script sends the next message as soon as the answer is there.

For the same reason, eleven replays are no measurement. How good the agent is, the [eval runs](../28-fixes/run.md) say.

## The page and the databases say the same

[compare.py](compare.py) starts the real app on the real databases, opens the tab in a browser, and reads each number off the page. Then it asks the databases for the same number with a plain query, which has nothing to do with the code behind the page. The queries stand at the top of that file. This is what it prints:

```
uv run python docs/evidence/29-dashboard/compare.py
```

**Live sessions**

| Number | On the page | By query |
|---|---|---|
| Conversations | 4, 4 by chat, 0 by email | 4, 4 by chat, 0 by email |
| Resolution rate | 0%, 0 of 4 | 0%, 0 of 4 |
| Escalation rate | 100%, 4 of 4 | 100%, 4 of 4 |
| Tool-call success rate | 100%, 8 of 8 | 100%, 8 of 8 |
| Time to resolution | – | – |
| Time to handoff | 15 s | 15 s |
| Cache hit rate | 25%, 1 of 4 | 25%, 1 of 4 |
| Cost per conversation | 0.70 cents | 0.70 cents |

**Test runs**

| Number | On the page | By query |
|---|---|---|
| Conversations | 6, 0 by chat, 6 by email | 6, 0 by chat, 6 by email |
| Resolution rate | 67%, 4 of 6 | 67%, 4 of 6 |
| Escalation rate | 33%, 2 of 6 | 33%, 2 of 6 |
| Tool-call success rate | –, 0 of 0 | –, 0 of 0 |
| Time to resolution | 5.1 s | 5.1 s |
| Time to handoff | 2.4 s | 2.4 s |
| Cache hit rate | –, 0 of 0 | –, 0 of 0 |
| Cost per conversation | – | – |

**Replays**

| Number | On the page | By query |
|---|---|---|
| Conversations | 11, 7 by chat, 4 by email | 11, 7 by chat, 4 by email |
| Resolution rate | 55%, 6 of 11 | 55%, 6 of 11 |
| Escalation rate | 27%, 3 of 11 | 27%, 3 of 11 |
| Tool-call success rate | 100%, 5 of 5 | 100%, 5 of 5 |
| Time to resolution | 13 s | 13 s |
| Time to handoff | 2.6 s | 2.6 s |
| Cache hit rate | 25%, 1 of 4 | 25%, 1 of 4 |
| Cost per conversation | 0.27 cents | 0.27 cents |

Different: nothing

"Different: nothing" means that all 24 numbers are the same. The test runs are questions that we asked with `supportorbit ask`. They are older than our traces, so nobody knows their tool calls and costs. The page says so.

## The new eval case, E77

Diego cannot sign in. The agent says to look into the spam folder. The email is there, and Diego writes: "So that's solved, you can close this." Such a conversation has to count as resolved and not as escalated.

It was played four times with the real model. Each time, no person took over and no ticket was opened, so the dashboard would count all four as resolved. **Three of the four plays passed.** The other one, the second that we played, ended like this:

> I'm glad you're back in, and thank you for letting me know. If you ever want a new password, you can change it under **Settings**, then **Security**.

That is true, and it stands in KB-21. But the agent does not name the article, and our rule says that it has to (P-01). So the check `grounded` failed there.

**How we got there.** Our first two plays both failed. One reason was a mistake in the case: its checks looked only at the last reply, and asked for the article there. But it has to stand in the first one, and a "You're welcome" needs none. In the second play, there was also the real reason from above. So I corrected the case, let it look at both replies, and played it twice more. All four plays were then scored by the same checks.
