# Step 7: Retrieval

Date: 2026-12-31. Spec task 7.

## What we built

- `Index.search` in [index.py](../../src/supportorbit/kb/index.py): a question goes in, and the three chunks that come closest to it come out, each with a score.
- `open_index` in the same file: reads the index into memory. It refuses an index that is missing, or older than the articles, and says which command to run.
- [search_questions.yaml](../../evals/search_questions.yaml): 135 questions, each with the article it should find. For 10 of them, no article has the answer.
- [measure_search.py](../../scripts/measure_search.py): shows what one question finds, or goes through all of them and counts.
- Eval case E18: the export question, full of typing mistakes.

The result ([log](../evidence/07-retrieval/search-log.md)):

| Questions | Right article among the first three |
|---|---|
| Written by someone who had never seen the articles | 48 of 49, and 49 of 49 after I improved one article |
| About details, written with the articles in view | 72 of 76 |

If you run the script today, it says 49 and 71. Since Step 8, the search cuts messages into more pieces. For one question, the right article slipped from first to fourth place. The model gets at least five chunks now, so it still sees that article.

## Why

Retrieval is the R in RAG. The model can only answer from what the search hands over. If the right article is not there, the best model in the world has to guess or give up.

So we test the search alone, before any model is involved. That is free and takes seconds. And if an answer is wrong later, we know where to look: did the search miss the article, or did the model misread it?

## How it works

**The search.** The question becomes an embedding, made by the same model that embedded the articles. We compare it with the embedding of every chunk, and each chunk gets a score: the cosine similarity from Step 6. The higher the score, the closer the meaning. The three best chunks win. Chroma only stores the chunks. A program reads them into memory when it starts, so you have to restart it after each `ingest`.

**Every sentence counts.** One embedding for a long message is an average of everything in it. Someone who writes about the weekend, the rain and the new shop sign, and then asks one question, gets articles about nothing in particular. So we also search for each sentence on its own, and a chunk keeps the best score it got. Short lines such as "Thanks a lot" are left out, because they would only bring in articles that have nothing to do with the question. Short questions count: "Where's my order?" says all we need.

This also helps when a message holds two questions. I glued pairs of questions together and looked at the first five results. Both right articles were there for 220 of 276 pairs without this, and for 249 with it. When both questions were long and messy, it was only 139 and 153, so this stays a weak spot. (Step 8 improved it: see [its note](08-prototype.md).)

**Strangers wrote the questions.** I wrote the articles, so my own test questions would have borrowed their words, and the search would have looked better than it is. Instead, an AI agent got one line about each situation, such as "their card was refused", and wrote two questions for it, one easy and one messy. It never saw the articles. I decided the right article for each question before the first search ran. A reviewer wrote the second list, about details.

**There is always a result.** The search does not know whether the answer is in there. Ask whether the app exists in Spanish, and it returns three articles too. Could we refuse everything below a certain score? No. For questions with an answer, the best score lies between 0.54 and 0.87. For questions without one, it lies between 0.54 and 0.77. So in Step 8 the model has to judge whether the articles answer the question.

**Other settings were no better.** This is how often the right article is among the first three:

| How the articles are cut | Chunks | Blind questions (49) | About details (76) |
|---|---|---|---|
| Not at all | 25 | 49 | 72 |
| Up to 300 words (ours) | 26 | 49 | 72 |
| Up to 200 words | 32 | 49 | 73 |
| Up to 150 words | 46 | 45 | 72 |
| Every section alone | 90 | 45 | 71 |
| Up to 300 words, but without the title in front | 26 | 47 | 72 |
| Up to 300 words, with a sentence in front of each question that the makers of the model suggest | 26 | 48 | 72 |

One question more or less means nothing. Very small chunks are worse, the title helps a little, and the suggested sentence does not help. So we keep what we have.

## How to run it

```
uv run supportorbit ingest
uv run python scripts/measure_search.py "how do I export data to CSV"
uv run python scripts/measure_search.py
uv run pytest tests/test_search.py
```

## What went wrong

- **Articles disappeared.** At first, Chroma did the searching. It does not look at every chunk: it jumps from one to the next along prepared links. With millions of chunks that is much faster, but it can miss one. A reviewer ran `ingest` a second time and then opened the index again and again. I repeated that: in about 8 of 100 openings, one chunk could not be found any more, not even with its own text. My tests had missed it, because they had built the index only once. We have 26 chunks and do not need the shortcut, so now we compare the question with all of them. And `ingest` makes a new index each time, instead of changing the old one.
- **One review was not enough.** The first review of this step led to several repairs. The second one, meant to check them, found the disappearing articles. The third one found a mistake in another repair: I had left out every line of up to three words, so in a long mail the question "Where's my order?" got lost. It also found that a damaged index gave an error nobody would understand. Now the program says what to do.
- **One question found the wrong articles.** The customer wanted to "bill a new client". Our article only spoke of invoices, and the word "bill" stood in the articles about our own bills. KB-14 now begins with "An invoice is the bill you send to a client", and the question finds it. A real help centre does the same: it reads what people search for and adds their words. But I had seen the question by then, so 48 of 49 is the honest number.
- **My first report left out the worse result.** I had tried the questions about details as well, and the search missed four of them. The report only mentioned the blind list, where it missed one. The reviewer noticed. Both lists are in the repo now, with every miss. For three of the four, the right article comes fourth or fifth, so Step 8 will hand over five chunks instead of three.
- **Two questions had no answer.** They asked what the order words "awaiting" and "reconciled" mean. The search found the article about order words, and I counted that as correct, but the article explains neither. Finding a related article is not the same as finding the answer.
- **I committed with a failing test.** The command was "run the tests, show the last lines, then commit". The part that shows the last lines always succeeds, so the failure got lost. Now such commands start with `set -o pipefail`, which passes a failure on. The test itself had found seven words in a row from the spec. They were the question we are told to try, so that one is allowed now.

## Key terms

- **Retrieval:** finding the texts that help to answer a question.
- **Top three (top-k):** the k best results. Here, k is 3.
- **Hit rate:** how often the right article is among those results. In books it is often called "recall at k".
- **Score:** how close a chunk is to the question. Ours is the cosine similarity from Step 6.
- **Threshold:** a limit below which a result does not count.
- **Exact and approximate search:** an exact search compares the question with everything. An approximate one takes shortcuts: it is faster with very many texts, but it can miss some.
- **Blind test:** a test whose author does not know the thing that is being tested.
