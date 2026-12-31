"""Opens the chat page in a browser, asks a question and takes a picture of the answer.

    uv run python -m scripts.photograph_app "How do I export my data to CSV?" picture.png

It starts the real app with the real model, so it costs a fraction of a cent. It needs a browser
for tests: uv run playwright install --only-shell --no-remove chromium. With --share, it goes
through a public link instead, and logs in with the name and the password from .env.
"""

import argparse
import sys

import gradio as gr
from playwright.sync_api import sync_playwright

import app
from supportorbit.config import secret


def photograph(address: str, question: str, picture: str, needs_login: bool) -> None:
    with sync_playwright() as playwright:
        page = playwright.chromium.launch().new_page(viewport={"width": 1000, "height": 1000})
        page.goto(address)
        if needs_login:
            print(f"Without the login, the page answers {page.request.get(f'{address}/config').status} (401 means: no entry)\n")
            page.locator("input").first.fill(secret("APP_USERNAME"))
            page.locator("input").last.fill(secret("APP_PASSWORD"))
            page.get_by_role("button", name="Login").click()
        box = page.get_by_placeholder("Type a message...")
        box.fill(question)
        box.press("Enter")
        page.get_by_test_id("bot").first.wait_for(timeout=60_000)
        page.wait_for_timeout(1_000)  # the box with the sources slides open
        page.screenshot(path=picture)
        print(f"{question}\n\n" + "\n\n".join(part.inner_text() for part in page.get_by_test_id("bot").all()))


def main() -> None:
    parser = argparse.ArgumentParser(description="Takes a picture of the chat page.")
    parser.add_argument("question")
    parser.add_argument("picture", help="where to save the picture, for example picture.png")
    parser.add_argument("--share", action="store_true", help="go through a public link")
    args = parser.parse_args()
    address, link = app.main(["--share"] if args.share else [], prevent_thread_lock=True)
    if args.share and not link:
        sys.exit("There is no public link. The network or a virus scanner may block it.")
    sys.stdout.reconfigure(errors="replace")
    photograph(link or address, args.question, args.picture, needs_login=args.share)
    gr.close_all()


if __name__ == "__main__":
    main()
