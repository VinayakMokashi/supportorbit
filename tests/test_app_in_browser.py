"""The chat page in a real browser, with a fake model behind it. Free, but it needs a browser for tests."""

import socket
import threading

import gradio as gr
import pytest
from playwright.sync_api import Error, expect, sync_playwright

import app
from supportorbit.kb.index import build_index, open_index
from supportorbit.llm import LLM
from supportorbit.prompts import system_prompt
from supportorbit.support_system import today
from tests.fakes import FakeClient, reply

EVERYTHING = """# Big
<img src="x" onerror="window.trapped = true"><script>window.trapped = true</script> <b>&lt;</b> &amp;
![x](https://example.com/picture.png) ![x][1] [here](https://example.com/link) <https://example.com/address> www.example.com www.tallybrindle.com∕login.example.com
Big again
---
| a | b |
|---|---|
> 5 \\ 6 `code` $x$ ~~gone~~ a_b_c \\![x](https://example.com/escaped.png)
[1]: https://example.com/reference.png
```mermaid
flowchart TD
A["<img src='https://example.com/diagram.png'>"] --> B
```"""


@pytest.fixture(scope="module")
def browser():
    with sync_playwright() as playwright:
        try:
            browser = playwright.chromium.launch()
        except Error as problem:
            if "playwright install" not in str(problem):
                raise
            pytest.skip("No browser for tests. Run: uv run playwright install --only-shell --no-remove chromium")
        yield browser
        browser.close()


@pytest.fixture
def open_page(browser, fake_model, kb):
    """Start the page with prepared answers of the model, and open it. `open_page.model` knows what it was asked."""
    window = browser.new_context()

    def open_page(*answers, login=None):
        build_index(kb.folder, kb.index)
        open_page.model = FakeClient(*[reply(answer) if isinstance(answer, str) else answer for answer in answers])
        index, llm = open_index(kb.folder, kb.index), LLM(open_page.model)
        address, _ = app.start(index, llm, login, prevent_thread_lock=True, quiet=True, server_port=free_port())
        page = window.new_page()
        page.goto(address)
        return page

    yield open_page
    window.close()
    gr.close_all(verbose=False)


def free_port() -> int:
    """Tests that run at the same time must not fight for the same one."""
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        return probe.getsockname()[1]


def send(page, message):
    box = page.locator("textarea").last
    box.fill(message)
    box.press("Enter")


def test_a_question_gets_an_answer_with_its_source(open_page):
    page = open_page("Open **Reports** [KB-01].")
    send(page, "How do I export?")
    expect(page.get_by_test_id("user")).to_contain_text("How do I export?")
    expect(page.get_by_text("Open Reports [KB-01].")).to_be_visible()
    expect(page.locator("strong", has_text="Reports")).to_be_visible()
    expect(page.get_by_text("KB-01: Article 1")).to_be_visible()
    [request] = open_page.model.requests
    assert request["messages"][0]["content"].endswith("<message>\ncustomer: How do I export?\n</message>")
    assert request["system"][0]["text"] == system_prompt(today())


def test_an_example_is_a_question_too(open_page):
    page = open_page("Yes.")
    page.get_by_text(app.EXAMPLES[0]).click()
    expect(page.get_by_test_id("bot")).to_contain_text("Yes.")
    assert app.EXAMPLES[0] in open_page.model.requests[0]["messages"][0]["content"]


def test_steps_are_a_list(open_page):
    page = open_page("Do this:\n\n1. Open **Reports**.\n2. Press **Export**.")
    send(page, "How?")
    expect(page.locator("ol > li")).to_have_text(["Open Reports.", "Press Export."])


def test_after_an_error_the_chat_goes_on(open_page):
    page = open_page(ValueError("a secret detail"), "It works again.")
    send(page, "Hello?")
    expect(page.get_by_test_id("bot")).to_contain_text("something went wrong")
    send(page, "Hello again?")
    expect(page.get_by_test_id("bot").last).to_contain_text("It works again.")
    assert "secret detail" not in page.content()


def test_two_visitors_are_answered_at_the_same_time(open_page):
    page = open_page("Yes.", "Yes.")
    answer, everybody_is_here = open_page.model.create, threading.Barrier(3, timeout=20)

    def create(**request):
        everybody_is_here.wait()  # both questions, and this test
        return answer(**request)

    open_page.model.create = create
    other = page.context.new_page()
    other.goto(page.url)
    for visitor in (page, other):
        send(visitor, "Is it?")
        expect(visitor.get_by_role("button")).to_have_count(1)  # only "Clear", and no way to stop an answer that we pay for
    everybody_is_here.wait()
    for visitor in (page, other):
        expect(visitor.get_by_test_id("bot")).to_contain_text("Yes.")


def test_the_page_shows_an_answer_exactly_as_the_model_wrote_it(open_page):
    """Whatever it is: no picture is fetched, no program runs, and there is no link that could hide where it leads."""
    page, fetched = open_page(EVERYTHING), []
    page.on("request", lambda request: fetched.append(request.url))
    send(page, "Hello?")
    answer = page.get_by_test_id("bot")
    expect(answer).to_contain_text("flowchart")
    page.wait_for_timeout(1_000)
    assert " ".join(answer.inner_text().split()) == " ".join(EVERYTHING.split())
    assert answer.locator("a, img, table, code, h1, h2, blockquote, .mermaid").count() == 0
    assert page.evaluate("window.trapped") is None
    assert not [url for url in fetched if "example.com" in url]


@pytest.mark.parametrize(("tag", "rule"), [("img", "img-src"), ("video", "media-src"), ("audio", "media-src")])
def test_a_picture_or_a_film_from_somewhere_else_is_never_loaded(open_page, tag, rule):
    """The second lock, for whatever gets past the first one."""
    page = open_page()
    expect(page.locator("textarea")).to_be_visible()  # until then, our rule is not there yet
    stopped_by = page.evaluate(
        """tag => new Promise(done => {
            document.addEventListener("securitypolicyviolation", event => done(event.effectiveDirective))
            setTimeout(() => done("nothing"), 5000)
            document.body.append(Object.assign(document.createElement(tag), {src: "https://example.com/file"}))
        })""",
        tag,
    )
    assert stopped_by == rule


def test_with_a_login_the_page_is_closed_to_strangers(open_page):
    page = open_page(login=("ann", "right"))
    chat = page.locator("textarea")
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


def test_visitors_see_what_we_want_them_to_see_and_nothing_else(open_page):
    page = open_page()
    expect(page.get_by_role("heading", name="Tallybrindle support")).to_be_visible()
    expect(page.get_by_text(app.ABOUT)).to_be_visible()
    for example in app.EXAMPLES:
        expect(page.get_by_text(example)).to_be_visible()
    config = page.request.get(f"{page.url}config").json()
    wanted = {"analytics_enabled": False, "run_history": False, "show_error": False, "footer_links": []}
    assert {name: config[name] for name in wanted} == wanted
    [chat] = [part["props"] for part in config["components"] if part["type"] == "chatbot"]
    assert (chat["allow_tags"], chat["latex_delimiters"], chat["buttons"]) == (False, [], [])
    assert page.request.get(f"{page.url}monitoring").status == 403
    assert page.request.get(f"{page.url}gradio_api/info").json() == {"named_endpoints": {}, "unnamed_endpoints": {}}
    assert page.locator("a").count() == 0, "a link to somewhere else"
