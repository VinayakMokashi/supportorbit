"""Opens the tab "Support lead" in a browser, with the main databases behind it, and compares each number with a plain database query.

    uv run python docs/evidence/29-dashboard/compare.py

It also takes the pictures in this folder. It calls no model, so it costs nothing. It needs a browser for tests (see the README).
"""

import re
import sqlite3
import sys
from contextlib import closing
from datetime import datetime
from pathlib import Path
from statistics import median

import gradio as gr
from playwright.sync_api import Page, sync_playwright

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2]))  # the folder of the project

import app  # noqa: E402
from supportorbit.config import APP_DB, MEMORY  # noqa: E402
from supportorbit.desk import open_desk  # noqa: E402

PICTURES = {"Live sessions": "live.png", "Replays": "replays.png"}
VIEWS = (
    "CREATE TEMP VIEW over AS SELECT * FROM conversations WHERE ended IS NOT NULL AND source = '{source}'",
    "CREATE TEMP VIEW happened AS SELECT kind, data FROM app.events JOIN over ON trace LIKE printf('V-%02d-%%', over.number)",
)
QUERIES = {
    "Conversations": "SELECT count(*), total(channel = 'chat'), total(channel = 'email') FROM over",
    "Resolution rate": "SELECT total(result = 'resolved'), count(*) FROM over",
    "Escalation rate": "SELECT total(result = 'escalated'), count(*) FROM over",
    "Tool-call success rate": "SELECT total(data ->> 'status' = 'ok'), count(*) FROM happened WHERE kind = 'tool call' AND data ->> 'status' <> 'not run'",
    "Time to resolution": "SELECT started, max(sent) FROM over JOIN messages ON conversation = number WHERE result = 'resolved' AND sender = 'agent' GROUP BY number",
    "Time to handoff": "SELECT started, min(opened) FROM over JOIN tickets ON conversation = number WHERE result = 'escalated' AND reason <> '' GROUP BY number",
    "Cache hit rate": "SELECT total(data ->> 'result' = 'hit'), count(*) FROM happened WHERE kind = 'cache lookup' AND data ->> 'cache' = 'answer'",
    "Cost per conversation": "SELECT total(data ->> 'cost_usd'), (SELECT count(DISTINCT trace) FROM app.events JOIN over ON trace LIKE printf('V-%02d-%%', over.number)) FROM happened",
}


def asked(source: str) -> dict[str, str]:
    """The answers of the database, in the words of the page."""
    with closing(sqlite3.connect(f"{MEMORY.as_uri()}?mode=ro", uri=True)) as db:
        db.execute("ATTACH ? AS app", (f"{APP_DB.as_uri()}?mode=ro",))
        for view in VIEWS:
            db.execute(view.format(source=source))
        rows = {name: db.execute(query).fetchall() for name, query in QUERIES.items()}
    found = {}
    for name, answer in rows.items():
        if name.startswith("Time"):
            seconds = [(datetime.fromisoformat(end) - datetime.fromisoformat(start)).total_seconds() for start, end in answer]
            found[name] = "–" if not seconds else f"{median(seconds):.1f} s" if median(seconds) < 10 else f"{median(seconds):.0f} s"
        elif name == "Conversations":
            found[name] = "{}, {:.0f} by chat, {:.0f} by email".format(*answer[0])
        elif name == "Cost per conversation":
            [(dollars, number)] = answer
            found[name] = f"{100 * dollars / number:.2f} cents" if number else "–"
        else:
            [(part, whole)] = answer
            found[name] = f"{100 * part / whole:.0f}%, {part:.0f} of {whole}" if whole else "–, 0 of 0"
    return found


def shown(page: Page, source: str) -> dict[str, str]:
    """The same, as it stands on the page."""
    page.get_by_role("radio", name=source).click()
    page.wait_for_timeout(1_500)
    found = {}
    for tile in page.locator("#numbers section").all():
        name, value, counted, _ = tile.locator("h2, p").all_inner_texts()
        counted = re.sub(r"( of \d+) .*", r"\1", counted)  # "6 of 11", without the word for what was counted
        found[name] = value if name.startswith(("Time", "Cost")) else f"{value}, {counted}"
    return found


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    different = []
    with open_desk() as desk, sync_playwright() as playwright:
        address, _ = app.start(desk, prevent_thread_lock=True, quiet=True)
        page = playwright.chromium.launch().new_page(viewport={"width": 1200, "height": 900})
        page.goto(address)
        page.get_by_role("tab", name="Support lead").click()
        page.locator("#numbers section").first.wait_for()
        for source, label in (("live", "Live sessions"), ("test", "Test runs"), ("replay", "Replays")):
            on_the_page, by_query = shown(page, label), asked(source)
            print(f"\n{label}\n\n| Number | On the page | By query |\n|---|---|---|")
            for name, answer in by_query.items():
                print(f"| {name} | {on_the_page[name]} | {answer} |")
                different += [f"{label}: {name}"] * (on_the_page[name] != answer)
            if label in PICTURES:
                page.screenshot(path=HERE / PICTURES[label], full_page=True)
        page.context.browser.close()
        gr.close_all(verbose=False)
    print(f"\nDifferent: {', '.join(different) or 'nothing'}")


if __name__ == "__main__":
    main()
