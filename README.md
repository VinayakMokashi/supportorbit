# SupportOrbit

A customer support agent for a made-up bookkeeping app called Tallybrindle. It is being built in the open, one small tested step at a time.

When it is finished, the agent will:

- answer product questions from help articles, and say which article each answer came from;
- look up orders and open support tickets through tools, on mock data;
- remember a customer from chat to email, so nobody has to explain a problem twice;
- hand refunds, billing disputes, legal threats and complaints to a person. It has no way to approve a refund itself.

**Where it stands:** a first version answers questions from the help articles, in the terminal. It has no tools and no memory yet. See [docs/STATUS.md](docs/STATUS.md) for the current step and [docs/PLAN.md](docs/PLAN.md) for the whole plan.

All customers, orders and tickets are invented.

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

This is the first version of the agent. It searches the help articles, gives the best ones to the model, and prints the answer with the articles it is based on. It needs an API key, and an answer usually costs less than a tenth of a cent. It cannot look up orders, open tickets or remember earlier questions yet. So when it says that it passes something on to the team, nobody gets a message.

## Test it

```
uv run pytest
```

These tests are free and need no API key. If the search model is not on your computer yet, they download it once (about 70 MB). After that, they need no internet. `uv run pytest -n 4` runs them four at a time.

```
uv run pytest -m live
```

These tests call the real model. They need an API key and cost less than a cent.

```
uv run python scripts/measure_answers.py var/answers.json
```

This sends 297 messages to the agent, counts how many answers are good, and saves all of them so that you can read them. It needs an API key, costs about $0.20 and takes about four minutes.

Every model call is counted. When the project has spent $9.50 in total, the code refuses to make more calls. That total starts from [docs/spend-ledger.csv](docs/spend-ledger.csv), which lists what each finished step cost, so a new clone starts from there too. The limit is `STOP_AT` in `src/supportorbit/config.py`.

## Find your way around

| Folder | What is in it |
|---|---|
| `src/supportorbit/` | The application |
| `data/kb/` | The help articles that the agent answers from. [Where they come from](data/kb/SOURCES.md) |
| `data/synthetic/` | Made-up customers, orders, tickets and conversations. [What is in them](data/synthetic/README.md) |
| `evals/` | Test cases for the agent's behaviour, written as short customer stories, and questions to test the search. [How they work](evals/README.md) |
| `tests/` | Tests for the code |
| `scripts/` | Helper scripts, such as the key scan |
| `docs/policy/` | The support policy that the agent follows |
| `docs/steps/` | A note for each finished step: what was built, why, and what went wrong |
| `docs/evidence/` | Real output that shows each step works |
| `var/` | What the app writes while it runs: the search index, the search model and the record of costs. Not in git |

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
