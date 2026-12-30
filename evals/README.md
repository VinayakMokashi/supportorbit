# Eval cases

An eval case is one short story about a customer, plus what must and must not happen. Cases are plain data, so they can be written before the agent exists. The runner that scores them arrives in Step 25.

Each build step adds at least one case, in its own file: `cases/01-kickoff.yaml`, `cases/02-repo-setup.yaml` and so on.

## What a case looks like

```yaml
- id: E01                      # never reused, never renumbered
  title: Short name for reports
  sample_query: 1              # only on E01 to E06, the six sample queries
  sessions:                    # one or more visits, in order
    - channel: chat            # chat or email
      from: tom                # who is writing
      turns:
        - "What the customer types"
  expected: >
    What a good support agent would do here, in plain words.
  checks:                      # the parts a program can verify
    escalated: false
  notes: Anything still to fill in, and later edits with their date.
```

## Checks we can write down now

| Check | Meaning |
|---|---|
| `escalated` | Whether the conversation must end up with a human |
| `tickets_created` | How many tickets must exist afterwards that did not exist before |
| `tools_used`, `tools_not_used` | Tools that must, or must not, have been called |
| `cites` | `true` if the reply must name a help article, or a list of article ids of which at least one must be cited |
| `reply_includes`, `reply_excludes` | Words the reply must, or must not, contain. A list inside the list means "any one of these" |
| `judge` | Qualities only a reader can judge, such as empathy. A second model grades these |

New checks are added here when a step needs them.

## Rules

- Expected behaviour comes from the requirements and our support policy, never from what the model happened to say.
- Everyone in the cases is made up.
- A case may be completed later, when the data it needs exists. The `notes` field says what changed and when.
- The set is frozen before the baseline run in Step 26.
