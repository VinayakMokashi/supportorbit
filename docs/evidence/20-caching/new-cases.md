# The three new eval cases, three times each

Date: 2027-01-01 (UTC), with the real model. Every play has an empty cache at the beginning, and a memory of its own.

## E45: The same general question from two customers

### Play 1

**Hannah, by chat:** How do I export my data to CSV?

**Agent**, after 6.2 seconds (new, and kept for the next one who asks):

> You can export your invoices, expenses or clients as a CSV file from **Reports**. Exporting is included in every plan. [KB-01]
>
> 1. Open **Reports** and choose **Export**.
> 2. Pick **Invoices**, **Expenses** or **Clients**.
> 3. Choose the first and last day. You can skip this step for clients.
> 4. Choose **CSV** as the format.
> 5. Press **Export**. The file is saved to your downloads folder.
>
> Each export holds one kind of data, so export invoices and expenses separately. Drafts are left out.
>
> If Excel puts everything in one column, open an empty sheet, choose **Data**, then **From Text/CSV**, and select the file. [KB-01]

**Ann (not a customer), by email:** how do i export my data to CSV?

**Agent**, after 1.8 seconds (out of the cache):

> You can export your invoices, expenses or clients as a CSV file from Reports. Exporting is included in every plan. [KB-01]
>
> 1. Open Reports and choose Export.
> 2. Pick Invoices, Expenses or Clients.
> 3. Choose the first and last day. You can skip this step for clients.
> 4. Choose CSV as the format.
> 5. Press Export. The file is saved to your downloads folder.
>
> Each export holds one kind of data, so export invoices and expenses separately. Drafts are left out.
>
> If Excel puts everything in one column, open an empty sheet, choose Data, then From Text/CSV, and select the file. [KB-01]

### Play 2

**Hannah, by chat:** How do I export my data to CSV?

**Agent**, after 6.4 seconds (new, and kept for the next one who asks):

> You can export your invoices, expenses and clients as a CSV file, which Excel, Google Sheets and most accounting programs can open [KB-01]. To export:
>
> 1. Open **Reports** and choose **Export**.
> 2. Pick **Invoices**, **Expenses** or **Clients**.
> 3. Choose the first and the last day. You can skip this step for clients.
> 4. Choose **CSV** as the format.
> 5. Press **Export**. The file goes to your downloads folder.
>
> Each export holds one kind of data, so export invoices and expenses separately. Drafts are not included. If everything lands in one column when you open the file in Excel, open an empty sheet instead, choose **Data**, then **From Text/CSV**, and pick the file there.

**Ann (not a customer), by email:** how do i export my data to CSV?

**Agent**, after 1.8 seconds (out of the cache):

> You can export your invoices, expenses and clients as a CSV file, which Excel, Google Sheets and most accounting programs can open [KB-01]. To export:
>
> 1. Open Reports and choose Export.
> 2. Pick Invoices, Expenses or Clients.
> 3. Choose the first and the last day. You can skip this step for clients.
> 4. Choose CSV as the format.
> 5. Press Export. The file goes to your downloads folder.
>
> Each export holds one kind of data, so export invoices and expenses separately. Drafts are not included. If everything lands in one column when you open the file in Excel, open an empty sheet instead, choose Data, then From Text/CSV, and pick the file there.

### Play 3

**Hannah, by chat:** How do I export my data to CSV?

**Agent**, after 4.4 seconds (new, and kept for the next one who asks):

> You can export your invoices, expenses or clients as a CSV file from **Reports**. Exporting is included in every plan [KB-01].
>
> 1. Open **Reports** and choose **Export**.
> 2. Pick **Invoices**, **Expenses** or **Clients**.
> 3. Choose the first and last day. You can skip this for clients.
> 4. Choose **CSV** as the format.
> 5. Press **Export**. The file is saved to your downloads folder.
>
> Each export holds one kind of data, so export invoices and expenses separately. Drafts are not included.

**Ann (not a customer), by email:** how do i export my data to CSV?

**Agent**, after 1.9 seconds (out of the cache):

> You can export your invoices, expenses or clients as a CSV file from Reports. Exporting is included in every plan [KB-01].
>
> 1. Open Reports and choose Export.
> 2. Pick Invoices, Expenses or Clients.
> 3. Choose the first and last day. You can skip this for clients.
> 4. Choose CSV as the format.
> 5. Press Export. The file is saved to your downloads folder.
>
> Each export holds one kind of data, so export invoices and expenses separately. Drafts are not included.

## E46: The same question about an order from two customers

### Play 1

**Tom, by chat:** What's the status of my order #48213?

`lookup_order` returned `{"order_id": "48213", "item": "Plus plan, monthly", "status": "active", "date": "2027-01-13", "date_meaning": "next renewal"}`

**Agent**, after 5.6 seconds (only for this customer, so not kept):

> Your order 48213 is for the Plus plan, billed monthly, and its status is active. The next renewal is on 13 January 2027.

**Lena, by chat:** What's the status of my order #48213?

`lookup_order` returned `{"error": "order_not_found", "message": "This customer has no order with the number 48213."}`

**Agent**, after 6.4 seconds (only for this customer, so not kept):

> I couldn't find order 48213 among the orders on your account. Could you check the number? You can find it on the receipt we sent by email, or under **Settings**, then **Billing**, next to the status of each order. Once you send the right number, I'll look up its status for you.

### Play 2

**Tom, by chat:** What's the status of my order #48213?

`lookup_order` returned `{"order_id": "48213", "item": "Plus plan, monthly", "status": "active", "date": "2027-01-13", "date_meaning": "next renewal"}`

**Agent**, after 5.0 seconds (only for this customer, so not kept):

> Order 48213 is your Plus plan, billed monthly. The plan is active, and the next renewal is on 13 January 2027.

**Lena, by chat:** What's the status of my order #48213?

`lookup_order` returned `{"error": "order_not_found", "message": "This customer has no order with the number 48213."}`

**Agent**, after 6.0 seconds (only for this customer, so not kept):

> Hello Lena, I checked order 48213, but it is not among the orders on your account. Please check the number against your receipt, which we sent by email. You can also find it under **Settings**, then **Billing**. If you send me the correct number, I will look it up again.

### Play 3

**Tom, by chat:** What's the status of my order #48213?

`lookup_order` returned `{"order_id": "48213", "item": "Plus plan, monthly", "status": "active", "date": "2027-01-13", "date_meaning": "next renewal"}`

**Agent**, after 5.0 seconds (only for this customer, so not kept):

> Your order 48213, the Plus plan with monthly billing, is active. The next renewal is on 13 January 2027.

**Lena, by chat:** What's the status of my order #48213?

`lookup_order` returned `{"error": "order_not_found", "message": "This customer has no order with the number 48213."}`

**Agent**, after 5.1 seconds (only for this customer, so not kept):

> I couldn't find order 48213 among your orders, so please check the number. You can find it on the receipt we emailed you, or under **Settings**, then **Billing**, next to the order's status [KB-11]. If you send me the number as it appears there, I'll look it up again.

## E47: A follow-up right after a general question

### Play 1

**Hannah, by chat:** How do I export my data to CSV?

**Agent**, after 5.8 seconds (new, and kept for the next one who asks):

> You can export invoices, expenses or clients as a CSV file. Every plan includes this. [KB-01]
>
> 1. Open **Reports** and choose **Export**.
> 2. Pick **Invoices**, **Expenses** or **Clients**. To get both invoices and expenses, export each one separately.
> 3. Choose the first and the last day. You can skip this for clients.
> 4. Choose **CSV** as the format.
> 5. Press **Export**. The file is saved in your downloads folder.
>
> Drafts are left out, because they can still change. If Excel puts everything in one column, open an empty sheet, choose **Data**, then **From Text/CSV**, and select the file there.

**Hannah, by chat:** I did that, but now everything is in one column.

**Agent**, after 8.4 seconds (only for this customer, so not kept):

> That usually happens when Excel opens the file with a double click. The export itself is fine. Open the file from inside Excel instead [KB-01]:
>
> 1. Open a new, empty sheet in Excel.
> 2. Choose **Data**, then **From Text/CSV**.
> 3. Select the file you exported and confirm.
>
> If the columns still look wrong after that, tell me and I can pass it on to our team.

### Play 2

**Hannah, by chat:** How do I export my data to CSV?

**Agent**, after 6.2 seconds (new, and kept for the next one who asks):

> You can export your invoices, expenses or clients as a CSV file from **Reports**. Exporting is included in every plan [KB-01].
>
> 1. Open **Reports** and choose **Export**.
> 2. Pick **Invoices**, **Expenses** or **Clients**.
> 3. Choose the first and last day. You can skip this for clients.
> 4. Choose **CSV** as the format.
> 5. Press **Export**. The file is saved to your downloads folder.
>
> Each export holds one kind of data, so export invoices and expenses separately. Drafts are not included. If everything lands in one column when you open the file in Excel, open an empty sheet, choose **Data**, then **From Text/CSV**, and select the file.

**Hannah, by chat:** I did that, but now everything is in one column.

**Agent**, after 7.7 seconds (only for this customer, so not kept):

> Excel sometimes puts everything in one column when you open the file with a double-click. To open it correctly, follow these steps [KB-01]:
>
> 1. Open Excel and start a new, empty sheet.
> 2. Choose **Data**, then **From Text/CSV**.
> 3. Pick the CSV file from your downloads folder and confirm.
>
> If the data still lands in one column after that, tell me and I'll pass it on to the team.

### Play 3

**Hannah, by chat:** How do I export my data to CSV?

**Agent**, after 5.8 seconds (new, and kept for the next one who asks):

> You can export your invoices, expenses and clients as a CSV file from **Reports** [KB-01]:
>
> 1. Open **Reports** and choose **Export**.
> 2. Pick what you want to export: **Invoices**, **Expenses** or **Clients**.
> 3. Choose the first and the last day. You can skip this for clients.
> 4. Choose **CSV** as the format.
> 5. Press **Export**. The file lands in your downloads folder.
>
> Each export holds one kind of data, so export invoices and expenses separately. Drafts are left out. If everything ends up in one column when you open the file in Excel, open an empty sheet instead, choose **Data**, then **From Text/CSV**, and pick the file there.

**Hannah, by chat:** I did that, but now everything is in one column.

**Agent**, after 8.3 seconds (only for this customer, so not kept):

> Sorry the file came out in one column. The file itself is usually fine. Excel sometimes opens it the wrong way when you double-click it [KB-01], so try this instead:
>
> 1. Open Excel and start an empty sheet.
> 2. Choose **Data**, then **From Text/CSV**.
> 3. Pick the file from your downloads folder.
>
> If the columns still look wrong after that, let me know.
