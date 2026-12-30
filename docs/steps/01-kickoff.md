# Step 1: Kickoff

Date: 2026-12-30. Spec task 1.

## What we built

- [docs/team.md](../team.md): who holds which role, the agreed stack, and what Tom and Ngozi need from us.
- [evals/cases/01-kickoff.yaml](../../evals/cases/01-kickoff.yaml): the six sample queries written as test cases E01 to E06.
- [evals/README.md](../../evals/README.md): how a test case is written.
- [docs/spend-ledger.csv](../spend-ledger.csv): the running total of what the project has cost.

There is no app code yet.

## Why

A kickoff settles the questions that are expensive to change later: who decides what, which tools we use, and what "good" looks like.

The test cases come first on purpose. If you write the expected behaviour after seeing the agent's answers, you tend to accept whatever it said. Written now, they come from the requirements, so they can catch the agent being wrong.

## How it works

**One person, five roles.** The course expects a team, where a second person notices what the first one missed. Working alone, you lose that. We replace it with a fresh subagent: a new Claude session that has not seen the work being built and gets the files, the spec and a short brief. It did not make our choices, so it has no reason to defend them.

**A test case has two halves.** The first half is the story: who writes, on which channel, and what they say. The second half is the judgment. `expected` says it in plain words for a human. `checks` says the parts a program can verify, such as "exactly one ticket was created". Some things, such as empathy, cannot be checked by a program, so they are listed under `judge` and graded by a second model later.

**The pretend company.** The agent needs a product to support. Ours is Tallybrindle, a bookkeeping app that does not exist, which makes "export to CSV" and "billing cycle" natural topics.

## How to run it

Nothing to run yet. To read the cases, open the YAML file. From Step 2 on, `uv run pytest` checks that every case file is well formed.

## What went wrong

- **The first product name was taken.** The plan used "TidyLedger" after one quick search found nothing. A second search, worded differently, found a real bookkeeping business with that name. Three other candidates also turned out to be in use once we checked the web addresses and not only the search results. Lesson: one search that finds nothing proves little.
- **Two test ideas were wrong, in opposite ways.** One could never fail. The reviewer noticed that Tom's follow-up email already contains the words "export issue". An agent with no memory could repeat them and pass a test that looks for them. The test must look for something Tom said yesterday and did not repeat today. The other would have failed a correct agent: an order's date moves every day, so a date written into a test is wrong tomorrow. The reply is now compared with what the tool returned in the same run.
- **The plan was too close to the course text.** Some "done when" lines repeated the task sheet almost word for word. They are reworded. A one-off check for runs of six or more shared words now finds only the two tool signatures, which have to match.
- **The key test installed an old library.** A throwaway check of the API key ran with version 1.8 of the Anthropic library while the plan names 2.25. The package tool had reused a copy it already had. Step 2 adds a lockfile, which pins the exact versions for everyone.

## Key terms

- **Persona:** a short description of a typical user, used to test whether a decision helps that person.
- **Definition of done:** the condition that must be true before a step counts as finished.
- **Eval case:** a test for an AI system. It states an input and what a good answer must and must not do, because the exact wording changes from run to run.
- **YAML:** a plain-text format for structured data that is easy for people to read.
- **Subagent:** a separate AI session started for one job, with its own memory.
