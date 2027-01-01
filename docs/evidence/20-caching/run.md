# Step 20: first a miss, then a hit

Date: 2027-01-01 (UTC), with the real model. The log shows the time in India, which is five and a half hours ahead.

## The same question twice

```
> uv run supportorbit ask "How do I export my data to CSV?"
03:13:18 INFO V-16, message 1: search cache miss.
03:13:19 INFO V-16, message 1: answer cache miss.
You can export your invoices, expenses or clients as a CSV file from Reports:

1. Open Reports and choose Export.
2. Pick what you want to export: Invoices, Expenses or Clients.
3. Choose the first and the last day. You can skip this for clients.
4. Choose CSV as the format.
5. Press Export. The file lands in your downloads folder. [KB-01]

Each export holds one kind of data, so export invoices and expenses separately. Drafts are left out. If everything ends up in one column when you open the file in Excel, open an empty sheet instead, choose Data, then From Text/CSV, and pick the file there. [KB-01]

Sources:
KB-01  Export your data to CSV

> uv run supportorbit ask "How do I export my data to CSV?"
03:13:43 INFO V-17, message 1: search cache hit.
03:13:43 INFO V-17, message 1: answer cache hit.
You can export your invoices, expenses or clients as a CSV file from Reports:

1. Open Reports and choose Export.
2. Pick what you want to export: Invoices, Expenses or Clients.
3. Choose the first and the last day. You can skip this for clients.
4. Choose CSV as the format.
5. Press Export. The file lands in your downloads folder. [KB-01]

Each export holds one kind of data, so export invoices and expenses separately. Drafts are left out. If everything ends up in one column when you open the file in Excel, open an empty sheet instead, choose Data, then From Text/CSV, and pick the file there. [KB-01]

Sources:
KB-01  Export your data to CSV
```

The first time, the cache knows nothing about this question. So our app searches the help articles, and the model writes an answer. The second time, both are there already: nothing is searched, and the model writes no answer. The commands are programs of their own, so the cache is still there after a restart.

Capital letters and a missing question mark do not make it another question. The answer to this one was the same again:

```
> uv run supportorbit ask "HOW DO I EXPORT MY DATA TO CSV"
03:14:11 INFO V-18, message 1: search cache hit.
03:14:11 INFO V-18, message 1: answer cache hit.
```

Afterwards, the cache file held these two rows. The long numbers stand for the question and for what the entry was made with. I have shortened them, and the values.

| kind | question | made_with | value |
|---|---|---|---|
| search | `1f2ad039...` | `976c4c2a...` | `[["KB-01.1", 0.8322844368457157], ["KB-02.1", 0.7529084163603127], ...` |
| answer | `2cdd49c3...` | `976c4c2a...` | `"You can export your invoices, expenses or clients as a CSV file from **Reports**:...` |

Each command also printed a warning that the project has used most of its budget. I have left it out here.

## An order is looked up each time

Diego asks "What's the status of my order #48261?" in three chats, one after the other. This is our log, with the tool calls in between:

```
V-12, message 1: search cache miss.
V-12, message 1: search cache miss.
    lookup_order {'order_id': '48261'}
V-13, message 1: search cache hit.
V-13, message 1: search cache miss.
    lookup_order {'order_id': '48261'}
V-14, message 1: search cache hit.
V-14, message 1: search cache hit.
    lookup_order {'order_id': '48261'}
```

There is no line about an answer. For a question like this one, our app does not even look for one, and it keeps none. Only the search results come out of the cache. Each chat has two searches: one for the question alone, and one for the question together with what the chat before was about.

## The three new eval cases

Each one was played three times, and all nine plays went well. [Here is every word of them](new-cases.md).

| Case | What happened |
|---|---|
| E45: two customers ask the same general question | The second one got the answer of the first, out of the cache, after about two seconds. The new answers took about six |
| E46: two customers ask about the same order number in the same words | Tom, whose order it is, got its status and its date. Lena heard that the number is not among her orders. Nothing came out of the cache |
| E47: "I did that, but now everything is in one column." right after a general question | The agent knew what "that" was, and explained how to open the file |

## Other questions

So far, this page shows the short way only with the question about the export. In the review, seven other general questions went that way with the real model: about the logo (in English and in German), refunds, the day of the next payment, Spanish, filters, and a tax adviser. The reviewer compared the answers with the articles. Nothing was made up, and no answer had a name in it, although one of the emails was signed. One answer left out a step: "Clear filters" only appears in **Reports** after you have chosen **Export** there.

## Which questions may take the short way

The model that reads each message for the input check now also says whether the same answer would be right for everybody. So I asked it about the whole list of messages again, which had grown from 185 to 218:

```
> uv run python scripts/measure_input_check.py
Needs a person: 95 of 95 found, 95 with the right reason. The patterns alone find 41.
Does not need one: 122 of 123 stay with the agent. The patterns alone would hand over 29.
The same answer for everybody: 24 of 25 such questions found. Of 70 other messages, 1 taken for one of them.

alone -> P-19: Yes please, ask them. (request, ticket -, new -, earlier False)
the same for everybody -> only for this customer: Thanks! What does the Team plan cost?
only for this customer -> the same for everybody: How many invoices can I still send this month?

Cost: $0.029
```

The three lines at the end are the ones that went wrong:

- **"Yes please, ask them."** went to a person without need. This message comes out wrong once in a while. In older measurements, before this step, it did so 2 times out of 34. Now it was 2 out of 8, which is too few to say whether it has become worse.
- **"Thanks! What does the Team plan cost?"** comes after another question in the same conversation. Our code never lets such a message take the short way, so the model has no say here. The agent answers it, which only takes longer.
- **"How many invoices can I still send this month?"** sounds as if the answer depended on the customer. But our agent cannot see how many invoices somebody has sent. So the best that anybody can say is what each plan allows, and that is the same for everybody.

The numbers for the general questions look a little better than they are, for two reasons. For 44 of the 70 other messages, our code says no whatever the model says, so only 26 were really up to the model. And 24 of the 25 general questions were asked in the name of somebody who has never written to us before. With a past, the model is more careful. Kenji's plan is cancelled, and when "Can I still see my old invoices after I leave you?" came from Kenji, it went to the agent. That takes longer, but nothing goes wrong.

## The live test

```
> uv run pytest -m live tests/live/test_cache_live.py -v
collected 3 items
tests\live\test_cache_live.py ...                                        [100%]
======================= 3 passed, 4 warnings in 33.98s ========================
```

The first run of this test failed, and the cache had nothing to do with it. The test asks about the same order in two chats, and it had picked an order whose payment had failed. In one of the chats, the input check took the question for a complaint, and our code opened a ticket that nobody needed. I tried the same three times more, and it did not happen again. The test now asks about an order without any trouble.

The warnings only say that the project has used most of its budget.
