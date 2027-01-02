---
id: KB-02
title: Fix an export that is empty or incomplete
category: Data
---

Find your problem below, and follow what it says there.

## The file is empty or holds only the column names

Usually a filter is still on. The export then looks for data that does not exist, such as paid invoices of a client who has never paid.

1. Open **Reports** and choose **Export**.
2. Press **Clear filters**.
3. Choose the dates again and press **Export**.

If the file is still empty after that, write to us, and we will look into it.

## Some invoices are missing, but others are there

- **The days you chose** decide what is in the file. Look at the first and the last day once more, and press **Clear filters**.
- **Drafts** are never exported, because they can still change. An invoice is in the export once you have finished it and sent it to your client. Do not send one only for the export: it cannot be changed after that.
- **Dates** in an export are invoice dates, not payment dates. An invoice from December that was paid in January is in the December export.

## Some letters look wrong

The file itself is fine, but Excel sometimes reads it the wrong way. The last part of "Export your data to CSV" shows how to open it so that this does not happen.
