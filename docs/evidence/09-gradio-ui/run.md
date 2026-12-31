# Step 9 evidence: the chat page answers a real question

Date: 2026-12-31, on Windows 11. Real output.

## The page, on this computer

This command starts the page, asks one question in a real browser, and takes the picture:

```
> uv run python -m scripts.photograph_app "How do I export my data to CSV?" docs/evidence/09-gradio-ui/chat-page.png
* Running on local URL:  http://127.0.0.1:7860
How do I export my data to CSV?

You can export your invoices, expenses or clients as a CSV file. Open Reports, choose Export, pick what you want to export, choose the first and last day, select CSV as the format and press Export. The file is saved to your downloads folder. [KB-01]

Each export holds one kind of data, so export invoices and expenses separately if you need both. Drafts are not included, because they can still change.

Sources

KB-01: Export your data to CSV
Closing server running on port: 7860
```

Everything in the answer is in [KB-01](../../../data/kb/kb-01-export-your-data-to-csv.md).

![The chat page with the question, the answer and its source](chat-page.png)

To open the page yourself: `uv run python app.py`.

## The public link: blocked on this computer

The spec asks for a link that can be shared. The code for it is there, but there is no link yet:

```
> uv run python app.py --share
* Running on local URL:  http://127.0.0.1:7860

Could not create share link. Please check your internet connection or our status page: https://status.gradio.app.
```

The internet connection is fine. For the link, Gradio downloads and starts a small helper program, and the virus scanner on this computer refuses to let it start ("Access is denied"). It treats the program as a tool of attackers, because it opens a way into the computer from outside. I did not get around the scanner. Whether to allow the program is Vinayak's decision, see question 2 in [STATUS.md](../../STATUS.md).

Once the program is allowed, one command brings the link:

```
uv run python app.py --share
```

Visitors log in with the name and the password that stand in `.env` as `APP_USERNAME` and `APP_PASSWORD`. A test in a real browser checks that nobody gets in without them.
