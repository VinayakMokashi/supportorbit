# Step 5: Knowledge base

Date: 2026-12-30. Spec task 5.

## What we built

- [data/kb/](../../data/kb/): 25 short help articles for Tallybrindle, about 175 words each, in six categories.
- [SOURCES.md](../../data/kb/SOURCES.md): where the articles come from, what each one has to agree with, and two coverage tables. One shows which articles help with the six sample queries, the other which articles answer the harmless questions in rule P-21.
- [articles.py](../../src/supportorbit/kb/articles.py): reads the files, and refuses anything that is not a proper article.
- Two eval cases: a how-to in the customer's own words (E15), and a question that no article answers (E16). Five older cases now name the article and the words that a good answer needs.

## Why

A language model has read a lot of help pages, but none about Tallybrindle, because it does not exist. Ask it how to export data and it describes the menus of some other product, and sounds sure about it. We saw that in Step 3. The cure is to give the model the right article together with the question, and to tell it to use nothing else. This is called retrieval-augmented generation, or RAG. This step writes the articles, Steps 6 and 7 make them searchable, and Step 8 puts them in front of the model.

A made-up product also makes testing honest. If the agent says that the menu is called "Reports", it can only know that from our article.

## How it works

**One file per article.** Each file starts with a small header:

```
---
id: KB-01
title: Export your data to CSV
category: Data
---
```

The agent will cite the id, and the eval cases check it. An id never changes, even if the title does.

**The articles have to agree with everything else.** By now the same facts stand in several places. The policy says how long a refund takes, the orders hold prices, and in the old conversations our agent told people which menu to open. If an article says something else, a customer gets two answers to one question. So the tests compare the articles with those places. One test, for example, reads the refund rules from the policy and from KB-05 and checks that both hold the same numbers and the same conditions.

**The policy and the refund article are two texts on purpose.** The policy speaks to the agent ("never promise"). The article speaks to the customer ("ask within 14 days"). The agent may repeat the article, but not the policy.

**Gaps are allowed.** No article says whether there is a phone app. A real help centre has gaps too, and then the agent must say "I don't know" instead of guessing.

## How to run it

```
uv run pytest tests/test_articles.py
```

This prints what the program reads:

```
uv run python -c "from supportorbit.kb.articles import load_articles; [print(a.id, a.title) for a in load_articles()]"
```

## What went wrong

- **The article about double charges was dangerous.** It said "if you paid twice, the extra payment is refunded" and then listed harmless reasons, such as a second plan for the same business. For a customer who reads it, that is friendly. An agent that answers from it could promise money and then argue about the charge, and our policy forbids both. The lesson: in RAG, an article is also an instruction to the model. Now the refund depends on what a person finds, and the excuses are gone.
- **Articles contradicted each other.** One said that everybody else loses access when you move to the Starter plan, another that accountants are free on every plan. One said that we never ask for a card number, another told people where to type it. Each article was fine alone.
- **A question nobody had thought of.** "Please cancel my order for the scanner" would have found the article "Cancel your plan", and a customer who followed it would have lost their plan. The article about scanner orders now covers this.
- **The policy had holes.** It did not say when the 30 days of a yearly plan begin, and it did not mention the carry case or a scanner order that is stopped before it is sent. Rule P-10 now covers all three.
- **An eval case could not tell right from wrong.** E07 asked when the next payment is due after signing up on the 15th. "On the 1st of every month" passed, and a correct answer with an example failed. The question is now about 31 January, which has one clear answer: 28 February.
- **Tests that promised too much.** My first test for the refund rules compared only the numbers, so "can be refunded" could have become "will be refunded" without a sound. The reviewer changed facts in 62 ways, and 53 went unnoticed. Many of those did not matter. I repeated the ones that did, together with my own: 48 in all, and every one is caught now.

## Key terms

- **Knowledge base (KB):** the collection of articles that the agent may answer from.
- **Corpus:** another word for such a collection of texts, common in search and RAG.
- **RAG (retrieval-augmented generation):** first search for the right text, then let the model answer with that text in front of it.
- **Grounded answer:** an answer that comes from a given source, not from what the model happens to remember.
- **Front matter:** the small header at the top of a text file that holds facts about it, such as the id and the title.
