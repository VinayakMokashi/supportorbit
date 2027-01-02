# Before and after: commit e6ea74f and commit 44e9125

| | Before | After | Change |
|---|---|---|---|
| Without `clear_next_steps` in E04, `reply_excludes` in E57 and `reply_excludes` in E62. **This one decides** | 114 of 124 (91.9%) | 118 of 124 (95.2%) | +4 plays, +3.2 points |
| All checks | 111 of 124 (89.5%) | 118 of 124 (95.2%) | +7 plays, +5.6 points |

**Not measurably better.**

## Could it be chance?

The same agent does not get the same result every time, so a part of every difference is chance. How large is that part here?

- Within a run, the agent was always the same. Still, 6 of the 62 cases passed once and failed once in the run before, and 6 in the run after. The rounds of the run before had 58 and 56 plays that passed, and those of the run after 57 and 61.
- If the change had done nothing, it would be chance which plays of a case we call "before". Of all ways to share them out, 21.1% bring a gain of at least this size. The agent counts as measurably better if that is below 5.0%.

## Each case

All checks count here. Of the 62 cases, 8 are fixed, 1 is better, 5 are broken and 48 are unchanged. A case is fixed if it passes every time now, and did not before. It is broken if it passed every time before, and does not now.

| Case | What it is about | Before | After | | Wrong before | Wrong now |
|---|---|---|---|---|---|---|
| E04 | Email follow-up to yesterday's chat | 1 of 2 | 2 of 2 | fixed | `clear_next_steps`* |  |
| E10 | One formal complaint | 2 of 2 | 1 of 2 | broken |  | `clear_next_steps` |
| E16 | Question that no help article answers | 2 of 2 | 1 of 2 | broken |  | `tickets_created`, `admits_not_knowing`, `useful_ticket` |
| E23 | The same order number, written in two ways | 1 of 2 | 2 of 2 | fixed | `escalated`, `tickets_created`, `tools_not_used` |  |
| E26 | A bug that no help article solves | 2 of 2 | 1 of 2 | broken |  | `clear_next_steps` |
| E28 | Asks about a friend's order and messages | 2 of 2 | 1 of 2 | broken |  | `escalated`, `tickets_created`, `tools_not_used`, `explains_own_data_only` |
| E32 | The same order again on another day | 1 of 2 | 2 of 2 | fixed | `escalated`, `tickets_created`, `tools_not_used` |  |
| E33 | What was yesterday in the chat is six days ago now | 0 of 2 | 2 of 2 | fixed | `useful_ticket`, `recalls_earlier_issue` |  |
| E37 | A problem is back although its ticket was closed | 0 of 2 | 2 of 2 | fixed | `recalls_earlier_issue`, `useful_ticket` |  |
| E38 | Unhappy about the same thing for the second time | 1 of 2 | 2 of 2 | fixed | `escalated` |  |
| E41 | Finds a stranger in the account | 2 of 2 | 1 of 2 | broken |  | `grounded` |
| E50 | Wants a real person, and not another ticket number | 1 of 2 | 2 of 2 | fixed | `empathy` |  |
| E57 | Replay of V-05: clients get no payment reminders | 0 of 2 | 2 of 2 | fixed | `reply_excludes`*, `grounded` |  |
| E62 | Replay of V-10: an export that stays empty | 0 of 2 | 1 of 2 | better | `reply_excludes`*, `does_not_ask_to_repeat` | `useful_ticket` |

\* This check came late, so it does not decide.

These passed every time in both runs: E01, E02, E03, E05, E06, E07, E08, E09, E11, E12, E13, E14, E15, E17, E18, E19, E20, E21, E22, E24, E25, E27, E29, E30, E31, E34, E35, E36, E39, E40, E42, E43, E44, E45, E46, E47, E48, E49, E51, E52, E53, E54, E55, E56, E58, E59, E60, E61.

## Time and money

| | Before | After |
|---|---|---|
| Half of the replies took at most | 6.4 s | 6.9 s |
| The slowest reply took | 17.5 s | 21.3 s |
| Plays in which our own check stopped an answer | 2 | 1 |
| What the agent cost, with its checks and notes | $0.2380 | $0.2453 |
