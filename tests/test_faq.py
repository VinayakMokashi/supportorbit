"""The short way: a general question gets the same answer for everybody, and nothing else ever does."""

import json
import shutil
import sqlite3
from dataclasses import replace
from datetime import timedelta

import pytest

from supportorbit.config import ROOT
from supportorbit.emails import OUR_ADDRESS
from supportorbit.faq import CODE, FOR_EVERYBODY, code_in
from supportorbit.guardrails.handover import in_our_words
from supportorbit.prompts import system_prompt
from tests.fakes import START, TICKET, note, reply, wants

QUESTION = "How do I export my data to CSV?"
ANSWER = "Open **Reports** [KB-01]."
GENERAL = {"general": True}
TOMS_ADDRESS = "tom.reyes@example.com"
PACKAGE = ROOT / "src" / "supportorbit"


@pytest.fixture
def searched(monkeypatch):
    """Every text that we really search for."""
    from supportorbit.kb.index import Index

    texts, search = [], Index.search
    monkeypatch.setattr(Index, "search", lambda index, text, k: texts.append(text) or search(index, text, k))
    return texts


@pytest.fixture
def kept(tmp_path):
    """Every answer that is in the cache."""

    def kept():
        db = sqlite3.connect(tmp_path / "cache.db")
        found = [json.loads(value) for [value] in db.execute("SELECT value FROM cache WHERE kind = 'answer'")]
        db.close()
        return found

    return kept


def ask(desk, *signs, by="tom", text=QUESTION, talk=None):
    """Somebody writes this, and the input check finds these signs in it."""
    desk.model.signs += signs
    talk = talk or desk.open("email" if "@" in by else "chat", by)
    return talk.reply(text), talk


# --- the same question again --------------------------------------------------


def test_the_second_one_who_asks_gets_the_answer_of_the_first(desk, searched, kept, caplog):
    caplog.set_level("INFO", "supportorbit")
    desk.says(reply(ANSWER))
    first, _ = ask(desk, GENERAL, by="tom")
    assert (first.text, first.cache, first.calls, kept()) == (ANSWER, "miss", [], [ANSWER])

    second, talk = ask(desk, GENERAL, by="priya", text="how do I export  my data to csv")
    assert (second.text, second.cache, second.sources, second.hits) == (ANSWER, "hit", first.sources, first.hits)
    assert (len(searched), len(desk.model.requests)) == (1, 1), "nothing was searched, and nothing was written"
    assert caplog.messages == [
        "V-01, message 1: search cache miss.",
        "V-01, message 1: answer cache miss.",
        "V-02, message 1: search cache hit.",
        "V-02, message 1: answer cache hit.",
    ]
    assert [message.text for message in talk.record.messages] == ["how do I export  my data to csv", ANSWER], "this conversation is on record as usual"


def test_both_checks_look_at_it_every_time(desk):
    desk.says(reply(ANSWER))
    for _ in range(3):
        ask(desk, GENERAL)
    assert len(desk.model.requests) == 1
    asked = [request["messages"][0]["content"] for request in desk.model.checks]
    assert [text.endswith(f"<reply>\n{ANSWER}\n</reply>") for text in asked] == [False, True] * 3


def test_the_model_does_not_get_to_know_who_is_asking(desk):
    """So nothing about Tom can be in the answer, whatever the model does."""
    desk.says(wants("create_ticket"), reply("Your ticket is T-1011."), note())
    _, chat = ask(desk, by="tom", text="My export is empty.")
    chat.end()
    desk.says(reply(ANSWER))
    _, mail = ask(desk, GENERAL, by=TOMS_ADDRESS)
    assert "header row" in mail.briefing and "T-1011" in mail.briefing
    request = desk.model.requests[-1]
    [message] = request["messages"]
    assert message["content"].startswith(f"{FOR_EVERYBODY}\n\n") and message["content"].endswith(f"<message>\ncustomer: {QUESTION}\n</message>")
    assert not [word for word in ("Tom", "header row", "T-1011", "by email") if word in str(request)]
    assert "tools" not in request and request["system"][0]["text"] == system_prompt(START.date())


def test_what_comes_next_knows_the_question_and_the_answer(desk, searched):
    desk.says(reply(ANSWER), reply("Yes, choose **Clients** there."))
    _, talk = ask(desk, GENERAL)
    after, _ = ask(desk, text="And only my clients?", talk=talk)
    first, answer, last = desk.model.requests[-1]["messages"]
    assert first["content"].startswith("Tom Reyes is writing") and QUESTION in first["content"]
    assert answer == {"role": "assistant", "content": [{"type": "text", "text": ANSWER}]}
    assert last["content"].endswith("<message>\ncustomer: And only my clients?\n</message>")
    assert after.cache == "" and searched == [QUESTION, "And only my clients?", f"{QUESTION}\nAnd only my clients?"]


def test_the_same_question_again_in_the_same_conversation_is_a_hit_as_well(desk):
    desk.says(reply(ANSWER))
    _, talk = ask(desk, GENERAL)
    again, _ = ask(desk, GENERAL, talk=talk, text=QUESTION.upper())
    assert (again.text, again.cache) == (ANSWER, "hit")


@pytest.mark.parametrize("first", ["There are nine of us.", "What does the Team plan cost?"])
def test_any_other_question_goes_to_the_agent_who_knows_what_was_said_before(desk, kept, first):
    """It can matter, even if the question makes sense by itself and the model takes all of it for general."""
    desk.says(reply("Good to know."), reply("With Team, which is for up to ten."))
    _, talk = ask(desk, GENERAL, text=first)
    answer, _ = ask(desk, GENERAL, text="Which plan is the right one?", talk=talk)
    assert (answer.text, answer.cache, kept()) == ("With Team, which is for up to ten.", "", ["Good to know."])
    assert first in str(desk.model.requests[-1]["messages"])


def test_two_messages_that_are_answered_together_are_one_question(desk):
    """Tom's first message got no answer because of an error. It matters for the second one, and nobody else may read about it."""
    which = "Which plan is the right one?"
    desk.says(reply("That depends."), RuntimeError("no internet"), reply("With twelve people, take Team."))
    ask(desk, GENERAL, by="priya", text=which)
    talk = desk.open("chat", "tom")
    with pytest.raises(RuntimeError):
        ask(desk, {}, talk=talk, text="There are twelve of us.")
    assert ask(desk, GENERAL, talk=talk, text=which)[0].text == "With twelve people, take Team."
    assert ask(desk, GENERAL, by="lena", text=which)[0].text == "That depends."


def test_the_search_does_not_look_at_the_conversation_before(desk, searched):
    """Otherwise, what Tom asked yesterday would decide which articles everybody's answer is made of."""
    desk.says(reply("Sorry."), note(), reply(ANSWER))
    _, chat = ask(desk, text="My export is empty.")
    chat.end()
    ask(desk, GENERAL, by=TOMS_ADDRESS)
    assert searched == ["My export is empty.", QUESTION]


def test_an_email_gets_the_same_answer_without_the_stars(desk, kept):
    desk.says(reply(ANSWER))
    assert [ask(desk, GENERAL, by=by)[0].text for by in (TOMS_ADDRESS, "priya", "ann@example.com")] == ["Open Reports [KB-01].", ANSWER, "Open Reports [KB-01]."]
    assert kept() == [ANSWER]


# --- when it is too old -------------------------------------------------------


def test_the_next_day_begins_without_any_answers(desk):
    """The model knows the date, so an answer can depend on it."""
    desk.says(reply("Today."), reply("Tomorrow."))
    desk.clock.now = START.replace(hour=23, minute=59)
    assert ask(desk, GENERAL)[0].text == "Today."
    desk.clock.now += timedelta(minutes=2)
    after, _ = ask(desk, GENERAL, by="priya")
    assert (after.text, after.cache) == ("Tomorrow.", "miss")
    assert "Today is Friday, 1 January 2027." in desk.model.requests[-1]["system"][0]["text"]


def test_a_new_article_makes_the_old_answers_invalid(desk, kb, kept):
    desk.says(reply("Old."), reply("New."))
    ask(desk, GENERAL)
    kb(1, "Another text.")
    renewed = replace(desk, index=kb.in_memory())
    after, _ = ask(renewed, GENERAL)
    assert (after.text, after.cache, kept()) == ("New.", "miss", ["New."])


def test_so_does_any_change_in_our_code(desk, monkeypatch, searched):
    desk.says(reply("Old."), reply("New."))
    ask(desk, GENERAL)
    monkeypatch.setattr("supportorbit.faq.CODE", "something else")
    assert ask(desk, GENERAL)[0].text == "New."
    assert searched == [QUESTION, QUESTION], "what the search has found is too old as well"


@pytest.mark.parametrize("file", ["config.py", "faq.py", "kb/answer.py", "kb/index.py", "prompts/system_prompt.md"])
def test_every_file_of_ours_counts(tmp_path, file):
    """The model and its settings, what stands above the articles, the search, and our instructions."""
    copy = shutil.copytree(PACKAGE, tmp_path / "copy", ignore=shutil.ignore_patterns("__pycache__"))
    assert code_in(copy) == CODE
    with (copy / file).open("a", encoding="utf-8") as changed:
        changed.write("# new")
    assert code_in(copy) != CODE


def test_so_does_a_new_system_prompt(desk, monkeypatch):
    desk.says(reply("Old."), reply("New."))
    ask(desk, GENERAL)
    monkeypatch.setattr("supportorbit.faq.system_prompt", lambda today: f"Be short. Today is {today}.")
    assert ask(desk, GENERAL)[0].text == "New."


# --- what never gets in there -------------------------------------------------


@pytest.mark.parametrize(
    ("signs", "text"),
    [
        pytest.param({}, "Following up on my chat.", id="the model says no"),
        pytest.param(GENERAL, "What's the status of my order #48213?", id="an order number"),
        pytest.param(GENERAL, "Where is 48 213?", id="an order number with a space"),
        pytest.param(GENERAL, "What about t-1010?", id="a ticket number"),
        pytest.param(GENERAL | {"ticket": "T-1010"}, QUESTION, id="there is a ticket about it"),
        pytest.param(GENERAL | {"signs": ["dislikes"]}, QUESTION, id="annoyed"),
        pytest.param(GENERAL | {"signs": ["news"]}, QUESTION, id="asks for news"),
    ],
)
def test_a_message_that_is_only_about_this_customer_goes_to_the_agent_each_time(desk, kept, signs, text):
    """Even if the model takes it for a general question."""
    desk.says(reply("First."), reply("Second."))
    for answer in ("First.", "Second."):
        after, _ = ask(desk, signs, text=text)
        assert (after.text, after.cache) == (answer, "")
        assert desk.model.requests[-1]["messages"][0]["content"].startswith("Tom Reyes is writing")
    assert kept() == []


def test_an_order_is_looked_up_again_each_time(desk, kept):
    desk.says(*[wants("lookup_order"), reply("It is active.")] * 2)
    for _ in range(2):
        answer, _ = ask(desk, GENERAL, text="What's the status of my order #48213?")
        assert [call.name for call in answer.calls] == ["lookup_order"] and answer.cache == ""
    assert kept() == []


def test_a_handover_never_gets_in_there(desk, kept):
    desk.says(reply("A person will reply within 1 working day."))
    answer, _ = ask(desk, GENERAL | {"signs": ["payment"]}, text="Why was I charged twice?")
    assert answer.ticket == "T-1011" and (answer.cache, kept()) == ("", [])


def test_a_person_who_is_still_owed_an_answer_comes_first(desk, kept):
    """The ticket system was away. So the next message opens the ticket, even if it is a general question."""
    desk.tools.answers["create_ticket"] = {"error": "unavailable"}
    _, talk = ask(desk, {"signs": ["payment"]})
    desk.tools.answers["create_ticket"] = TICKET
    desk.says(reply("Your ticket is T-1011."))
    answer, _ = ask(desk, GENERAL, talk=talk)
    assert answer.ticket == "T-1011" and (answer.cache, kept()) == ("", [])
    assert "T-1011" in str(desk.model.requests[-1]["messages"]), "the agent has written it, because it knows about the ticket"


def test_if_our_app_has_news_for_the_model_the_agent_answers(desk, kept):
    """A promised time has passed, say. Somebody who knows this customer has to write."""
    desk.says(wants("create_ticket"), reply("Your ticket is T-1011."), reply("Open Reports."))
    _, talk = ask(desk)
    desk.clock.now += timedelta(hours=20)
    answer, _ = ask(desk, GENERAL, talk=talk)
    assert answer.news and (answer.cache, kept()) == ("", [])


def test_if_a_tool_has_run_for_a_message_without_an_answer_the_agent_answers(desk, kept):
    desk.says(wants("lookup_order"), RuntimeError("no internet"), reply("It is active."))
    talk = desk.open("chat", "tom")
    with pytest.raises(RuntimeError):
        ask(desk, talk=talk)
    answer, _ = ask(desk, GENERAL, talk=talk)
    assert [call.name for call in answer.calls] == ["lookup_order"] and (answer.cache, kept()) == ("", [])


@pytest.mark.parametrize(
    "older",
    [
        pytest.param(f"On 30 Dec 2026 at 10:00, Tallybrindle <{OUR_ADDRESS}> wrote:\n> Open Reports.", id="Gmail"),
        pytest.param(f"From: Tallybrindle <{OUR_ADDRESS}>\nSent: Wednesday, 30 December 2026 10:00\n\nOpen Reports.", id="Outlook"),
        pytest.param("Von: Ana Ruiz <ana@example.org>\nAn: Tom\n\nTry Reports.", id="from somebody else"),
    ],
)
def test_an_email_with_an_older_one_in_it_goes_to_the_agent(desk, kept, older):
    desk.says(reply("Yes."))
    answer, _ = ask(desk, GENERAL, by=TOMS_ADDRESS, text=f"How do I do that?\n\n{older}")
    assert (answer.cache, kept()) == ("", [])


# --- when something is wrong with it ------------------------------------------


def test_an_answer_that_does_not_pass_our_check_is_not_kept(desk, kept):
    desk.says(reply("Good news: I have refunded you $200."), reply(ANSWER))
    answer, _ = ask(desk, GENERAL)
    assert (answer.text, answer.ticket, answer.cache, kept()) == (in_our_words(TICKET), "T-1011", "", [])
    after, _ = ask(desk, GENERAL, by="priya")
    assert (after.text, after.cache) == (ANSWER, "miss"), "the next one starts from the beginning"


def test_an_answer_that_promises_a_person_is_not_kept(desk, kept):
    """It belongs to a ticket, and that is only for this customer."""
    desk.says(reply("I don't know that. I'm passing this on to our team."))
    answer, _ = ask(desk, GENERAL)
    assert answer.ticket == "T-1011" and "T-1011" in answer.text
    assert (answer.cache, kept()) == ("", [])


def test_an_offer_to_pass_it_on_can_be_kept(desk, kept):
    offer = "Our help articles don't say. I can pass this on to our team, if you like."
    desk.says(reply(offer))
    assert [ask(desk, GENERAL)[0].cache for _ in range(2)] == ["miss", "hit"] and kept() == [offer]


def test_a_kept_answer_that_does_not_pass_any_more_goes_out_of_the_cache(desk, kept):
    mistake = [{"passage": "Reports", "kind": "money", "why": "", "wrong": True}]
    desk.says(reply(ANSWER))
    ask(desk, GENERAL)
    desk.model.mistakes = [mistake, mistake]  # the quick look and the longer one
    answer, _ = ask(desk, GENERAL, by="priya")
    assert (answer.text, answer.cache, kept()) == (in_our_words(TICKET), "", [])


@pytest.mark.parametrize("stop_reason", ["refusal", "max_tokens", "tool_use"])
def test_if_the_model_does_not_finish_the_agent_takes_over(desk, kept, stop_reason, caplog):
    desk.says(reply("I", stop_reason=stop_reason), reply("Hello Tom."))
    answer, _ = ask(desk, GENERAL)
    assert (answer.text, answer.cache, kept()) == ("Hello Tom.", "", [])
    assert "V-01, message 1: this question goes to the agent after all." in caplog.text


def test_without_internet_the_customer_can_send_it_again(desk, kept):
    talk = desk.open("chat", "tom")
    desk.says(RuntimeError("no internet"), reply(ANSWER))
    with pytest.raises(RuntimeError, match="no internet"):
        ask(desk, GENERAL, talk=talk)
    answer, _ = ask(desk, GENERAL, talk=talk)
    assert (answer.text, answer.cache, kept()) == (ANSWER, "miss", [ANSWER])
    assert len(talk.messages) == 2, "the model reads the question once"


def test_a_cache_that_does_not_work_only_costs_time(desk, tmp_path):
    (tmp_path / "broken.db").write_text("This is no database. " * 100, encoding="utf-8")
    from supportorbit.cache import Cache

    broken = replace(desk, cache=Cache(tmp_path / "broken.db"))
    desk.says(reply("First."), reply("Second."))
    assert [(answer.text, answer.cache) for answer in (ask(broken, GENERAL)[0] for _ in range(2))] == [("First.", "miss"), ("Second.", "miss")]
