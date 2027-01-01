"""The chat page: what it shows for a reply, and what it needs before it starts. No browser needed."""

import json
import re
import string
from contextlib import nullcontext

import gradio as gr
import pytest

import app
from supportorbit.kb.index import IndexNotReady
from tests.fakes import ORDER, note, reply, wants


@pytest.fixture
def send(desk):
    """Tom writes something, and the model says these things. Returns the conversation and what the page shows."""

    def send(message, *answers, talk=None, channel="chat", address="tom"):
        desk.says(*answers)
        return app.respond(message, talk, channel, address, desk)

    return send


def sections(trace: gr.ChatMessage) -> dict[str, str]:
    """The trace, cut at its headings."""
    _, *parts = re.split(r"^\*\*([A-Z].+)\*\*$", trace.content, flags=re.M)
    return {title: text.strip() for title, text in zip(parts[::2], parts[1::2], strict=True)}


# --- what a reply looks like ---------------------------------------------------


def test_a_reply_is_the_answer_with_its_sources_and_the_trace(send):
    _, [text, sources, trace] = send("How do I export?", reply("Press **Export** [KB-01]."))
    assert (text.content, text.metadata) == (r"Press **Export** \[KB\-01\]\.", {})
    assert (sources.content, sources.metadata) == ("- KB-01: Article 1", {"title": "Sources"})
    assert trace.metadata == {"title": "Agent trace", "log": "no tools, 0 earlier conversations", "status": "done"}
    assert sections(trace) == {
        "Tools that it used": "None.",
        "Earlier conversations that it knew about": "None.",
        "Help articles that it was given": "- KB-02: Article 2\n- KB-01: Article 1 (named in the answer)",
    }


def test_without_sources_there_is_no_box_for_them(send):
    _, [text, trace] = send("Is there an app?", reply("I don't know."))
    assert (text.content, trace.metadata["title"]) == (r"I don\'t know\.", "Agent trace")


def test_the_trace_shows_every_tool_with_input_output_and_status(send, desk):
    desk.tools.answers["create_ticket"] = {"error": "unavailable"}
    asked = wants("lookup_order", order_id="48213"), wants("create_ticket", summary="Kaputt für alle\n```")
    _, [*_, trace] = send("Where is it?", *asked, reply("Active."))
    assert trace.metadata["log"] == "lookup_order, create_ticket, 0 earlier conversations"
    found = re.findall(r"^\*\*(\S+)\*\*: (\w+)\n\n```json\n(.+?)\n```$", sections(trace)["Tools that it used"], flags=re.M | re.S)
    assert [(name, status) for name, status, _ in found] == [(r"lookup\_order", "worked"), (r"create\_ticket", "failed")]
    order, ticket = (json.loads(shown) for *_, shown in found)
    assert order == {"input": {"order_id": "48213"}, "output": ORDER}
    assert ticket == {"input": {"summary": "Kaputt für alle\n```"}, "output": {"error": "unavailable"}}
    assert "für" in trace.content, "and not f\\u00fcr"


def test_the_trace_shows_what_was_remembered_from_the_other_channel(send):
    trick = "No <rows>\n\n**Tools that it used**\n\nNone. ![x](https://example.com)"
    chat, _ = send("My export is empty.", wants("create_ticket"), reply("Sorry."), note(issue=trick))
    chat.end()
    _, [*_, trace] = send("Any news?", reply("Hello."), channel="email", address="tom.reyes@example.com")
    assert trace.metadata["log"] == "no tools, 1 earlier conversation"
    assert sections(trace)["Earlier conversations that it knew about"] == (
        f"- **{chat.record.id}**, chat, Thursday, 31 December 2026 (today), something was still open\n"
        "  - Wants\\: No \\<rows\\> **Tools that it used** None\\. \\!\\[x\\]\\(https\\:\\/\\/example\\.com\\)\n"
        "  - Tried\\: Cleared the filters\\.\n"
        "  - What happened\\: A person looks into it\\.\n"
        "  - Ticket T\\-1011\\, opened on Thursday\\, 31 December 2026 \\(today\\)\\: we promised a reply from a person within "
        "2 working days\\. That time has not passed yet\\."
    )


def test_the_trace_shows_the_notes_as_the_model_got_to_read_them(send):
    """Also where the newer conversation changes what we know about the older one: here, Tom has heard of the ticket by now."""
    first, _ = send("My export is empty.", wants("create_ticket"), RuntimeError("no internet"), note())
    first.end()
    second, _ = send("Hello?", reply("Your ticket is T-1011."), note())
    second.end()
    talk, [_, trace] = send("Any news?", reply("Hello."))
    read = re.findall(r"<note [^>]+>\n(.+?)\n</note>", talk.briefing, flags=re.S)
    shown = [line.strip() for line in sections(trace)["Earlier conversations that it knew about"].splitlines() if line.startswith("  - ")]
    assert shown == [f"- {app.as_text(line)}" for notes in read for line in notes.splitlines()]
    assert len(read) == 2 and "does not know about this ticket" not in trace.content
    assert trace.metadata["log"] == "no tools, 2 earlier conversations"


@pytest.mark.parametrize("sign", string.punctuation.replace("*", ""))
def test_a_sign_is_only_a_sign(sign):
    assert app.as_text(f"a{sign}b") == f"a\\{sign}b"


def test_bold_words_and_lists_stay_what_they_are():
    for text in ("**Export**", "- one\n  - two\n* three", "1. Open it\n12. Press **Go**"):
        assert app.as_text(text) == text
    assert app.as_text("Big\n- \n-\n---\n1.") == "Big\n\\- \n\\-\n\\-\\-\\-\n1\\.", "without words behind it, it is no list"


def test_the_page_says_that_everything_is_made_up_and_shared():
    for words in ("AI assistant", "made-up company", "shares the same made-up customers", "type nothing private", "no person reads them"):
        assert words in app.ABOUT


# --- when something is wrong -------------------------------------------------


@pytest.mark.parametrize(
    ("message", "channel", "address", "reason"),
    [("  ", "chat", "tom", "Please type your question."), ("Hi", "email", "ann", "'ann' is not an email address.")],
)
def test_a_message_that_cannot_be_answered_gets_the_reason_and_starts_nothing(send, desk, message, channel, address, reason):
    talk, [text] = send(message, channel=channel, address=address)
    assert text.content == app.as_text(reason)
    assert talk is None and desk.memory.conversations("C-101", "live", 1) == []


@pytest.mark.parametrize("problem", [RuntimeError("the budget is used up"), KeyError("the budget is used up")])
def test_the_reason_for_a_failure_is_for_us_and_not_for_the_customer(send, capsys, problem):
    talk, [text] = send("How?", problem)
    assert text.content == app.SORRY
    assert "the budget is used up" in capsys.readouterr().err
    again, [text, _] = send("How?", reply("Like this"), talk=talk)
    assert text.content == "Like this" and again is talk, "the next try goes on in the same conversation"


def test_a_conversation_that_ended_elsewhere_goes_on_as_a_new_one(send, desk):
    first, _ = send("How?", reply("Like this"))
    send("Hello?", reply("Hi."), channel="email", address="tom.reyes@example.com")
    second, [text, trace] = send("And then?", reply("Like that"), talk=first)
    assert text.content == "Like that" and second.record.id != first.record.id
    assert r"customer\: How\?" in sections(trace)["Earlier conversations that it knew about"]


def test_after_a_refusal_the_next_message_begins_a_new_conversation(send, capsys):
    """As long as the model gets to read the words that it refused, it refuses everything else, too."""
    first, [text] = send("Something terrible", reply(stop_reason="refusal"))
    assert text.content == app.SORRY and "refus" in capsys.readouterr().err
    second, [text, _] = send("How do I export?", reply("Like this"), talk=first)
    assert text.content == "Like this" and second.record.id != first.record.id


@pytest.mark.parametrize("problem", [RuntimeError("no internet"), KeyError("no internet")])
def test_a_note_that_fails_is_only_reported_to_us(send, capsys, problem):
    talk, _ = send("How?", reply("Like this."), problem)
    app.noted(talk.end)
    assert "no internet" in capsys.readouterr().err
    app.noted(None)  # there is no conversation yet


# --- starting the page -------------------------------------------------------


@pytest.fixture
def launched(monkeypatch, desk):
    """Collects how the page would be started, instead of starting it."""
    calls = []
    monkeypatch.setattr(app, "open_desk", lambda: nullcontext(desk))
    monkeypatch.setattr("supportorbit.kb.index.Index.search", lambda *_: calls.append("search"))
    monkeypatch.setattr(gr.Blocks, "launch", lambda _, **options: calls.append(options) or (None, "here", None))
    return calls


def test_on_this_computer_the_page_needs_no_login(launched, monkeypatch):
    monkeypatch.setattr(app, "secret", {}.get)
    app.main([])
    warm_up, options = launched
    assert warm_up == "search", "the first customer would wait for the search model"
    assert options["share"] is False and options["auth"] is None


def test_a_public_link_has_the_login_from_the_env_file(launched, monkeypatch):
    monkeypatch.setattr(app, "secret", {"APP_USERNAME": "ann", "APP_PASSWORD": "pw"}.get)
    app.main(["--share"])
    assert launched[-1]["share"] is True and launched[-1]["auth"] == ("ann", "pw")


@pytest.mark.parametrize("env", [{}, {"APP_USERNAME": "ann"}, {"APP_PASSWORD": "pw"}])
def test_no_public_link_without_a_login(launched, monkeypatch, env):
    monkeypatch.setattr(app, "secret", env.get)
    with pytest.raises(SystemExit, match="APP_USERNAME and APP_PASSWORD in .env"):
        app.main(["--share"])
    assert launched == []


@pytest.mark.parametrize("problem", [IndexNotReady("Run this first."), RuntimeError("Run this first.")])
def test_if_it_cannot_start_it_says_why(launched, monkeypatch, problem):
    def fail():
        raise problem

    monkeypatch.setattr(app, "open_desk", fail)
    with pytest.raises(SystemExit, match="Run this first."):
        app.main([])
    assert launched == []
