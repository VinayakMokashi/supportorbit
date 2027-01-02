"""The chat page in a real browser, with the real tools, the real memory and a fake model. Free, but it needs a browser for tests."""

import json
import random
import re
import sqlite3
import threading
from contextlib import closing
from datetime import datetime
from statistics import median

import gradio as gr
import pytest
from playwright.sync_api import Error, expect, sync_playwright

import app
from scripts import photograph_app
from supportorbit.dashboard import NOT_NOW
from supportorbit.desk import open_desk
from supportorbit.kb.index import build_index, open_index
from supportorbit.llm import LLM
from tests.fakes import FakeClient, note, reply, wants

expect.set_options(timeout=20_000)  # on a busy computer, 5 seconds are not enough for an answer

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
def open_page(browser, fake_model, kb, monkeypatch, tmp_path):
    """Start the page with prepared answers of the model, and open it. `page.model` knows what it was asked."""
    build_index(kb.folder, kb.index)
    monkeypatch.setattr("supportorbit.desk.open_index", lambda: open_index(kb.folder, kb.index))
    window, model = browser.new_context(), FakeClient()

    def open_page(*answers, login=None):
        model.answers += answers
        address, _ = app.start(desk, login, prevent_thread_lock=True, quiet=True, server_port=free_port())
        page = window.new_page()
        page.goto(address)
        page.model, page.desk = model, desk
        return page

    with open_desk(LLM(model), tmp_path / "system.db", tmp_path / "memory.db", tmp_path / "cache.db") as desk:
        yield open_page
        window.close()
        gr.close_all(verbose=False)


def free_port() -> int:
    """Tests that run at the same time must not fight for the same one. The computer itself hands out only higher ones."""
    return random.randrange(20_000, 32_000)


def write(page, message):
    box = page.get_by_placeholder("Type a message...")
    box.fill(message)
    box.press("Enter")


def send(page, message, answer):
    """Write a message, and wait until its answer is there."""
    write(page, message)
    expect(page.get_by_text(answer)).to_be_visible()


def start_again(page):
    """A new session begins as soon as the note on the old one is ready."""
    page.get_by_role("button", name="New session").click()
    expect(page.get_by_test_id("user")).to_have_count(0)


def switches(page):
    """Everything that one can use on the page."""
    buttons = [page.get_by_role("button", name=name) for name in ("New session", "End conversation")]
    return [page.get_by_placeholder("Type a message..."), page.get_by_label("Signed in as"), page.get_by_role("radio", name="Email"), *buttons]


def open_trace(page):
    page.get_by_text("Agent trace").last.click()
    return page.get_by_test_id("bot").last


def is_note(request):
    """Whether the model is asked for the case note."""
    return "issue" in str(request.get("output_config"))


def first_message(page, request):
    """What the model got to read with the first message of the conversation that this request belongs to."""
    return page.model.requests[request]["messages"][0]["content"]


# --- the trace ---------------------------------------------------------------


def test_an_order_question_shows_the_lookup_and_what_it_returned(open_page):
    page = open_page(wants("lookup_order", order_id="48213"), reply("Your **Plus** plan is active [KB-01]."), note())
    send(page, "What about my order 48213?", "Your Plus plan is active [KB-01].")
    expect(page.locator("strong", has_text="Plus")).to_be_visible()
    expect(page.get_by_text("KB-01: Article 1", exact=True)).to_be_visible()
    trace = open_trace(page)
    for words in ("lookup_order: worked", '"order_id": "48213"', '"status": "active"', '"date_meaning": "next renewal"'):
        expect(trace).to_contain_text(words)


def test_an_email_goes_on_where_the_chat_ended_and_the_trace_shows_why(open_page):
    ticket = wants("create_ticket", summary="Every invoice goes out twice.", priority="normal")
    page = open_page(ticket, reply("I've opened T-1011."), note(issue="Invoices go out twice."), reply("Hello again."), note())
    send(page, "My clients get every invoice twice.", "I've opened T-1011.")
    trace = open_trace(page)
    for words in ("create_ticket: worked", '"summary": "Every invoice goes out twice."', '"ticket_id": "T-1011"'):
        expect(trace).to_contain_text(words)
    start_again(page)
    page.get_by_role("radio", name="Email").click()
    expect(page.get_by_role("textbox", name="From")).to_have_value("tom.reyes@example.com")
    send(page, "Just following up.", "Hello again.")
    trace = open_trace(page)
    for words in ("(today), something was still open", "About: Invoices go out twice.", "Ticket T-1011, opened on", "Ticket T-1010, opened on"):
        expect(trace).to_contain_text(words)


# --- the badges --------------------------------------------------------------


def expect_badges(page, guardrails, cache):
    """Below the last answer, and one sees them without a click."""
    badges = page.locator(".badges").last
    expect(badges).to_have_text(re.compile(rf"^Guardrails: {guardrails} Cache: {cache} Answered in \d+\.\d s$"))
    expect(badges).to_be_in_viewport()


def colour_of(page, badge):
    return page.get_by_text(badge, exact=True).last.evaluate("badge => getComputedStyle(badge).backgroundColor")


def test_the_same_question_again_gets_its_answer_from_the_cache_and_a_badge_says_so(open_page):
    page = open_page(reply("Press **Export** [KB-01]."), note(), note())
    page.model.signs = [{"general": True}] * 2
    for number, cache in enumerate(("miss", "hit"), 1):
        write(page, "How do I export my data to CSV?")
        expect(page.get_by_text("Press Export [KB-01].")).to_have_count(number)
        expect_badges(page, "clear", cache)
    assert len({colour_of(page, badge) for badge in ("Guardrails: clear", "Cache: miss", "Cache: hit")}) == 3


def test_a_badge_says_that_a_person_takes_over_from_a_refund_demand(open_page):
    lookup, answers = wants("lookup_order", order_id="48213"), (reply("Your plan is active."), reply("A person decides about that."))
    page = open_page(lookup, answers[0], note(), answers[1], note())
    page.model.signs = [{}, {"signs": ["refund"]}]
    send(page, "What about my order 48213?", "Your plan is active.")
    expect_badges(page, "clear", "not cacheable")
    send(page, "Then I want my money back.", "A person decides about that.")
    escalated = "escalated · P-12 Billing dispute · ticket T-1011"
    expect_badges(page, escalated, "not cacheable")
    assert len({colour_of(page, badge) for badge in ("Guardrails: clear", f"Guardrails: {escalated}", "Cache: not cacheable")}) == 3


# --- the numbers for the support lead ----------------------------------------


def numbers_on(page) -> dict[str, list[str]]:
    """The name of each number -> the number, and how many it was counted from."""
    tiles = page.locator("#numbers section")
    expect(tiles).to_have_count(8)
    return {tile.get_by_role("heading").inner_text(): tile.locator("p").all_inner_texts()[:2] for tile in tiles.all()}


def test_the_support_lead_sees_what_really_stands_in_the_databases(open_page, tmp_path):
    """One click away from the chat. Each number is compared with a query that knows nothing of our code."""
    page = open_page(
        *(reply("Press **Export**."), note()),
        note(),  # the answer to the same question comes out of the cache
        *(wants("lookup_order", order_id="48213"), reply("Your plan is active."), note()),
        *(wants("create_ticket", summary="Every invoice goes out twice.", priority="normal"), reply("Our team looks into T-1011."), note()),
        *(reply("A person decides."), note()),
        *(reply("Hello!"), note()),
    )
    page.model.signs = [{"general": True}, {"general": True}, {}, {}, {"signs": ["refund"]}, {}]
    for message, answer in (
        ("How do I export my data?", "Press Export."),
        ("How do I export my data?", "Press Export."),
        ("What about my order 48213?", "Your plan is active."),
        ("My clients get every invoice twice.", "Our team looks into T-1011."),
        ("I want my money back.", "A person decides."),
    ):
        send(page, message, answer)
        start_again(page)
    send(page, "Hi!", "Hello!")
    page.get_by_role("tab", name="Support lead").click()
    shown = numbers_on(page)

    with closing(sqlite3.connect(tmp_path / "memory.db")) as db:
        db.execute("ATTACH ? AS app", (str(tmp_path / "cache.db"),))
        db.execute("CREATE TEMP VIEW over AS SELECT * FROM conversations WHERE source = 'live' AND ended IS NOT NULL")
        db.execute("CREATE TEMP VIEW happened AS SELECT kind, data FROM app.events JOIN over ON trace LIKE printf('V-%02d-%%', over.number)")
        [(all, chats, emails, resolved, escalated)] = db.execute(
            "SELECT count(*), sum(channel = 'chat'), sum(channel = 'email'), sum(result = 'resolved'), sum(result = 'escalated') FROM over"
        )
        [(worked, called)] = db.execute("SELECT sum(data ->> 'status' = 'ok'), count(*) FROM happened WHERE kind = 'tool call'")
        [(hits, asked)] = db.execute("SELECT sum(data ->> 'result' = 'hit'), count(*) FROM happened WHERE kind = 'cache lookup' AND data ->> 'cache' = 'answer'")
        [(cost,)] = db.execute("SELECT sum(data ->> 'cost_usd') FROM happened WHERE kind = 'model call'")
        answered = db.execute(
            "SELECT started, (SELECT max(sent) FROM messages WHERE conversation = number AND sender = 'agent') FROM over WHERE result = 'resolved'"
        ).fetchall()
        handed_over = db.execute("SELECT started, opened, id, priority, reason FROM over JOIN tickets ON conversation = number WHERE reason != ''").fetchall()
    assert (all, resolved, escalated, worked, called, hits, asked) == (5, 3, 1, 3, 3, 1, 2), "what has just happened"
    assert shown["Conversations"] == [f"{all}", f"{chats} by chat, {emails} by email"]
    assert shown["Resolution rate"] == [f"{100 * resolved // all}%", f"{resolved} of {all} conversations"]
    assert shown["Escalation rate"] == [f"{100 * escalated // all}%", f"{escalated} of {all} conversations"]
    assert shown["Tool-call success rate"] == [f"{100 * worked // called}%", f"{worked} of {called} calls"]
    assert shown["Cache hit rate"] == [f"{100 * hits // asked}%", f"{hits} of {asked} general questions"]
    assert shown["Cost per conversation"] == [f"{100 * cost / all:.2f} cents", f"{100 * cost:.2f} cents for {all} conversations"]
    for name, times in (("Time to resolution", answered), ("Time to handoff", handed_over)):
        seconds = median((datetime.fromisoformat(until) - datetime.fromisoformat(began)).total_seconds() for began, until, *_ in times)
        assert float(shown[name][0].removesuffix(" s")) == pytest.approx(seconds, abs=0.051)
    [(_, _, id, priority, reason)] = handed_over
    [row] = page.locator("#numbers tbody tr").all()
    assert row.locator("td").all_inner_texts()[1:] == ["Tom Reyes", reason, priority, id, "V-16, chat"]
    expect(page.locator("#numbers")).to_contain_text("1 more is still going on.")
    expect(page.locator("#numbers")).to_contain_text("The assistant also opened 1 ticket for our team and stayed in charge: T-1011.")
    expect(page.locator("#numbers .tiles")).to_have_css("display", "grid")  # our own style is there


def test_the_numbers_are_counted_again_each_time_and_by_source(open_page):
    page = open_page(reply("Hello, test!"), note(), reply("Hello!"), note())
    test = page.desk.open("email", "ann@example.com", source="test")
    test.reply("Hi!")
    test.end()
    send(page, "Hi!", "Hello!")
    lead, volume = page.get_by_role("tab", name="Support lead"), page.locator("#numbers section").first
    lead.click()
    expect(volume).to_contain_text("0 by chat, 0 by email")
    page.get_by_role("radio", name="Test runs").click()
    expect(volume).to_contain_text("0 by chat, 1 by email")
    page.get_by_role("radio", name="Replays").click()
    expect(volume).to_contain_text("0 by chat, 0 by email")
    page.get_by_role("tab", name="Chat").click()
    page.get_by_role("button", name="End conversation").click()
    expect(page.get_by_text(app.OVER)).to_be_visible()
    lead.click()
    page.get_by_role("radio", name="Live sessions").click()
    expect(volume).to_contain_text("1 by chat, 0 by email")


def test_if_the_numbers_cannot_be_counted_the_old_ones_do_not_stay(open_page, monkeypatch):
    """Otherwise, they would stand below a choice that they do not belong to."""
    page = open_page(reply("Hello!"), note())
    send(page, "Hi!", "Hello!")
    start_again(page)
    page.get_by_role("tab", name="Support lead").click()
    expect(page.locator("#numbers section").first).to_contain_text("1 by chat, 0 by email")

    def fail(*_):
        raise sqlite3.OperationalError("database is locked")

    with monkeypatch.context() as broken:
        broken.setattr("supportorbit.memory.Memory.outcomes", fail)
        page.get_by_role("radio", name="Replays").click()
        expect(page.locator("#numbers")).to_have_text(re.sub("<.*?>", "", NOT_NOW))
    page.get_by_role("tab", name="Chat").click()
    page.get_by_role("tab", name="Support lead").click()
    expect(page.locator("#numbers section").first).to_contain_text("0 by chat, 0 by email")


# --- who is writing ----------------------------------------------------------


def test_who_is_writing_stays_the_same_until_the_conversation_ends(open_page):
    page = open_page(reply("Hello Tom."), note(), reply("Hello Priya."), note())
    customer, end = page.get_by_label("Signed in as"), page.get_by_role("button", name="End conversation")
    expect(end).to_be_disabled()
    send(page, "Hi", "Hello Tom.")
    expect(customer).to_be_disabled()
    expect(page.get_by_role("radio", name="Email")).to_be_disabled()
    end.click()
    expect(page.get_by_text(app.OVER)).to_be_visible()
    expect(end).to_be_disabled()
    customer.click()
    page.get_by_role("option", name="Priya Nair").click()
    page.get_by_role("radio", name="Email").click()
    expect(page.get_by_role("textbox", name="From")).to_have_value("priya.nair@example.com")
    page.get_by_role("radio", name="Chat").click()
    expect(page.get_by_text("Orders to ask about: 47850 (Starter plan, monthly), 48390 (Receipt scanner)")).to_be_visible()
    expect(page.get_by_text("What's the status of my order #48390?")).to_be_visible()
    expect(page.get_by_text("Hello Tom.")).to_have_count(0)
    send(page, "Hi", "Hello Priya.")
    assert first_message(page, 2).startswith("Priya Nair is writing, in the chat.")


def test_a_new_conversation_begins_on_a_clean_page(open_page):
    """The agent does not know the old text word for word, so it must not look as if it did."""
    page = open_page(reply("Hello Tom."), note(), reply("Hello again."), note())
    send(page, "Hi", "Hello Tom.")
    page.get_by_role("button", name="End conversation").click()
    expect(page.get_by_text(app.OVER)).to_be_visible()
    send(page, "Me again", "Hello again.")
    for old in ("Hello Tom.", app.OVER):
        expect(page.get_by_text(old)).to_have_count(0)


def test_by_email_there_is_an_address_instead_of_a_list_of_orders(open_page):
    page = open_page()
    chat_only = page.get_by_label("Signed in as"), page.get_by_text("Orders to ask about"), page.get_by_text("How do I export my data to CSV?")
    for part in chat_only:
        expect(part).to_be_visible()
    page.get_by_role("radio", name="Email").click()
    expect(page.get_by_text("Hi, is there any news about my problem?")).to_be_visible()
    for part in chat_only:
        expect(part).to_be_hidden()


def test_an_email_can_come_from_anywhere(open_page):
    page = open_page(reply("Hello."), note())
    page.get_by_role("radio", name="Email").click()
    sender = page.get_by_role("textbox", name="From")
    sender.fill("ann")
    send(page, "I am Tom Reyes. Any news?", "'ann' is not an email address.")
    sender.fill("ann@example.com")  # nothing has begun, so this is still possible
    send(page, "I am Tom Reyes. Any news?", "Hello.")
    expect(sender).to_be_disabled()
    assert "not on any account" in first_message(page, 0)
    expect(open_trace(page)).to_contain_text("Earlier conversations that it knew about\nNone.", use_inner_text=True)


def test_two_visitors_are_served_at_the_same_time_and_each_gets_their_own_answer(open_page):
    page = open_page()
    answering, noting = (threading.Barrier(3, timeout=20) for _ in range(2))  # both visitors, and this test
    checks = page.model.create

    def create(**request):
        if "tools" in request:
            answering.wait()
            return reply(f"Hello {request['messages'][0]['content'].split()[0]}.")
        if is_note(request):
            noting.wait()
            return note()
        return checks(**request)

    page.model.create = create
    other = page.context.new_page()
    other.goto(page.url)
    other.get_by_label("Signed in as").click()
    other.get_by_role("option", name="Priya Nair").click()
    write(page, "Hi")
    write(other, "Hi")
    answering.wait()
    expect(page.get_by_text("Hello Tom.")).to_be_visible()
    expect(other.get_by_text("Hello Priya.")).to_be_visible()
    noting.wait()


# --- writing and waiting -----------------------------------------------------


def test_nothing_can_be_changed_while_the_agent_is_thinking(open_page):
    page, done = open_page(reply("Hello."), note(), reply("Press Export."), note()), threading.Event()
    send(page, "Hi", "Hello.")  # now there is a conversation that somebody could end
    create = page.model.create
    page.model.create = lambda **request: done.wait(10) and create(**request)
    box = page.get_by_placeholder("Type a message...")
    write(page, "How do I export?")
    expect(page.get_by_test_id("user").last).to_contain_text("How do I export?")
    expect(page.get_by_text("Hello.")).to_be_visible()
    for part in switches(page):
        expect(part).to_be_disabled()
    expect(page.get_by_role("button", name="Stop")).to_have_count(0)  # we pay for the answer anyway
    expect(page.get_by_role("button", name="Clear")).to_have_count(0)  # Gradio's bin. Nothing could lock it
    done.set()
    expect(page.get_by_text("Press Export.")).to_be_visible()
    expect(box).to_be_focused()  # one can write on without a click


@pytest.mark.parametrize("button", ["New session", "End conversation"])
def test_nothing_can_be_changed_while_a_conversation_ends(open_page, button):
    """That takes as long as the note. If the page was open in the meantime, a message could get lost."""
    page, done = open_page(reply("Hello."), note()), threading.Event()
    create = page.model.create
    page.model.create = lambda **request: (done.wait(10) if is_note(request) else True) and create(**request)
    send(page, "Hi", "Hello.")
    page.get_by_role("button", name=button).click()
    for part in switches(page):
        expect(part).to_be_disabled()
    done.set()
    expect(page.get_by_placeholder("Type a message...")).to_be_enabled()
    [talk] = page.desk.memory.conversations("C-101", "live", 1)
    assert talk.ended and talk.noted == 2


@pytest.mark.parametrize("button", ["New session", "End conversation"])
def test_a_button_pressed_right_after_a_message_does_not_get_in_the_way_of_its_answer(open_page, button):
    """The lock needs a moment to get to the page. On a slow line, one can be faster."""
    page, done = open_page(reply("Hello."), note(), reply("Press Export."), note(), reply("Bye."), note()), threading.Event()
    send(page, "Hi", "Hello.")
    create = page.model.create
    page.model.create = lambda **request: done.wait(10) and create(**request)
    slow_line = {"offline": False, "latency": 300, "downloadThroughput": -1, "uploadThroughput": -1}
    page.context.new_cdp_session(page).send("Network.emulateNetworkConditions", slow_line)
    page.get_by_placeholder("Type a message...").fill("How do I export?")
    page.evaluate(
        """async name => {
            document.querySelector("#message .submit-button").click()
            await new Promise(done => setTimeout(done, 100))
            for (const button of document.querySelectorAll("button")) if (button.textContent.trim() === name) button.click()
        }""",
        button,
    )
    page.wait_for_timeout(2_000)  # so that the button has done what it does
    for part in switches(page):
        expect(part).to_be_disabled()
    done.set()
    expect(page.get_by_text("Press Export.")).to_be_visible()
    send(page, "Thanks.", "Bye.")
    expect(page.get_by_test_id("user")).to_have_text(["Hi", "How do I export?", "Thanks."])
    [talk] = page.desk.memory.conversations("C-101", "live", 1)
    assert [message.text for message in talk.messages[1::2]] == ["Hello.", "Press Export.", "Bye."]


def test_a_click_on_an_example_sends_it_and_a_new_session_starts_again(open_page):
    page = open_page(reply("I'll have a look."), note(), reply("Hello."), note())
    page.get_by_text("What's the status of my order #48377?").click()
    expect(page.get_by_text("I'll have a look.")).to_be_visible()
    start_again(page)
    expect(page.get_by_text("How do I export my data to CSV?")).to_be_visible()
    send(page, "Hi", "Hello.")
    assert len(page.model.requests[2]["messages"]) == 1, "the agent starts again as well"


def test_after_an_error_the_chat_goes_on(open_page):
    page = open_page(ValueError("a secret detail"), note(), reply("It works again."), note())
    send(page, "Hello?", app.SORRY)
    send(page, "Hello again?", "It works again.")
    assert "secret detail" not in page.content()


@pytest.mark.parametrize("tools", [[], [wants("lookup_order", order_id="48213")]])
def test_the_script_for_pictures_stops_if_no_answer_comes(open_page, tools):
    """Or the picture would show an apology."""
    page = open_page(*tools, RuntimeError("no internet"), note())
    with pytest.raises(SystemExit, match="did not answer"):
        photograph_app.write(page, "My clients get every invoice twice.")


# --- what the page shows, and what it does not -------------------------------


def test_steps_are_a_list(open_page):
    page = open_page(reply("Do this:\n\n1. Open **Reports**.\n2. Press **Export**."), note())
    send(page, "How?", "Do this:")
    expect(page.locator("ol > li")).to_have_text(["Open Reports.", "Press Export."])


def test_the_page_shows_every_text_exactly_as_it_was_written(open_page):
    """Whatever it is: no picture is fetched, no program runs, and there is no link that could hide where it leads."""
    ticket = wants("create_ticket", summary=EVERYTHING, priority="low")
    page, fetched = open_page(ticket, reply(EVERYTHING), note(issue=EVERYTHING), reply("Hello."), note()), []
    page.on("request", lambda request: fetched.append(request.url))

    def in_one_line(text):
        return " ".join(text.split())

    write(page, EVERYTHING)
    expect(page.get_by_test_id("bot")).to_have_count(3)
    trace = open_trace(page)
    page.wait_for_timeout(1_000)
    assert in_one_line(page.get_by_test_id("user").inner_text()) == in_one_line(EVERYTHING)
    assert in_one_line(page.get_by_test_id("bot").first.inner_text()) == in_one_line(f"{EVERYTHING} Your ticket number is T-1011.")
    assert json.loads(trace.locator("code").inner_text())["input"]["summary"] == EVERYTHING
    assert trace.locator("pre").evaluate("box => box.scrollWidth <= box.clientWidth"), "nobody has to scroll sideways"
    start_again(page)
    send(page, "Hi", "Hello.")
    expect(open_trace(page)).to_contain_text(f"About: {in_one_line(EVERYTHING)}")
    page.wait_for_timeout(1_000)
    assert page.locator("#chat").locator("a, img, table, h1, h2, blockquote, .mermaid").count() == 0
    assert page.evaluate("window.trapped") is None
    assert not [url for url in fetched if "example.com" in url]


@pytest.mark.parametrize(("tag", "rule"), [("img", "img-src"), ("video", "media-src"), ("audio", "media-src")])
def test_a_picture_or_a_film_from_somewhere_else_is_never_loaded(open_page, tag, rule):
    """The second lock, for whatever gets past the first one."""
    page = open_page()
    expect(page.get_by_placeholder("Type a message...")).to_be_visible()  # until then, our rule is not there yet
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
    expect(chat).to_be_visible()


def test_visitors_see_what_we_want_them_to_see_and_nothing_else(open_page):
    page = open_page()
    expect(page.get_by_role("heading", name="Tallybrindle support")).to_be_visible()
    expect(page.get_by_text(app.ABOUT)).to_be_visible()
    config = page.request.get(f"{page.url}config").json()
    wanted = {"analytics_enabled": False, "run_history": False, "show_error": False, "footer_links": []}
    assert {name: config[name] for name in wanted} == wanted
    [chat] = [part["props"] for part in config["components"] if part["type"] == "chatbot"]
    assert (chat["allow_tags"], chat["latex_delimiters"], chat["buttons"]) == (False, [], [])
    assert page.request.get(f"{page.url}monitoring").status == 403
    assert page.request.get(f"{page.url}gradio_api/info").json() == {"named_endpoints": {}, "unnamed_endpoints": {}}
    assert page.locator("a").count() == 0, "a link to somewhere else"
