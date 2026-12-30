# Step 6 evidence: the articles are cut, embedded and stored

Date: 2026-12-30 22:54, on Windows 11. Real output, pasted by a script.

## First run, without an index

```
> uv run supportorbit ingest
Articles read      25
Chunks made        26
Embeddings stored  26, made with BAAI/bge-small-en-v1.5
KB version         b4858241fc
Saved in           var/chroma
[exit code 0]
```

## Second run, right after it

The counts stay the same, so nothing is stored twice.

```
> uv run supportorbit ingest
Articles read      25
Chunks made        26
Embeddings stored  26, made with BAAI/bge-small-en-v1.5
KB version         b4858241fc
Saved in           var/chroma
[exit code 0]
```

## The note beside the index (`var/chroma/manifest.json`)

```
{
  "kb_version": "b4858241fc",
  "articles": 25,
  "chunks": 26,
  "embeddings": 26,
  "embedding_model": "BAAI/bge-small-en-v1.5",
  "built": "2026-12-30T17:24:23+00:00"
}
```

## Why 26 is the right number

There are 25 articles, and an article is only cut if it has more than 300 words. That is one: KB-18. A test makes sure that the index holds exactly these chunks.

```
> (a short script that lists every chunk)
KB-01.1  203 words  Export your data to CSV
KB-02.1  173 words  Fix an export that is empty or incomplete
KB-03.1  194 words  How billing cycles work
KB-04.1  204 words  Plans and prices
KB-05.1  235 words  Refund policy
KB-06.1  167 words  Charged twice, or a charge you do not recognise
KB-07.1  133 words  Why your bill is higher than last month
KB-08.1  167 words  When a payment fails
KB-09.1  243 words  Change your plan
KB-10.1  156 words  Cancel your plan
KB-11.1  183 words  What each order status means
KB-12.1  245 words  Receipt scanner orders: delivery, returns and cancelling
KB-13.1  134 words  Scan your receipts
KB-14.1  137 words  Create and send an invoice
KB-15.1   95 words  Add your logo to invoices
KB-16.1  138 words  Send payment reminders
KB-17.1  118 words  Record a refund you gave to a client
KB-18.1  255 words  Connect your bank
KB-18.2  106 words  Connect your bank
KB-19.1  152 words  Give your accountant or lawyer access
KB-20.1  172 words  Add people to your team
KB-21.1  146 words  Reset your password
KB-22.1  192 words  Keep your account safe
KB-23.1  131 words  Change your email address or business details
KB-24.1  237 words  How to reach us and when we reply
KB-25.1  121 words  Make a complaint
[exit code 0]
```
