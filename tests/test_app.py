"""The chat page: what it answers, and what it needs before it starts."""

import gradio as gr
import pytest

import app
from supportorbit.kb.answer import Answer, UnusableMessage
from supportorbit.kb.index import IndexNotReady


@pytest.fixture
def ask(monkeypatch):
    """Send a message to the page. The agent behind it gives a prepared answer."""

    def ask(message, answer=Answer("Yes.", {}, [])):
        def answer_from_kb(question, *_):
            ask.questions.append(question)
            if isinstance(answer, Exception):
                raise answer
            return answer

        monkeypatch.setattr(app, "answer_from_kb", answer_from_kb)
        return app.respond(message, index=None, llm=None)

    ask.questions = []
    return ask


def test_a_reply_is_the_answer_and_a_box_with_its_sources(ask):
    answer = Answer("Press **Export** [KB-01].", {"KB-01": "Export your data", "KB-02": "Fix an export"}, [])
    text, box = ask("How do I export?", answer)
    assert ask.questions == ["How do I export?"]
    assert (text.content, text.metadata) == ("Press **Export** [KB-01].", {})
    assert box.content == "- KB-01: Export your data\n- KB-02: Fix an export"
    assert box.metadata == {"title": "Sources"}


def test_without_sources_there_is_no_box(ask):
    [text] = ask("Is there an app?", Answer("I don't know.", {}, []))
    assert text.content == "I don't know."


def test_html_and_pictures_in_an_answer_stay_text(ask):
    [text] = ask("How?", Answer('5 < 6 <img src="x"> ![x](https://example.com/x.png)', {}, []))
    assert text.content == '5 &lt; 6 &lt;img src="x"> !\\[x](https://example.com/x.png)'


def test_a_message_that_cannot_be_answered_gets_the_reason(ask):
    [text] = ask(" ", UnusableMessage("Please type your question."))
    assert text.content == "Please type your question."


def test_the_page_says_what_this_version_cannot_do():
    for words in ("AI assistant", "does not remember earlier messages", "cannot look up orders", "nobody gets a message"):
        assert words in app.ABOUT


def test_the_reason_for_a_failure_is_for_us_and_not_for_the_customer(ask, capsys):
    [text] = ask("How?", RuntimeError("the budget is used up"))
    assert "something went wrong" in text.content and "budget" not in text.content
    assert "the budget is used up" in capsys.readouterr().err


# --- starting the page -------------------------------------------------------


@pytest.fixture
def launched(monkeypatch):
    """Collects how the page would be started, instead of starting it."""
    calls = []

    class FakeIndex:
        def search(self, question):
            calls.append("search")

    monkeypatch.setattr(app, "open_index", FakeIndex)
    monkeypatch.setattr(gr.ChatInterface, "launch", lambda _, **options: calls.append(options) or (None, "here", None))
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


def test_without_an_index_it_says_what_to_do(launched, monkeypatch):
    def fail():
        raise IndexNotReady("Run this first.")

    monkeypatch.setattr(app, "open_index", fail)
    with pytest.raises(SystemExit, match="Run this first."):
        app.main([])
    assert launched == []
