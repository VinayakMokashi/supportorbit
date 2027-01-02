# Team, roles and stack

## Who does what

SupportOrbit was designed as a team project with five owners. Here one person, **Vinayak Mokashi**, holds all five roles. To keep the benefits of a team:

- **Vinayak** decides: approves the plan, sets the budget, answers open questions, presents the demo.
- **Claude Code** builds each step and writes the notes.
- **A fresh Claude subagent** plays the teammate who was not in the room. It reviews each step against the definition of done, working from the files, the spec and a short brief.

| Role | Looks after | Steps |
|---|---|---|
| Prompt and RAG | System prompt, help articles, ingestion, search, first prototype | 3, 5, 6, 7, 8 |
| Tools and MCP | Mock company records, tool specs, the two tools, the MCP server and client, tool failures | 4, 10, 11, 12, 13, 30 |
| Memory | Linking a customer across channels, case notes, keeping customers apart | 14, 15 |
| Guardrails and caching | Support policy, rules, input and output checks, escalation, cache, the check of all six sample queries | 2A, 17, 18, 19, 20, 21, 22 |
| Observability and UI | Chat screen, trace panel, badges, tracing, evals, dashboard, demo, tau-bench | 9, 16, 23, 24, 25, 26, 27, 28, 29, 31, 32, 33 |
| All roles together | Kickoff and repository | 1, 2 |

## Requirements read

| Member | Read `requirements.md` | Date | How it was confirmed |
|---|---|---|---|
| Vinayak Mokashi | Yes | 2026-12-30 | In the message approving the plan. Asked to confirm having read it, Vinayak answered "done", and "yes" when asked again |

The requirements belong to the course and are not copied into this repo.

## Agreed stack

| Piece | Choice |
|---|---|
| Language and setup | Python 3.12, `uv` |
| Agent model | Claude Haiku 5.5, through the Anthropic Python SDK |
| Eval grader | Claude Sonnet 5.6 |
| Agent loop, guardrails, cache, tracing | Written by hand, no framework |
| Embeddings | `bge-small-en-v1.5`, run locally with `fastembed` |
| Vector store | Chroma, stored on disk |
| Tools | Two tools behind an MCP server, on a local SQLite file |
| Memory | SQLite, in a separate file |
| UI | Gradio |
| Tests and evals | `pytest`, Playwright, our own eval runner |
| Deployment | Hugging Face Space with a login |

The reasons are in [PLAN.md, section 4](PLAN.md#4-stack-and-why). Budget: $11.50 for the whole build (until Step 28: $10), plus up to $2 for running the deployed demo.

## The people we are building for

**Tom Reyes, customer.** Tom pays for a subscription product and writes in when a bill looks wrong or something breaks. He starts in chat and sometimes ends up in email. He hates telling the same story twice. For small questions he wants a quick, correct answer. For serious ones, such as a possible overcharge or a complaint, he wants a person, and he should not have to push for one.

What that means for us: cited answers, memory that follows him from chat to email, and escalation that happens before he asks.

**Ngozi Adeyemi, support lead.** Ngozi leads support and wants cases resolved faster, replies that follow policy every time, and a clear picture of which cases the agent finished and which went to a person.

What that means for us: a written policy, a trace of every conversation, and a dashboard with resolution and escalation rates.

## The pretend company

The agent works for **Tallybrindle**, an online bookkeeping and invoicing app that does not exist. Customers hold subscriptions, which have renewal dates, and can buy a receipt scanner, which has a delivery date.

The first name we picked turned out to belong to a real bookkeeping business, so we changed it. For Tallybrindle we found no website, no GitHub repo and no search result on 2026-12-30.
