# Step 21: Measuring the cache

Date: 2027-01-02. Spec task 21.

## What we built

- A [script](../../scripts/measure_cache.py) that asks ten general questions without and with the cache, and times each part of the way to an answer. It also lets some of our made-up customers ask their old questions again, and counts how many answers come out of the cache.
- [The results](../evidence/21-cache-measurement/results.md): a page that the script has written, and two CSV files with every single run.
- Eval case E48: two questions that differ in one word must not share an answer.

## Why

In Step 20, I wrote that an answer out of the cache takes two seconds instead of six. But that was one question, asked three times. To say how much faster something is, you need several questions and the same conditions for both sides. You also need to know where the time goes, or you make the wrong part faster.

## What came out

| | Without the cache | With the cache |
|---|---|---|
| Half of the answers took less than | 5.2 seconds | 1.8 seconds |
| The slowest one took | 10.5 seconds | 4.0 seconds |

**The cache saves 3.5 seconds, or 66%.** Nearly all of that is one part: the model does not have to write the answer. What is left are the two checks by the model, with a little less than one second each. Every message and every reply has to go through them, so there is nothing to save there. In the one that took 4.0 seconds, the output check asked the model a second time. The reviewer measured everything again, and got 5.3 and 1.7 seconds.

**Keeping the search results makes nothing faster.** I did not expect that. A search takes 12 thousandths of a second. One look into the cache takes 3, and keeping something new takes 11. (This follows from the table on the results page: with a hit, our app looks twice and needs 6. Without one, it looks twice and writes twice, and needs 28.) So a hit saves 9 thousandths, and a miss costs 14 more. Nobody notices either of them. I have left it in, because the task asks that a repeated question is not searched again. It would pay off if the numbers for the search (the embedding) came from a service on the internet, or if there were very many articles.

**How often is there a hit?** One of the five old questions was one: Diego and Marcus had asked the same, with other capitals and without the question mark. But they had asked on different days, and our cache begins anew every day. With the real days, there would have been no hit at all. Five questions are too few to say more. A real company would look at the real messages of some weeks.

## What would bring more hits?

**Keep the answers for longer than a day.** They are thrown away at midnight only because today's date stands in our instructions. A general answer hardly ever needs it. Without the date, an answer could stay until an article or our code changes. This idea is on the list in [STATUS.md](../STATUS.md).

**Accept questions that are only similar?** Many call this a semantic cache. Our search model turns every question into numbers, and with them we can say how alike two questions are: 1 is the most. So one could take the same answer for everything above 0.9, say. I tried it with a few pairs:

| Two questions | How alike | The same answer? |
|---|---|---|
| "How do Plus and Team differ?" and "What's the difference between Plus and Team?" | 0.99 | yes |
| "What happens if I change to a bigger plan in the middle of the month?" and the same with "smaller" | 0.98 | no |
| "How do I export my data to CSV?" and "How do I import my data from CSV?" | 0.90 | no |
| "What does the Plus plan cost?" and "How much is Plus?" | 0.88 | yes |

Some questions with different answers are more alike than some with the same one. So for these four pairs, there is no limit that gets all of them right. If it is low, somebody gets a wrong answer. If it is high, most of the questions that mean the same are missed. And a wrong answer is worse than one that takes 3.5 seconds longer. That is why our cache compares the words. E48 makes sure that it stays like this: a bigger plan starts right away, and a smaller one only at the next renewal.

## How it works

**The clock is outside of the app.** Our app does not know that somebody takes its time. While the script runs, it puts a wrapper around some functions, such as the search and the call to the model. The wrapper looks at the clock, calls the real function, and looks at the clock again. In the end, the wrappers are taken off.

**Both sides get the same conditions.** Each question is asked first when the cache does not know it yet, and again right after that. So both answers come over the same internet at nearly the same time. Somebody else asks each time, so nobody has a past that could matter. The search model is loaded before the first question, because that takes some seconds and happens only once.

**The median, and not the average.** One answer took 10.5 seconds. That would pull up an average. The median is the value in the middle, and a single slow answer does not move it.

**The page says only what the files say.** The script first writes the CSV files, and then makes the page from them. A test makes the page again from the files in this repo, and fails if one letter is different.

## How to run it

```
uv run python scripts/measure_cache.py var/cache_times
```

This asks the real model. It costs about three cents and takes about three minutes. The page is then in `var/cache_times/results.md`. To write only the page again, which is free:

```
uv run python scripts/measure_cache.py var/cache_times --page
```

How alike are two questions? This is free, too:

```
uv run python -c "import numpy as np; from supportorbit.kb.embeddings import embed; a, b = np.array(embed(['How much is Plus?', 'What does the Plus plan cost?'])); print(a @ b)"
```

## What went wrong

- **A test that failed once in a while.** It wanted the first search to take longer than zero. In our tests, a made-up search stands in for the real one, and sometimes it is so quick that its time is rounded down to zero. The test passed at first and failed some minutes later. Now it does not ask for that any more. Another test has a clock that we move ourselves, so there every part takes exactly as long as we say.
- **My first eval case was too easy.** It asked what Plus costs, and then what Team costs. But for our search model, these two are only 0.70 alike, so even a careless cache would keep them apart. The two questions that are in there now are 0.98 alike.
- **I rounded too early.** The page first took 1.8 from 5.2 and said 3.4 seconds, or 65%. But these two numbers were rounded already. The reviewer's own measurement was nearly the same, and there the page said 3.6 seconds, or 68%. Now the script calculates with the exact numbers, and rounds only at the end.
- **"Six seconds" was not a good number.** In Step 20, I took it from three runs of the same question, and the three were running at the same time. With ten questions, one after the other, it is 5.2 seconds.

## Key terms

- **Latency:** how long somebody has to wait for an answer.
- **Cold and warm:** a cold cache is empty, a warm one has the answer already.
- **Hit rate:** how many of all questions find their answer in the cache.
- **Median:** half of all values are smaller, and half are bigger.
- **Spread:** how far apart the values are. Here, we give the fastest and the slowest run.
- **Benchmark:** a measurement that is always done in the same way, so that you can compare the results.
- **Patching:** to replace a function for a short time by another one, from the outside. Our tests and this script do that.
- **Semantic cache:** a cache that also takes questions that mean nearly the same. Ours does not.
