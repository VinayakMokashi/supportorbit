# Step 21: how much faster is the cache?

Measured on 2027-01-01 (UTC) with the real model, on a laptop, one question after the other. Every number on this page comes from [runs.csv](runs.csv) or [replay.csv](replay.csv), where every single result stands. `scripts/measure_cache.py` has written all three files.

## Without and with the cache

The script asks 10 general questions, each of them twice. The first time, the cache does not know the question yet. Right after that, somebody else asks the same, and the answer is there. Rounds: 2. Each one begins with an empty cache.

**Without the cache, an answer takes 5.2 s. With the cache, it takes 1.8 s. That is 3.5 s less, or 66%.** (All numbers are rounded only after the last calculation.)

| Part of the way | Without the cache (20 runs) | With the cache (20 runs) |
|---|---|---|
| Input check, by the model | 0.8 s (0.7 s to 1.0 s) | 0.8 s (0.7 s to 1.0 s) |
| Turning the question into numbers (embedding) | 12 ms (11 ms to 15 ms) | - |
| Comparing them with the articles (search) | 0.2 ms (0.2 ms to 0.2 ms) | - |
| Writing the answer, by the model | 3.4 s (2.1 s to 8.3 s) | - |
| Output check, by the model | 0.9 s (0.6 s to 1.7 s) | 0.9 s (0.6 s to 3.1 s) |
| Reading and writing the cache | 28 ms (20 ms to 36 ms) | 6.1 ms (5.3 ms to 7.7 ms) |
| Everything else | 20 ms (18 ms to 22 ms) | 25 ms (18 ms to 30 ms) |
| **All of it** | 5.2 s (4.2 s to 10.5 s) | 1.8 s (1.4 s to 4.0 s) |

The first number is the median: half of the runs were faster, and half were slower. In brackets stand the fastest and the slowest run. 1,000 ms are one second. The medians of the parts do not add up exactly to the one of the whole, because each row has its own middle.

Of the 20 questions that were asked again, 20 got the answer out of the cache.

| Question | Without the cache | With the cache |
|---|---|---|
| How do I export my data to CSV? | 4.5 s, 5.1 s | 1.7 s, 1.8 s |
| What is your refund policy? | 7.3 s, 10.5 s | 2.6 s, 2.0 s |
| Is the yearly plan cheaper? | 5.3 s, 4.3 s | 2.2 s, 2.5 s |
| Can I use the app with two companies? | 6.2 s, 9.4 s | 1.6 s, 4.0 s |
| When do the payment reminders go out? | 5.0 s, 5.7 s | 1.7 s, 1.4 s |
| Does the receipt scanner work with every plan? | 4.2 s, 4.3 s | 2.6 s, 1.8 s |
| What's the difference between Plus and Team? | 5.4 s, 4.6 s | 2.0 s, 1.6 s |
| How many invoices can I send with the Starter plan? | 4.7 s, 4.3 s | 1.7 s, 1.7 s |
| hi! how do i connect my bank? thx | 5.6 s, 5.2 s | 1.9 s, 1.8 s |
| Wie kann ich meine Daten als CSV exportieren? | 6.8 s, 7.3 s | 1.6 s, 1.5 s |

## How often is there a hit?

Some of our made-up customers have asked general questions before. Here, they ask them again, one after the other, and all on the same day.

| First asked | Question | Answer | Searches that the cache saved |
|---|---|---|---|
| V-02, 41 days ago | How do I put my logo on my invoices? | new, and kept | 0 of 1 |
| V-07, 5 days ago | How do I export my data to CSV? | new, and kept | 0 of 1 |
| V-08, 3 days ago | Is the yearly Plus plan cheaper than paying every month? | new, and kept | 0 of 1 |
| V-08, 3 days ago | And how do billing cycles work when you pay by the year? | new, only for this customer | 0 of 2 |
| V-09, 2 days ago | how do i export my data to csv | **out of the cache** | 1 of 1 |

So 1 of 5 answers came out of the cache, and 1 of 6 searches.

In the made-up past, they did not all ask on the same day. The cache begins anew every day, so with the real days it would have been 0 of 5 answers.

5 questions are far too few to say how often there is a hit in real life. That depends on how many customers ask the same, in the same words and on the same day.
