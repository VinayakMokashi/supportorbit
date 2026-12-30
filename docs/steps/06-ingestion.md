# Step 6: Ingestion

Date: 2026-12-31. Spec task 6.

## What we built

One command, `uv run supportorbit ingest`, that prepares the help articles for searching. It reads them, cuts up the long ones, turns each piece into numbers, and saves everything in a small database. This preparation is called ingestion.

- [chunks.py](../../src/supportorbit/kb/chunks.py) cuts an article into pieces, called chunks.
- [embeddings.py](../../src/supportorbit/kb/embeddings.py) turns a text into numbers, with a small model that runs on this computer.
- [index.py](../../src/supportorbit/kb/index.py) stores the chunks in Chroma and writes a note about what is in there.
- Eval case E17: a question whose answer stands near the end of our longest article.

The result: 25 articles, 26 chunks, 26 embeddings ([log](../evidence/06-ingestion/ingest-log.md)).

## Why

Customers do not use our words. One asks "Can the app chase clients who pay late?", and the article is called "Send payment reminders". A search that compares words finds little there. An embedding is a list of numbers that stands for the meaning of a text: two texts that mean similar things get similar numbers. "Find the right article" then becomes "find the nearest numbers", and a computer does that in a moment.

Turning the articles into numbers takes seconds, so we do it once, ahead of time, and not with every question.

With only 25 articles, we could also give the model all of them each time. It would cost less than a tenth of a cent per question. But a real help centre has hundreds of articles, and an answer that rests on three named sources is much easier to check.

## How it works

**1. Cut.** If a chunk is too big, it covers many subjects, and its numbers become an average of all of them. If it is too small, it loses its context: "Press **Confirm**" helps nobody who does not know on which screen. Our articles are short and each has one subject, so most of them stay whole. The limit is 300 words, and only KB-18 is longer. We cut only at headings, so a list of steps is never torn apart.

**2. Embed.** The model `bge-small-en-v1.5` reads a chunk and returns 384 numbers. We put the title of the article in front of each chunk, because the second half of KB-18 does not say by itself that it is about bank connections. The model reads at most 512 tokens and ignores the rest without a warning, so our program refuses a longer chunk.

**3. Store.** Chroma keeps the text and the numbers of each chunk, and which article it comes from, in the folder `var/chroma`. That folder is not in git, because it can be made again in seconds.

**4. Check.** The program counts what is stored and compares that with what it made. Then it writes `manifest.json`, with the counts, the name of the model and a KB version. The version is a short code calculated from all chunks: change one word in one article, and it is different. Later steps use it to notice that an index is out of date.

The manifest is removed before anything is stored, and written again at the very end. So if the program stops halfway, there is no manifest, and everybody can see that the index is not finished.

**Running it twice is safe.** A chunk with a known id is overwritten, and a chunk whose article is gone is deleted. (Step 7 changed this: `ingest` now makes a new index each time. The [note for Step 7](07-retrieval.md#what-went-wrong) says why.)

## How to run it

```
uv run supportorbit ingest
uv run pytest tests/test_ingest.py
```

The first run downloads the model (about 70 MB). After that, no internet is needed.

## What went wrong

- **A running app would not have noticed new articles.** I had written that a program can keep the index open while `ingest` runs. The reviewer tried it with two real programs, and I repeated it: Chroma keeps the embeddings in memory, so the open program goes on searching the old ones, without an error. My test had only counted the chunks, and the count was right. Now the code and this note say it: **restart the app after `ingest`.**
- **My tests did not look at the numbers.** They compared texts and labels, but not the embeddings. If a changed article had kept its old embedding, all 22 tests would have passed, although this is the main reason to run `ingest` again. The lesson: test the thing that matters most, not the thing that is easy to compare.
- **Two tests could not fail.** I broke the code on purpose in 21 ways and looked which tests noticed. The test for small headings and the one for working without internet did not. Both are repaired.
- **I had written things that nobody needed.** Ten lines made sure that the model loads without internet, but the library already looks on the disk first. And each chunk carried a category and a section name that no later step uses. The section was even misleading: a chunk that held a whole article was labelled with its first heading only. All of this is gone.
- **An eval case was unfair.** E17 asked "Have I lost my transactions?" and demanded the words "180 days" in the answer. A good short answer would have failed. The customer now also asks whether it will happen again, and a new judged quality checks that every question gets an answer.

## Key terms

- **Ingestion:** getting documents ready for search: read, cut, embed, store.
- **Chunk:** the piece of a document that is searched and shown to the model as one unit.
- **Embedding:** a list of numbers that stands for the meaning of a text. Another word for such a list is "vector".
- **Vector store:** a database that finds the nearest embeddings quickly. Ours is Chroma.
- **Cosine similarity:** how close two embeddings are. 1 means the same direction, so the same meaning. The lower it is, the less two texts have in common.
- **Token:** the unit in which models read text. In English, about three quarters of a word.
- **Upsert:** "update or insert". Overwrite the entry if its id exists, otherwise add it.
- **Idempotent:** doing it twice gives the same result as doing it once.
- **Manifest:** a small file that says what is in a package or a folder.
