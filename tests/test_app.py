"""The chat page: what it shows for a reply, and what it needs before it starts. No browser needed."""

import json
import re
import string
from contextlib import nullcontext
from dataclasses import replace
from datetime import timedelta

import gradio as gr
import pytest

import app
from supportorbit.kb.index import IndexNotReady
from tests.fakes import ORDER, TICKET, note, reply, wants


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


def badges(shown: list[gr.ChatMessage]) -> dict[str, str]:
    """Those of an answer. What stands in each badge -> its kind, which decides the colour."""
    [line] = [message.content.value for message in shown if isinstance(message.content, gr.HTML)]
    return {text: kind for kind, text in re.findall(r'<span class="badge (\w*)">(.+?)</span>', line)}


# --- what a reply looks like ---------------------------------------------------


def test_a_reply_is_the_answer_with_its_sources_and_the_trace(send):
    _, [text, _, sources, trace] = send("How do I export?", reply("Press **Export** [KB-01]."))
    assert (text.content, text.metadata) == (r"Press **Export** \[KB\-01\]\.", {})
    assert (sources.content, sources.metadata) == ("- KB-01: Article 1", {"title": "Sources"})
    assert trace.metadata == {"title": "Agent trace", "log": "no tools, 0 earlier conversations", "status": "done"}
    assert sections(trace) == {
        "Tools that it used": "None.",
        "Earlier conversations that it knew about": "None.",
        "Help articles that it was given": "- KB-02: Article 2\n- KB-01: Article 1 (named in the answer)",
    }


def test_without_sources_there_is_no_box_for_them(send):
    _, [text, _, trace] = send("Is there an app?", reply("I don't know."))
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
        "  - About\\: No \\<rows\\> **Tools that it used** None\\. \\!\\[x\\]\\(https\\:\\/\\/example\\.com\\)\n"
        "  - Tried\\: Cleared the filters\\.\n"
        "  - What happened\\: A person looks into it\\.\n"
        "  - Ticket T\\-1011\\, opened on Thursday\\, 31 December 2026 \\(today\\)\\: we promised a reply from a person within "
        "2 working days\\. That time has not passed yet\\. Nobody can add anything to this ticket\\. Something new for the team "
        "needs another one\\, which names it\\."
    )


def test_the_trace_shows_the_notes_as_the_model_got_to_read_them(send):
    """Also where the newer conversation changes what we know about the older one: here, Tom has heard of the ticket by now."""
    first, _ = send("My export is empty.", wants("create_ticket"), RuntimeError("no internet"), note())
    first.end()
    second, _ = send("Hello?", reply("Your ticket is T-1011."), note())
    second.end()
    talk, [*_, trace] = send("Any news?", reply("Hello."))
    read = re.findall(r"<note [^>]+>\n(.+?)\n</note>", talk.briefing, flags=re.S)
    shown = [line.strip() for line in sections(trace)["Earlier conversations that it knew about"].splitlines() if line.startswith("  - ")]
    assert shown == [f"- {app.as_text(line)}" for notes in read for line in notes.splitlines()]
    assert len(read) == 2 and "does not know about this ticket" not in trace.content
    assert trace.metadata["log"] == "no tools, 2 earlier conversations"


def test_an_answer_for_everybody_was_written_without_the_earlier_conversations(send, desk):
    """So the trace must not say that the agent knew about them."""
    first, _ = send("My export is empty.", reply("Sorry."), note())
    first.end()
    desk.model.signs = [{"general": True}] * 2
    for answers in ([reply("Press **Export** [KB-01].")], []):  # new, and then from the cache
        talk, [_, _, sources, trace] = send("How do I export?", *answers)
        assert talk.earlier and sources.content == "- KB-01: Article 1"
        assert trace.metadata["log"] == "no tools, a general question"
        assert sections(trace)["Earlier conversations that it knew about"] == "None."


def test_a_tool_call_is_in_the_trace_even_if_no_answer_came_after_it(send):
    talk, [text, trace] = send("Where is 48213?", wants("lookup_order", order_id="48213"), RuntimeError("no internet"))
    assert text.content == app.SORRY
    assert trace.metadata == {"title": "Agent trace", "log": "lookup_order, but no answer", "status": "done"}
    assert trace.content.startswith("**Tools that it used**") and '"status": "active"' in trace.content
    _, [text] = send("Hello?", RuntimeError("still no internet"), talk=talk)
    assert text.content == app.SORRY, "for this message, no tool has run"
    _, [_, trace] = send("And 48214?", wants("lookup_order", order_id="48214"), RuntimeError("no internet again"), talk=talk)
    assert trace.metadata["log"] == "lookup_order, but no answer" and '"order_id": "48213"\n  },' not in trace.content
    _, [*_, trace] = send("Hello?", reply("It is active."), talk=talk)
    assert trace.metadata["log"] == "lookup_order, lookup_order, 0 earlier conversations", "the answer is based on both"
    _, [*_, trace] = send("Thanks.", reply("You are welcome."), talk=talk)
    assert sections(trace)["Tools that it used"] == "None."


def test_a_tool_call_without_an_answer_is_in_the_trace_of_a_new_conversation_as_well(send):
    """There, the count starts again, whatever had gone wrong in the one before."""
    first, _ = send("Where is my order?", wants("lookup_order"), RuntimeError("no internet"))
    send("Hello?", reply("Hi."), channel="email", address="tom.reyes@example.com")
    _, [notice, _, trace] = send("And my order?", wants("lookup_order"), RuntimeError("no internet"), talk=first)
    assert (notice.content, trace.metadata["log"]) == (app.NEW, "lookup_order, but no answer")
    _, [notice, _, trace] = send("And mine?", wants("lookup_order"), RuntimeError("no internet"), talk=first, address="priya")
    assert (notice.content, trace.metadata["log"]) == (app.NEW, "lookup_order, but no answer")


def test_the_trace_shows_what_the_model_heard_later_on(send, desk):
    """The notes stay as they were when the conversation began. By now, they can be wrong."""
    title = "What our app told it"
    desk.tools.answers["create_ticket"] = TICKET | {"priority": "urgent", "reply_within": "4 working hours"}
    talk, [*_, trace] = send("My export is empty.", wants("create_ticket"), reply("Your ticket is T-1011."))
    assert title not in sections(trace)
    desk.clock.now += timedelta(hours=20)
    _, [*_, trace] = send("Any news?", reply("No."), talk=talk)
    heard, *_ = desk.model.requests[-1]["messages"][-1]["content"].split("\n\n")
    assert "Today is Friday, 1 January 2027." in heard and heard.endswith("That time has passed.")
    assert sections(trace)[title] == app.as_text(heard)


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


# --- the badges --------------------------------------------------------------


def test_a_badge_says_whether_a_person_takes_over(send, desk):
    desk.model.signs = [{"signs": ["refund", "person"]}, {"signs": ["refund"], "ticket": "T-1011"}, {"ticket": "T-1011"}]
    talk, shown = send("I want my money back, from a real person.", reply("A person decides that."))
    assert badges(shown) == {"Guardrails: escalated · P-12 Billing dispute, P-18 Asks for a person · ticket T-1011": "escalated", "Cache: not cacheable": ""}
    _, shown = send("Oh, come on.", reply("A person has that already."), talk=talk)
    assert badges(shown) == {"Guardrails: already escalated · ticket T-1011": "escalated", "Cache: not cacheable": ""}
    _, shown = send("And when do I pay next?", reply("That stands in your settings."), talk=talk)
    assert badges(shown) == {"Guardrails: clear": "clear", "Cache: not cacheable": ""}, "nobody is needed for this, even if a ticket is about it"


def test_a_ticket_that_stays_with_the_agent_is_no_escalation(send):
    _, shown = send("My clients get every invoice twice.", wants("create_ticket"), reply("Your ticket is T-1011."))
    assert "Guardrails: clear" in badges(shown) and shown[-1].metadata["log"].startswith("create_ticket")


def test_a_badge_says_that_nobody_could_be_told(send, desk):
    """The customer has asked for a person in vain. That must not look as if all was well."""
    desk.model.signs, desk.tools.answers["create_ticket"] = [{"signs": ["legal"]}], {"error": "unavailable"}
    talk, shown = send("I'm calling my lawyer.")
    assert badges(shown)["Guardrails: could not escalate · P-13 Legal risk · no ticket"] == "escalated"
    desk.tools.answers["create_ticket"] = TICKET
    _, shown = send("Hello?", reply("A person takes over."), talk=talk)
    assert "Guardrails: escalated · P-13 Legal risk · ticket T-1011" in badges(shown)


def test_a_badge_says_that_an_answer_did_not_pass_our_check(send, desk):
    talk, shown = send("How do I export?", reply("I have refunded you $24."))
    assert "Guardrails: escalated · The answer of the agent did not pass our check · ticket T-1011" in badges(shown)
    desk.model.signs = [{"ticket": "T-1011"}]
    _, shown = send("What do you mean?", reply("I have refunded you $24."), talk=talk)
    assert "T\\-1011" in shown[0].content and "Guardrails: already escalated · ticket T-1011" in badges(shown)


def test_a_badge_says_whether_the_answer_came_from_the_cache(send, desk):
    desk.model.signs = [{"general": True}] * 2
    _, new = send("How do I export?", reply("Press **Export** [KB-01]."))
    _, kept = send("How do I export?", address="priya")
    assert new[0].content == kept[0].content
    assert badges(new) == {"Guardrails: clear": "clear", "Cache: miss": "miss"}
    assert badges(kept) == {"Guardrails: clear": "clear", "Cache: hit": "hit"}


def test_the_time_goes_from_the_message_to_the_answer_with_everything_in_between(send, desk, monkeypatch):
    create, clock = desk.model.create, [100.0]

    def slow(**request):
        clock[0] += 0.62
        return create(**request)

    monkeypatch.setattr(desk.model, "create", slow)
    monkeypatch.setattr(app, "perf_counter", lambda: clock[0])
    _, [_, shown, _] = send("Hi", reply("Hello."))
    assert shown.content.value.endswith(" <span>Answered in 1.9 s</span></div>"), "the check before, the answer, and the check after it"


def test_in_a_badge_a_sign_is_only_a_sign_as_well(desk):
    """Only words of ours get in there. This is the second lock."""
    talk = desk.open("chat", "tom")
    desk.says(reply("Hello."))
    shown = app.badges(replace(talk.reply("Hi"), handover="<img src=x>", ticket="a & b"), talk, 1)
    assert "&lt;img src=x&gt; · ticket a &amp; b</span>" in shown.content.value


# --- whose conversation is it? ------------------------------------------------


@pytest.mark.parametrize(
    ("channel", "address", "customer"),
    [("chat", "priya", "C-102"), ("email", "tom.reyes@example.com", "C-101"), ("email", "ann@example.com", "unverified: ann@example.com")],
)
def test_nobody_goes_on_in_the_conversation_of_somebody_else_or_in_another_channel(send, channel, address, customer):
    """Whatever the page did: between a click and the lock, there is a moment in which one can change who is writing."""
    first, _ = send("How do I export?", reply("Press Export."))
    second, [notice, text, *_] = send("Hi", reply("Hello."), talk=first, channel=channel, address=address)
    assert (notice.content, text.content) == (app.NEW, r"Hello\.")
    assert (second.channel, second.customer_id) == (channel, customer) and second.record.id != first.record.id
    assert [message.text for message in first.record.messages] == ["How do I export?", "Press Export."]


def test_a_conversation_goes_on_for_as_long_as_the_same_customer_writes(send):
    first, _ = send("How?", reply("Like this"), channel="email", address="ann@example.com")
    second, [text, *_] = send("And then?", reply("Like that"), talk=first, channel="email", address=" ann@example.com ")
    assert second is first and text.content == "Like that"


def test_a_conversation_that_ended_elsewhere_goes_on_as_a_new_one_and_the_page_says_so(send):
    first, _ = send("How?", reply("Like this"))
    send("Hello?", reply("Hi."), channel="email", address="tom.reyes@example.com")
    second, [notice, text] = send("And then?", RuntimeError("no internet"), talk=first)
    assert (notice.content, text.content) == (app.NEW, app.SORRY) and second.record.id != first.record.id
    again, [text, _, trace] = send("And then?", reply("Like that"), talk=second)
    assert again is second and text.content == "Like that", "saying it once is enough"
    assert r"customer\: How\?" in sections(trace)["Earlier conversations that it knew about"]


def test_after_a_refusal_the_next_message_begins_a_new_conversation(send):
    """As long as the model gets to read the words that it refused, it refuses everything else, too."""
    first, [text, _, trace] = send("Something terrible", reply(stop_reason="refusal"))
    assert r"T\-1011" in text.content and trace.metadata["log"] == "create_ticket, 0 earlier conversations"
    second, [notice, text, *_] = send("How do I export?", reply("Like this"), talk=first)
    assert (notice.content, text.content) == (app.NEW, "Like this") and second.record.id != first.record.id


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
    again, [text, *_] = send("How?", reply("Like this"), talk=talk)
    assert text.content == "Like this" and again is talk, "the next try goes on in the same conversation"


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


def test_whoever_starts_the_page_sees_our_log(launched, monkeypatch):
    monkeypatch.setattr(app, "show_log", lambda: launched.append("log"))
    app.main([])
    assert launched[0] == "log"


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
