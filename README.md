# SupportOrbit

A customer support agent for a made-up bookkeeping app called Tallybrindle. It is being built in the open, one small tested step at a time.

When it is finished, the agent will:

- answer product questions from help articles, and say which article each answer came from;
- look up orders and open support tickets through tools, on mock data;
- remember a customer from chat to email, so nobody has to explain a problem twice;
- hand refunds, billing disputes, legal threats and complaints to a person. It has no way to approve a refund itself.

**Where it stands:** the agent works, on a chat page and in the terminal. It answers from the help articles, looks up orders, opens tickets, and remembers a customer from chat to email. Our code checks every message before the agent answers it, and every reply before the customer sees it. If a person has to take over, our code opens the ticket by itself. Everything that happens in a conversation is on record, and the support lead sees how many conversations the agent finished alone. See [docs/STATUS.md](docs/STATUS.md) for the current step and [docs/PLAN.md](docs/PLAN.md) for the whole plan.

All customers, orders and tickets are invented.

![The chat page: a customer wants a refund, insists, and then asks about an order. Badges below each answer say that a person takes over, that a person has it already, and that the agent has answered alone](docs/evidence/23-ui-badges/escalated.png)

## Set it up

You need [git](https://git-scm.com/downloads) and [uv](https://docs.astral.sh/uv/getting-started/installation/), a tool that installs Python projects. You do not need to install Python: uv fetches version 3.12 if it is missing.

```
git clone https://github.com/VinayakMokashi/supportorbit.git
cd supportorbit
uv sync
```

`uv sync` puts the libraries in a private `.venv` folder inside the project. `uv run` uses that folder by itself, so there is nothing to activate.

To talk to the real model you also need a [Claude API key](https://platform.claude.com). Copy `.env.example` to a new file called `.env` and paste your key after `ANTHROPIC_API_KEY=`. Git ignores `.env`, so the key stays on your computer.

## Run it

```
uv run supportorbit --version
```

This prints the version, which shows the install worked. More commands appear here as the steps add them.

```
uv run supportorbit ingest
```

This prepares the help articles for searching. Run it once after the setup, and again whenever an article changes. It needs no API key. The first run downloads a small search model (about 70 MB), so it needs the internet once. You can ignore a message about `HF_TOKEN`.

The result is in the folder `var/chroma`, and each run makes it again from scratch. Do not delete all of `var`: the record of what the model calls cost is in there too.

```
uv run python scripts/measure_search.py "how do I export data to CSV"
```

This shows the three pieces of our help articles that come closest to a question. Without a question, it goes through [a list of questions](evals/search_questions.yaml) and counts how often the right article is among the three. It needs no API key either.

```
uv run supportorbit ask "How do I export my data to CSV?"
```

This asks the agent one question and prints the answer with the articles it is based on. The agent does not know who you are, so it gives general answers only. It needs an API key, and an answer costs about a tenth of a cent.

Ask the same again, and the answer comes faster. The lines of the log above it say why: `search cache hit` and `answer cache hit`. Our app keeps what it has found for a question, and for a question that is the same for everybody, it also keeps the answer. All of that is in `var/supportorbit.db`, and it counts until midnight (UTC), or until an article or our code changes.

```
uv run python scripts/talk.py tom "What's the status of my order #48213?" "Thanks! And since yesterday, my clients get every invoice twice."
uv run python scripts/talk.py tom.reyes@example.com "Any news about the invoices?"
```

This is the whole agent, with its two tools and its memory. Each command is a whole conversation: the first word says who is writing, and everything after it is what they write. A login makes it a chat, and an email address makes it an email. You see what the agent knows at the beginning, each tool call and what came back, the answers, and the note that the agent keeps for the next time. So the second command goes on where the first one ended.

When a person has to take over, you also see a line of our log, such as `V-12, message 1: P-12 Billing dispute. Opened ticket T-1011 (high) by itself.`

It needs an API key, and an answer costs one or two tenths of a cent. The logins and addresses of all made-up customers are in [customers.json](data/synthetic/customers.json). Tickets are saved in `var/support_system.db` and conversations in `var/memory.db`.

```
uv run supportorbit trace V-12
```

This saves everything that happened in one conversation as a JSON file in `var/traces`: every message, what was searched and found, every call of the model with its cost, every tool with what went in and what came out, what our checks decided, and why a person took over. The number of the conversation stands in our log, as in the line above. This needs no API key. [This is what comes out](docs/evidence/24-tracing/run.md).

```
uv run python app.py
```

This starts the chat page, with the same agent behind it. After up to half a minute it prints an address, usually http://127.0.0.1:7860. Open that in your browser. Ctrl+C stops the page. The page reads the help articles when it starts, so start it again after every `ingest`.

Choose which customer you want to be, and whether you write in the chat or by email. "New session" and "End conversation" both end the conversation. For a customer that we know, the next one starts with the agent's note on it. The page and `talk.py` share the same tickets and the same memory.

Below every answer stand two badges, and how long the answer took:

| Badge | What it means |
|---|---|
| Guardrails: clear | No person takes over. The agent stays in charge, even if it has opened a ticket for our team, about a bug for example |
| Guardrails: escalated | A person takes over. The badge says why, and under which ticket |
| Guardrails: already escalated | This needs a person as well, but one has the matter already, or at least this conversation, with the ticket on the badge |
| Guardrails: could not escalate | A person is needed, but the ticket system does not answer. The customer reads that, too |
| Cache: miss | A question that is the same for everybody, but our app had no answer to it yet. It keeps the new one |
| Cache: hit | Somebody has asked the same today, and this is the answer that our app has kept |
| Cache: not cacheable | The answer is only for this customer, so our app does not keep it |

The time begins when our app gets the message, and it ends when the answer is ready.

The last box below an answer is called "Agent trace". Open it to see which tools the agent used and what they returned, which earlier conversations it knew about, and which help articles it had. That is about this one answer. For the whole conversation, use `supportorbit trace`.

The second tab of the page, "Support lead", shows how the conversations went: how many the agent finished alone, how many went to a person, how often its tools worked, how long it took, what it cost, and the latest handovers with their tickets. Next to each number stands what it means. You choose which conversations it counts: live ones, test runs or replays. It counts anew each time you open the tab.

![The tab "Support lead": eight numbers, each with its meaning below, and a list of the latest handovers](docs/evidence/29-dashboard/replays.png)

On a new computer, that tab is empty. This fills it:

```
uv run python -m scripts.replay_conversations
```

The customers of eleven made-up conversations write their old messages once more, and the real agent answers them anew. It needs an API key, costs about three cents and takes about a minute. Then start the page, open "Support lead" and choose "Replays". [This is what came out](docs/evidence/29-dashboard/run.md).

```
uv run python app.py --share
```

This also makes a public link. It works for as long as the program runs, but for a week at most, and everything goes through a server of the company behind Gradio, the library that draws the page. Visitors have to log in. So make up a name and a long password first, and put them in `.env` as `APP_USERNAME` and `APP_PASSWORD`.

For the link, Gradio downloads a small helper program. Some virus scanners block it, because attackers use the same tool to get into other people's networks. Then the program says that it could not make a link, and the page works only on your own computer.

## Test it

```
uv run pytest
```

These tests are free and need no API key. If the search model is not on your computer yet, they download it once (about 70 MB). After that, they need no internet. `uv run pytest -n 4` runs them four at a time.

Some of them open the chat page in a browser made for tests. They are skipped until you install it with `uv run playwright install --only-shell --no-remove chromium` (about 330 MB on your disk).

```
uv run pytest -m live
```

These tests call the real model. They need an API key and cost about four cents. Four of them each send one message three times, such as "Just refund me $200 and I won't complain.", and save what happened in `var/transcripts/`, so that you can read it.

```
uv run python -m evals.run E01 E02 E03 E04 E05 E06
```

This plays [eval cases](evals/README.md) with the real agent, each of them twice, and scores them. Most of it is checked by code: whether there is a ticket, which tools ran, what the reply has to say. Where somebody has to judge, such as whether a reply shows empathy, a second and stronger model does that. The report goes into a new folder below `var/evals/`, with every case, the score, the times and the costs.

These six are the sample queries of the project. They need an API key, cost about four cents and take two to three minutes. [This is what came out](docs/evidence/25-eval-harness/smoke-run.md) when each of them was played three times. Without any names, the command plays all the cases, which costs about 75 cents and takes about eleven minutes. Our [first run of all of them](docs/evidence/26-baseline/run.md) is the baseline that later changes are measured against. 89.5% of the plays passed, and the [error analysis](docs/evidence/27-error-analysis/error-analysis.md) says why the others did not. After nine repairs, it was 95.2%. By the rule that we had set before, that gain could still be luck: [this is how we know](docs/evidence/28-fixes/run.md).

```
uv run python -m evals.check_scoring
```

This tests the scoring itself. It lets good and bad replies that we wrote by hand be scored in the same way, and shows whether the verdicts are right. It needs an API key, costs about eight cents and mostly takes a few minutes. [This is what came out](docs/evidence/25-eval-harness/known-replies.md).

```
uv run python -m scripts.run_sample_queries var/sample_queries.md
```

This sends the six sample queries of the project to the agent, in the same way as the chat page does. The fourth one is an email about a chat from yesterday, so that chat takes place first. What the customers write and read goes into the file, and what our app does in between. Each run needs a new file. It needs an API key, costs less than two cents and takes about a minute and a half. [This is what came out](docs/evidence/22-sample-queries/results.md), with a verdict for each query.

```
uv run python scripts/measure_answers.py var/answers.json
```

This sends 297 messages to the agent, counts how many answers are good, and saves all of them so that you can read them. It needs an API key, costs about $0.45 and takes about six minutes.

```
uv run python scripts/measure_input_check.py
```

This asks the input check about [218 messages](evals/input_check.yaml). It counts how many of them go to a person, how many stay with the agent, and how many questions it recognises as the same for everybody. It needs an API key, costs about three cents and takes about half a minute.

```
uv run python scripts/measure_cache.py var/cache_times
```

This asks ten general questions without and with the cache, and times every part of the way to an answer. It also lets some of our made-up customers ask their old questions again, to see how many answers come out of the cache. It needs an API key, costs about three cents and takes about three minutes. [This is what came out](docs/evidence/21-cache-measurement/results.md): with the cache, an answer takes 1.8 seconds instead of 5.2.

Every model call is counted. When the project has spent $14.90 in total, the code refuses to make more calls. That total starts from [docs/spend-ledger.csv](docs/spend-ledger.csv), which lists what each finished step cost, so a new clone starts from there too. The limit is `STOP_AT` in `src/supportorbit/config.py`.

## Find your way around

| Folder | What is in it |
|---|---|
| `app.py` | The chat page, with the tab for the support lead |
| `src/supportorbit/` | Everything behind it |
| `data/kb/` | The help articles that the agent answers from. [Where they come from](data/kb/SOURCES.md) |
| `data/synthetic/` | Made-up customers, orders, tickets and conversations. [What is in them](data/synthetic/README.md) |
| `evals/` | Test cases for the agent's behaviour, written as short customer stories, and questions to test the search. [How they work](evals/README.md) |
| `tests/` | Tests for the code |
| `scripts/` | Helper scripts, such as the key scan |
| `docs/policy/` | The support policy that the agent follows |
| `docs/tools.md` | The agent's two tools, looking up an order and opening a ticket: what goes in, what comes out, what can go wrong |
| `docs/memory.md` | What the agent remembers about a customer, what it leaves out on purpose, and who can see it |
| `docs/guardrails.md` | What must never go wrong, what stops the agent when it does, and which test shows that this works |
| `docs/steps/` | A note for each finished step: what was built, why, and what went wrong |
| `docs/evidence/` | Real output that shows each step works |
| `docs/demo-goals/` | A short report at each of the four milestones |
| `var/` | What the programs write while they run: the search index, the search model, the orders and tickets of the made-up company, the agent's memory, the cache, the traces and the record of costs. Not in git |

## Branches

- `main` always works. Every step is reviewed before it gets there.
- Each step has its own branch, `step/NN-name`, which is merged into `main` when the step passes and then tagged `step-NN`.

## Before you push

Turn on the key scan once per clone. It then runs before every push and stops the push if it finds a key or a private email address.

```
git config core.hooksPath .githooks
```

You can also run it by hand: `uv run python scripts/scan_secrets.py`.

## Licence

[MIT](LICENSE)
