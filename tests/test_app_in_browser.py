"""The chat page in a real browser, with a fake model behind it. Free, but it needs a browser for tests."""

import gradio as gr
import pytest
from playwright.sync_api import Error, expect, sync_playwright

import app
from supportorbit.kb.index import build_index, open_index
from supportorbit.llm import LLM
from tests.fakes import FakeClient, reply


@pytest.fixture(scope="module")
def browser():
    with sync_playwright() as playwright:
        try:
            browser = playwright.chromium.launch()
        except Error as problem:
            if "playwright install" not in str(problem):
                raise
            pytest.skip("No browser for tests. Run: uv run playwright install --only-shell chromium")
        yield browser
        browser.close()


@pytest.fixture
def open_page(browser, fake_model, kb):
    """Start the page with a prepared answer of the model, and open it."""
    window = browser.new_context()

    def open_page(answer="Hello", login=None):
        build_index(kb.folder, kb.index)
        index = open_index(kb.folder, kb.index)
        address, _ = app.start(index, LLM(FakeClient(reply(answer))), login, prevent_thread_lock=True, quiet=True)
        page = window.new_page()
        page.goto(address)
        return page

    yield open_page
    window.close()
    gr.close_all(verbose=False)


def send(page, message):
    box = page.get_by_placeholder("Type a message...")
    box.fill(message)
    box.press("Enter")


def test_a_question_gets_an_answer_with_its_source(open_page):
    page = open_page("Open **Reports** [KB-01].")
    send(page, "How do I export?")
    expect(page.get_by_test_id("user")).to_contain_text("How do I export?")
    expect(page.get_by_text("Open Reports [KB-01].")).to_be_visible()
    expect(page.locator("strong", has_text="Reports")).to_be_visible()
    expect(page.get_by_text("KB-01: Article 1")).to_be_visible()


def test_text_that_looks_like_a_program_does_nothing(open_page):
    trap = '<img src="x" onerror="window.trapped = true"><script>window.trapped = true</script>'
    page = open_page(f"Done {trap} ![x](https://example.com/secret.png)")
    fetched = []
    page.on("request", lambda request: fetched.append(request.url))
    send(page, f"Hi {trap}")
    expect(page.get_by_test_id("bot")).to_contain_text("secret.png")
    page.wait_for_timeout(300)
    assert page.evaluate("window.trapped") is None
    assert not [url for url in fetched if "example.com" in url], "the page fetched a picture from an address in the answer"


def test_with_a_login_the_page_is_closed_to_strangers(open_page):
    page = open_page(login=("ann", "right"))
    chat = page.get_by_placeholder("Type a message...")
    assert page.request.get(f"{page.url}config").status == 401

    def log_in(password):
        page.locator("input").first.fill("ann")
        page.locator("input").last.fill(password)
        page.get_by_role("button", name="Login").click()

    log_in("wrong")
    expect(page.get_by_text("Incorrect")).to_be_visible()
    expect(chat).not_to_be_visible()
    log_in("right")
    expect(chat).to_be_visible(timeout=10_000)
