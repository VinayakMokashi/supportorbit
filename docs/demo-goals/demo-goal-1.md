# Demo Goal 1: a chat page that answers from the help articles

Date: 2026-12-31. Code: tag `step-09`.

**Goal:** a chat page that people can click on and share. It answers a support question from the help articles and names its source.

**Result:** everything works except the sharing. The page runs on this computer, but the link for other people is blocked by the virus scanner.

![The chat page with a question, the answer and its source](../evidence/09-gradio-ui/chat-page.png)

## What works

- Ask "How do I export my data to CSV?" on the page, and the steps come back with the article they are from. This was tried in a real browser, both here and in a fresh copy of the project from GitHub.
- The same agent answers in the terminal.
- If no article has the answer, the agent says so.
- Somebody who asks for money back, or threatens with a lawyer, gets no promise of money. The agent says that a person will reply, and when.

## What does not work yet

- **The link.** Gradio needs a small helper program for it, and the virus scanner on this computer does not let that program start. Vinayak has two choices, see question 2 in [STATUS.md](../STATUS.md). The link comes with the deployment in Step 32 at the latest.
- **"I'm passing this on" is only words so far.** Nobody gets a message until the ticket tool is connected in Step 13.
- **Handovers are not reliable yet.** For 12 difficult messages that the prompt had never been tuned for, sent four times each, 38 of 48 answers handed over with the right time. Step 18 moves this decision from the model into code.
- The agent does not remember earlier messages and cannot see orders. That is Week 2 of the plan.

## Numbers

| What | Result |
|---|---|
| Free tests, in a browser as well | 491 of 491 pass |
| Free tests in the fresh copy | 490 pass, 1 skipped: it guards the class folder, which exists only on this computer |
| Paid tests with the real model | 6 of 6 pass |
| Test cases written for the final evaluation | 22. The program that runs them comes in Step 25 |
| Right article named (Step 8) | 47 of 49 questions whose author, another AI agent, had never seen the articles, and 70 of 76 questions about details |
| Time for an answer (Step 8) | half of them take less than 4.7 seconds |
| Cost of an answer | about $0.0007 |
| Spent so far | $1.56 of $10, which includes trials for later steps |

The setup from the README took about one minute in the fresh copy: 14 seconds for the libraries and 45 seconds to prepare the articles. The first number would be larger on a computer that has never downloaded these libraries.

## Try it

```
uv run supportorbit ingest
uv run python app.py
```

Then open the address that it prints. It needs the API key in `.env`.
