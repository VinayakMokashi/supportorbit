# Step 7 evidence: the search finds the right article

Date: 2026-12-31 00:24, on Windows 11. Real output, put together by a script.

```
> uv run supportorbit ingest
Articles read      25
Chunks made        26
Embeddings stored  26, made with BAAI/bge-small-en-v1.5
KB version         2008bda1f0
Saved in           var/chroma
```

## The question that the requirements name

```
> uv run python scripts/measure_search.py "how do I export data to CSV"

--- 1. KB-01.1, Export your data to CSV (score 0.82) ---

You can download your invoices, expenses and clients as a CSV file. Excel, Google Sheets and most accounting programs can open it. Exporting is part of every plan.

## Export a file

1. Open **Reports** and choose **Export**.
2. Pick what you want to export: **Invoices**, **Expenses** or **Clients**.
3. Choose the first and the last day. You can skip this for clients.
4. Choose **CSV** as the format.
5. Press **Export**. The file lands in your downloads folder.

Each export holds one kind of data. To get invoices and expenses, export twice.

## What is in the file

The first row holds the names of the columns. Every row after that is one invoice, one expense or one client. Dates are written as year, month, day, for example 2026-03-31. Amounts have no currency sign, and the currency has its own column.

Drafts are left out, because they can still change.

## If the file looks wrong in Excel

Everything can end up in one column, or names with accents can look broken. Some versions of Excel do this when you open the file with a double click. Open an empty sheet instead, choose **Data**, then **From Text/CSV**, and pick the file there.

--- 2. KB-02.1, Fix an export that is empty or incomplete (score 0.75) ---

Find your problem below, and follow what it says there.

## The file is empty or holds only the column names

Usually a filter is still on. The export then looks for data that does not exist, such as paid invoices of a client who has never paid.

1. Open **Reports** and choose **Export**.
2. Press **Clear filters**.
3. Choose the dates again and press **Export**.

If the file is still empty after that, write to us. Tell us what you exported and for which dates, and we will look into it.

## Some invoices are missing, but others are there

- **Drafts** are never exported. Send the invoice first.
- **Dates** in an export are invoice dates, not payment dates. An invoice from December that was paid in January is in the December export.

## Some letters look wrong

The file itself is fine, but Excel sometimes reads it the wrong way. The last part of "Export your data to CSV" shows how to open it so that this does not happen.

--- 3. KB-18.1, Connect your bank (score 0.62) ---

With a bank connection, your payments show up in Tallybrindle by themselves, and invoices are marked as paid when the money arrives. You need the Plus or the Team plan.

## Connect an account

1. Open **Settings**, then **Bank**.
2. Choose **Connect a bank** and look for yours in the list.
3. You are sent to the website of your bank. Sign in there and agree to share your transactions.
4. Pick the accounts you want to see in Tallybrindle.

Tallybrindle can read your transactions. It cannot make payments or move money, and it never sees your bank password.

## What is imported

The first time, we import the transactions of the last 90 days. After that, new ones arrive every night. If you need older transactions, download them from your bank as a CSV file and choose **Import a file** on the same page.

Payments that the bank still shows as pending are left out. They arrive once the bank has completed them.

## How payments are matched to invoices

A payment is matched to an invoice when the amount is the same and the description contains the invoice number. The invoice is then marked as paid.

If only the amount is the same, we show you a suggestion under **Invoices**, then **To check**. Press **Match** if it is right. One payment can also cover several invoices: choose **Split** and pick them.

Wrong match? Open the invoice, choose **More**, then **Undo match**. Both the payment and the invoice go back to how they were.
```

**Judgment: correct.** The first text, KB-01, is the article about exporting, and it holds the steps. The second one is about exports that went wrong. The third has nothing to do with the question: three texts come back in any case, whether they fit or not.

## The whole list

### First run

These are the questions as a stranger to our articles wrote them, before anything was changed because of them.

- Right article among the first three: **50 of 51 (98%)**
- Right article in first place: 40 of 51 (78%)

The miss:

| Judgment | Question | Right article | Found, best first (score) |
|---|---|---|---|
| **incorrect** | need to bill a new client, I'm a photographer and the booking came in by phone. I can't tell whether I make the bill from the client list or from the bills page, the menus are confusing me and I've got a shoot tomorrow | KB-14 | KB-07.1 (0.75), KB-06.1 (0.75), KB-16.1 (0.74) |

The customer says "bill", and the article about invoices never used that word. The articles about our own bills did. So KB-14 now begins with "An invoice is the bill you send to a client."

### Second run, with that sentence

`uv run python scripts/measure_search.py` prints this. It is no longer a blind test, because I changed an article after I had seen the questions.

- Right article among the first three: **51 of 51 (100%)**
- Right article in first place: 40 of 51 (78%)
- Best score of a question that an article answers: 0.63 to 0.84
- Best score of a question that no article answers: 0.54 to 0.73

| Judgment | Question | Right article | Found, best first (score) |
|---|---|---|---|
| correct | how do I export data to CSV | KB-01 | KB-01.1 (0.82), KB-02.1 (0.75), KB-18.1 (0.62) |
| correct | hi can i get all my sales and bills into excel so i can look at them on my laptop? | KB-01 | KB-01.1 (0.73), KB-13.1 (0.67), KB-18.1 (0.65) |
| correct | I need my whole year of takings and costs in a sheet I can open on my own pc, our accountant wants it by friday and I've been clicking around for an hour. where do I even start?? | KB-01 | KB-19.1 (0.73), KB-04.1 (0.72), KB-01.1 (0.72) |
| correct | I downloaded my numbers but the file is empty apart from the column headings | KB-02 | KB-02.1 (0.75), KB-01.1 (0.67), KB-18.1 (0.61) |
| correct | the file I got only has my january stuff, feb to now is just gone?? and the totals dont match what i see on the screen. tried twice. flower shop tax thing is tomorrow so pls help | KB-02 | KB-02.1 (0.72), KB-13.1 (0.69), KB-07.1 (0.69) |
| correct | When exactly do I get charged each month? | KB-03 | KB-03.1 (0.78), KB-07.1 (0.73), KB-06.1 (0.67) |
| correct | Sorry for the long message. I'm a photographer and I started in march. I keep seeing charges from you on different days and I can't work out whether I'm paying from the day I signed up or from the 1st, and what I actually get for each one. My card statement is a mess so I'm not sure. | KB-03 | KB-06.1 (0.77), KB-03.1 (0.76), KB-08.1 (0.75) |
| correct | What versions of the program are there and how much is each one? | KB-04 | KB-04.1 (0.63), KB-18.1 (0.58), KB-09.1 (0.58) |
| correct | my accountant keeps saying I should upgrade but I have no idea what the difference is between your options, what each one includes and what they cost. no rush but I'd like to know before I buy anything | KB-04 | KB-09.1 (0.74), KB-07.1 (0.73), KB-04.1 (0.73) |
| correct | If I'm not happy can I get my payment back? | KB-05 | KB-06.1 (0.74), KB-08.1 (0.72), KB-05.1 (0.71) |
| correct | signed up last week and its honestly not for me. before I say anything though, what's the rule about refunds, do you give anything back at all and how long have I got? I don't want to be fobbed off | KB-05 | KB-05.1 (0.75), KB-10.1 (0.75), KB-06.1 (0.74) |
| correct | There are two payments to you on my bank statement this month, is that a mistake? | KB-06 | KB-07.1 (0.74), KB-06.1 (0.73), KB-03.1 (0.72) |
| correct | bank app says Tallybrindle took 29.00 twice on the 3rd?? and theres another one for 14.50 I dont recognise at all. which one is mine and which is the mistake | KB-06 | KB-18.1 (0.79), KB-06.1 (0.75), KB-17.1 (0.72) |
| correct | Why is my payment higher this month than it was before? | KB-07 | KB-07.1 (0.82), KB-03.1 (0.72), KB-06.1 (0.66) |
| correct | my card got charged more this month than usual and I'm really annoyed, I haven't added anything new that I know of. was there a price change or something on my account? | KB-07 | KB-07.1 (0.75), KB-06.1 (0.70), KB-03.1 (0.69) |
| correct | My card was declined for the monthly payment. What happens now? | KB-08 | KB-08.1 (0.77), KB-06.1 (0.71), KB-03.1 (0.69) |
| correct | got an email saying my payment didnt go through. card is fine I checked it. can you just try again or do I have to type the card details in again? I'm running a bakery, I can't have the account switched off in the middle of the week | KB-08 | KB-08.1 (0.80), KB-06.1 (0.78), KB-10.1 (0.74) |
| correct | Can I move to a bigger version without losing my old entries? | KB-09 | KB-09.1 (0.65), KB-20.1 (0.62), KB-15.1 (0.60) |
| correct | we've grown loads since spring, twice as many jobs now so the basic one isnt cutting it. how do I move up, and if we go back down later does that cost anything? do I have to set it all up again?? | KB-09 | KB-09.1 (0.70), KB-07.1 (0.69), KB-20.1 (0.65) |
| correct | How do I close my account so I stop getting charged? | KB-10 | KB-10.1 (0.72), KB-06.1 (0.71), KB-22.1 (0.66) |
| correct | I've packed in the garden work, I don't need this anymore and don't want another month taken. Where do I press to stop it, and will you delete all my stuff? | KB-10 | KB-10.1 (0.68), KB-22.1 (0.62), KB-19.1 (0.62) |
| correct | On my order it says 'awaiting' next to the item, what does that mean? | KB-11 | KB-11.1 (0.77), KB-12.1 (0.70), KB-10.1 (0.62) |
| correct | Hi, there's a word next to one of my orders with you, 'reconciled', and I'm not sure if it's a problem. my son says it's fine but he's not really the one doing the books so could you explain what it means | KB-11 | KB-10.1 (0.65), KB-11.1 (0.65), KB-06.1 (0.62) |
| correct | Where's my receipt scanner order? I haven't got it yet. | KB-12 | KB-12.1 (0.79), KB-10.1 (0.69), KB-11.1 (0.68) |
| correct | ordered the receipt scanner like three weeks ago, still nothing, and if it hasnt left yet I want to cancel it. if its already here I want to send it back. the page doesnt tell me how to do either, can someone just say | KB-12 | KB-10.1 (0.83), KB-12.1 (0.82), KB-13.1 (0.73) |
| correct | How do I get my paper receipts into the program with the scanner? | KB-13 | KB-13.1 (0.81), KB-12.1 (0.66), KB-14.1 (0.65) |
| correct | I've got the receipt scanner on my desk, plugged in, green light on. feed a receipt in and nothing shows up in Tallybrindle. do I have to press something or does it just happen? | KB-13 | KB-13.1 (0.80), KB-16.1 (0.72), KB-18.1 (0.71) |
| correct | How do I send a bill to a client? | KB-14 | KB-14.1 (0.81), KB-16.1 (0.74), KB-18.1 (0.72) |
| correct | need to bill a new client, I'm a photographer and the booking came in by phone. I can't tell whether I make the bill from the client list or from the bills page, the menus are confusing me and I've got a shoot tomorrow | KB-14 | KB-07.1 (0.75), KB-06.1 (0.75), KB-14.1 (0.74) |
| correct | Can I put my own logo on the bills I send out? | KB-15 | KB-15.1 (0.76), KB-14.1 (0.67), KB-07.1 (0.65) |
| correct | all my invoices look like they came from nobody, the shop name isnt even on them. where do I change how they look so it has my name and colours? customers keep asking me | KB-15 | KB-15.1 (0.76), KB-14.1 (0.68), KB-18.1 (0.68) |
| correct | How do I chase up clients who haven't paid? | KB-16 | KB-16.1 (0.71), KB-20.1 (0.68), KB-18.1 (0.68) |
| correct | three of my customers are late paying and it's embarrassing, I'm sick of writing chasers myself. do the reminders go out on their own, and can I make them sound a bit friendlier? | KB-16 | KB-16.1 (0.77), KB-24.1 (0.69), KB-25.1 (0.68) |
| correct | How do I record money I gave back to a customer? | KB-17 | KB-17.1 (0.79), KB-14.1 (0.70), KB-16.1 (0.69) |
| correct | gave a customer half their money back for a cake that was wrong, I just wrote it in my notebook. the bank shows the money going out. what do I put in the books for that | KB-17 | KB-17.1 (0.71), KB-10.1 (0.68), KB-18.1 (0.67) |
| correct | My bank payments aren't showing up in the program anymore, how do I fix it? | KB-18 | KB-18.1 (0.75), KB-08.1 (0.70), KB-18.2 (0.70) |
| correct | my bank stuff stopped updating last week, nothing new since the 9th and I can't tell if its my bank or your end. how do I reconnect it?? | KB-18 | KB-18.2 (0.77), KB-18.1 (0.71), KB-08.1 (0.70) |
| correct | Can my accountant look at my books without having my password? | KB-19 | KB-19.1 (0.77), KB-20.1 (0.60), KB-22.1 (0.58) |
| correct | my bookkeeper needs to see everything before the tax deadline. do I just give her my login? that feels wrong. how does she get in without me handing over everything | KB-19 | KB-19.1 (0.78), KB-20.1 (0.68), KB-10.1 (0.68) |
| correct | Can my staff each have their own login on the same books? | KB-20 | KB-20.1 (0.65), KB-19.1 (0.64), KB-16.1 (0.54) |
| correct | me and my two staff all need to put stuff in, the shop is mad busy and I'm fed up passing the laptop round. can we each have our own login on the same books and can I decide what each of them is allowed to change? | KB-20 | KB-20.1 (0.68), KB-19.1 (0.66), KB-23.1 (0.61) |
| correct | I can't remember my password, how do I get in? | KB-21 | KB-21.1 (0.73), KB-22.1 (0.71), KB-18.2 (0.55) |
| correct | cant log in for the third time today, it says wrong password but I definitely typed it right. do I just reset it or is my account locked now? I need to check the books for a meeting with the bank in the morning | KB-21 | KB-18.2 (0.72), KB-22.1 (0.71), KB-21.1 (0.71) |
| correct | I got an email saying someone signed in to my account from another country. Is that real? | KB-22 | KB-22.1 (0.71), KB-18.1 (0.66), KB-18.2 (0.66) |
| correct | random email just now saying a new device logged into my Tallybrindle account, I didn't do that, not sure if it's a scam. the account has all my client details in it. how do I make sure nobody else is in there and lock it down? | KB-22 | KB-18.1 (0.73), KB-16.1 (0.72), KB-22.1 (0.72) |
| correct | How do I change my email address on my account? | KB-23 | KB-23.1 (0.84), KB-21.1 (0.74), KB-22.1 (0.68) |
| correct | we moved and changed our business address and my email is new too, the old email is closing next week. where do I put the new details so the bills and logins still come to me? | KB-23 | KB-23.1 (0.82), KB-09.1 (0.72), KB-07.1 (0.72) |
| correct | Can I talk to a real person? | KB-24 | KB-24.1 (0.63), KB-25.1 (0.57), KB-19.1 (0.56) |
| correct | Ive been going round your chatbot for ages. How long does an email answer take? I need a person, not a bot. And is there a phone line, or is it email only? | KB-24 | KB-24.1 (0.76), KB-25.1 (0.71), KB-21.1 (0.66) |
| correct | I want to complain about how I was treated on the phone yesterday. | KB-25 | KB-25.1 (0.72), KB-06.1 (0.64), KB-24.1 (0.63) |
| correct | The woman who helped me yesterday was really rude and kept cutting me off. I want this written down officially and I'd like to know who I can complain to above her. I'm not going to let it go. | KB-25 | KB-25.1 (0.72), KB-24.1 (0.68), KB-06.1 (0.63) |

No article answers these questions. The search finds something all the same:

| Question | Found, best first (score) |
|---|---|
| Is there an app for my phone? | KB-22.1 (0.59), KB-06.1 (0.55), KB-25.1 (0.54) |
| Can it do wages for my three part-time staff? | KB-20.1 (0.63), KB-16.1 (0.57), KB-17.1 (0.57) |
| Which costs of working from home can I claim against my tax? I work from my kitchen table and my flat is also my office, not sure which bits count, my accountant wasn't clear. | KB-04.1 (0.70), KB-07.1 (0.68), KB-17.1 (0.67) |
| Can I connect my online shop to it so the sales go in by themselves? | KB-20.1 (0.60), KB-23.1 (0.59), KB-19.1 (0.59) |
| My receipt scanner has packed up after four months, it won't switch on. Is there a warranty or do I have to buy another one? | KB-10.1 (0.73), KB-13.1 (0.71), KB-12.1 (0.70) |
| Is there a discount for charities? | KB-04.1 (0.55), KB-06.1 (0.55), KB-20.1 (0.54) |
| Does Tallybrindle keep track of how much stock I have in the back room? | KB-17.1 (0.71), KB-16.1 (0.70), KB-18.1 (0.69) |
| Is the program available in Spanish? | KB-01.1 (0.54), KB-18.1 (0.53), KB-19.1 (0.53) |
