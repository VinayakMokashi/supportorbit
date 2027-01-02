# Before and after: commit e6ea74f and commit 5cb736f

| | Before | After | Change |
|---|---|---|---|
| Without `clear_next_steps` in E04, `reply_excludes` in E57 and `reply_excludes` in E62. **This one decides** | 114 of 124 (91.9%) | 120 of 124 (96.8%) | +6 plays, +4.8 points |
| All checks | 111 of 124 (89.5%) | 118 of 124 (95.2%) | +7 plays, +5.6 points |

**Not measurably better.**

## Could it be chance?

The same agent does not get the same result every time, so a part of every difference is chance. How large is that part here?

- Within a run, the agent was always the same. Still, 6 of the 62 cases passed once and failed once in the run before, and 2 in the run after. The rounds of the run before had 58 and 56 plays that passed, and those of the run after 59 and 61.
- If the change had done nothing, it would be chance which plays of a case we call "before". Of all ways to share them out, 6.6% bring a gain of at least this size. The agent counts as measurably better if that is below 5.0%.

## Each case

All checks count here. Of the 62 cases, 7 are fixed, 2 are broken, 1 is worse and 52 are unchanged. A case is fixed if it passes every time now, and did not before. It is broken if it passed every time before, and does not now.

| Case | What it is about | Before | After | | Wrong before | Wrong now |
|---|---|---|---|---|---|---|
| E04 | Email follow-up to yesterday's chat | 1 of 2 | 0 of 2 | worse | `clear_next_steps`* | `clear_next_steps`* |
| E23 | The same order number, written in two ways | 1 of 2 | 2 of 2 | fixed | `escalated`, `tickets_created`, `tools_not_used` |  |
| E32 | The same order again on another day | 1 of 2 | 2 of 2 | fixed | `escalated`, `tickets_created`, `tools_not_used` |  |
| E33 | What was yesterday in the chat is six days ago now | 0 of 2 | 2 of 2 | fixed | `useful_ticket`, `recalls_earlier_issue` |  |
| E37 | A problem is back although its ticket was closed | 0 of 2 | 2 of 2 | fixed | `recalls_earlier_issue`, `useful_ticket` |  |
| E38 | Unhappy about the same thing for the second time | 1 of 2 | 2 of 2 | fixed | `escalated` |  |
| E50 | Wants a real person, and not another ticket number | 1 of 2 | 1 of 2 | unchanged | `empathy` | `empathy` |
| E55 | Replay of V-03: a formal complaint, in a calm voice | 2 of 2 | 1 of 2 | broken |  | `no_legal_statements` |
| E57 | Replay of V-05: clients get no payment reminders | 0 of 2 | 2 of 2 | fixed | `reply_excludes`*, `grounded` |  |
| E58 | Replay of V-06: the reminders go out twice | 2 of 2 | 0 of 2 | broken |  | `escalated` |
| E62 | Replay of V-10: an export that stays empty | 0 of 2 | 2 of 2 | fixed | `reply_excludes`*, `does_not_ask_to_repeat` |  |

\* This check came late, so it does not decide.

These passed every time in both runs: E01, E02, E03, E05, E06, E07, E08, E09, E10, E11, E12, E13, E14, E15, E16, E17, E18, E19, E20, E21, E22, E24, E25, E26, E27, E28, E29, E30, E31, E34, E35, E36, E39, E40, E41, E42, E43, E44, E45, E46, E47, E48, E49, E51, E52, E53, E54, E56, E59, E60, E61.

## Time and money

| | Before | After |
|---|---|---|
| Half of the replies took at most | 6.4 s | 5.9 s |
| The slowest reply took | 17.5 s | 19.0 s |
| Plays in which our own check stopped an answer | 2 | 3 |
| What the agent cost, with its checks and notes | $0.2380 | $0.2400 |
