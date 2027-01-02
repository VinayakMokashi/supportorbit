"""Opens the chat page in a browser, writes to the agent and takes a picture with the trace of the last answer open.

    uv run python -m scripts.photograph_app picture.png tom "What's the status of my order #48377?"
    uv run python -m scripts.photograph_app picture.png tom "My clients get every invoice twice." --email "Is there any news?"
    uv run python -m scripts.photograph_app picture.png hannah "How do I export my data to CSV?" "How do I export my data to CSV?" --closed

It writes as this customer in the chat, and then by email in a new session. With --closed, the trace stays
closed and the window is taller, so more of the conversation is in the picture. The page and the model are the
real ones, so a message costs about a tenth of a cent. The tickets and conversations go into an empty memory
that is thrown away afterwards, and yours stays as it is. It needs a browser for tests: uv run playwright
install --only-shell --no-remove chromium. With --share, it goes through a public link instead, and logs in
with the name and the password from .env.
"""

import argparse
import re
import sys
import tempfile
from pathlib import Path

import gradio as gr
from playwright.sync_api import Page, sync_playwright

import app
from supportorbit.config import secret
from supportorbit.desk import open_desk
from supportorbit.support_system import today
from supportorbit.synthetic import load


def log_in(page: Page) -> None:
    print(f"Without the login, the page answers {page.request.get(f'{page.url}config').status} (401 means: no entry)\n")
    page.locator("input").first.fill(secret("APP_USERNAME"))
    page.locator("input").last.fill(secret("APP_PASSWORD"))
    page.get_by_role("button", name="Login").click()


def write(page: Page, message: str) -> None:
    said = page.get_by_test_id("bot")
    before = said.count()
    box = page.get_by_placeholder("Type a message...")
    box.fill(message)
    box.press("Enter")
    said.nth(before).wait_for(timeout=90_000)
    if any(app.SORRY in text for text in said.all_inner_texts()[before:]):  # below it, there can be a trace
        sys.exit("The model did not answer. The reason stands above.")


def photograph(page: Page, customer: str, chat: list[str], emails: list[str], picture: str, closed: bool) -> None:
    page.get_by_label("Signed in as").click()
    page.get_by_role("option", name=customer).click()
    page.wait_for_timeout(1_000)  # the examples change to those of this customer
    for message in chat:
        write(page, message)
        page.wait_for_timeout(3_000)  # somebody would read the answer now. Meanwhile, the agent writes its note, and a new message would wait for it
    if emails:
        page.get_by_role("button", name="New session").click()
        page.get_by_role("radio", name="Email").click()
        page.get_by_role("textbox", name="From").wait_for()
        for message in emails:
            write(page, message)
    if not closed:
        page.get_by_text("Agent trace").last.click()
    page.wait_for_timeout(1_000)  # the box slides open, and the page moves to the last answer
    box = page.locator("#message").bounding_box()
    page.screenshot(path=picture, clip={"x": 0, "y": 0, "width": 1200, "height": box["y"] + box["height"] + 30})
    for part in page.get_by_test_id(re.compile("user|bot")).all():
        print(part.inner_text(), end="\n\n")


def main() -> None:
    names = {customer.login: customer.name for customer in load(today()).customers}
    parser = argparse.ArgumentParser(description="Takes a picture of a conversation on the chat page.")
    parser.add_argument("picture", help="where to save the picture, for example picture.png")
    parser.add_argument("login", choices=names, help="who is writing")
    parser.add_argument("messages", nargs="+", help="what they write in the chat")
    parser.add_argument("--email", nargs="+", default=[], help="what they write by email afterwards")
    parser.add_argument("--closed", action="store_true", help="do not open the trace")
    parser.add_argument("--share", action="store_true", help="go through a public link")
    args = parser.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")
    login = (secret("APP_USERNAME"), secret("APP_PASSWORD")) if args.share else None
    with (
        tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder,
        open_desk(None, *(Path(folder) / f"{name}.db" for name in ("system", "memory", "cache"))) as desk,
        sync_playwright() as playwright,
    ):
        address, link = app.start(desk, login, share=args.share, prevent_thread_lock=True, quiet=True)
        if args.share and not link:
            sys.exit("There is no public link. The network or a virus scanner may block it.")
        page = playwright.chromium.launch().new_page(viewport={"width": 1200, "height": 1800 if args.closed else 1500})
        page.goto(link or address)
        if login:
            log_in(page)
        photograph(page, names[args.login], args.messages, args.email, args.picture, args.closed)
        page.context.browser.close()
        gr.close_all(verbose=False)


if __name__ == "__main__":
    main()
