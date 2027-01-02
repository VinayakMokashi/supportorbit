"""The loop of the agent: the model asks for tools, we run them, and the model answers. With a fake model and fake tools."""

import json
from datetime import UTC, date, datetime, timedelta
from itertools import pairwise

import pytest

from supportorbit.agent import NOTHING_ARRIVED, NOTHING_SAID, ROUNDS
from supportorbit.briefing import NO_HISTORY
from supportorbit.cache import Cache
from supportorbit.desk import Desk
from supportorbit.emails import GAP, OUR_ADDRESS
from supportorbit.guardrails.handover import in_our_words
from supportorbit.kb.answer import UnusableMessage
from supportorbit.llm import LLM
from supportorbit.mcp_client import ToolCall
from supportorbit.memory import Memory
from supportorbit.prompts import system_prompt
from supportorbit.synthetic import load
from supportorbit.tracing import Traces
from tests.fakes import TICKET, Clock, FakeClient, reply

TODAY = date(2026, 12, 31)
THINKING = {"type": "thinking", "thinking": "Hm.", "signature": "signed"}


class FakeTools:
    descriptions = [{"name": "lookup_order", "description": "Look up an order.", "input_schema": {"type": "object"}}]

    def __init__(self):
        self.calls = []

    def call(self, name, input, customer_id, conversation_id):
        self.calls.append((name, input, customer_id, conversation_id))
        output = TICKET if name == "create_ticket" else {"number": len(self.calls)}
        return ToolCall(name, input, json.dumps(output), failed=name == "broken")


def wants(*names, text=None, stop_reason="tool_use"):
    """The model asks for these tools, and perhaps writes something beside that."""
    written = [{"type": "text", "text": text}] if text else []
    asked = [{"type": "tool_use", "id": f"{name}-id", "name": name, "input": {"for": name}} for name in names]
    return reply(content=[THINKING, *written, *asked], stop_reason=stop_reason)


@pytest.fixture
def talk(fake_model, kb, tmp_path):
    """Start a conversation in which the model says these things. Without an address, it is Tom who writes."""

    def talk(*answers, channel="chat", address="tom"):
        client, tools, memory = FakeClient(*answers), FakeTools(), Memory(tmp_path / "memory.db")
        for customer in load(TODAY).customers:
            memory.add_customer(customer)
        clock = Clock(datetime(2026, 12, 31, 9, tzinfo=UTC))
        app_db = tmp_path / "app.db"
        desk = Desk(kb.in_memory(), LLM(client), tools, memory, Cache(app_db), Traces(app_db), clock)
        return desk.open(channel, address), client.requests, tools.calls

    return talk


def as_data(content):
    return [block if isinstance(block, dict) else block.model_dump(exclude_none=True) for block in content]


def test_a_question_that_needs_no_tool(talk):
    chat, requests, calls = talk(reply("Press **Export** [KB-01]."))
    answer = chat.reply("  How do I export? ")
    [request] = requests
    assert request["system"][0]["text"] == system_prompt(TODAY)
    assert request["tools"] == FakeTools.descriptions and request["tool_choice"] == {"type": "auto"}
    [message] = request["messages"]
    assert message["content"].startswith("Tom Reyes is writing, in the chat. ") and f"{NO_HISTORY}\n\n" in message["content"]
    assert '<article id="KB-01"' in message["content"] and message["content"].endswith("<message>\ncustomer: How do I export?\n</message>")
    assert "cannot look up orders" not in message["content"], "this agent can"
    assert (answer.text, answer.sources, answer.calls) == ("Press **Export** [KB-01].", {"KB-01": "Article 1"}, [])
    assert calls == []


def test_the_model_gets_back_what_the_tool_answered(talk):
    chat, requests, calls = talk(wants("lookup_order"), reply("It is fine."))
    answer = chat.reply("Where is my order?")
    assert calls == [("lookup_order", {"for": "lookup_order"}, "C-101", "V-01")]
    assert [(call.name, call.output) for call in answer.calls] == [("lookup_order", '{"number": 1}')]
    question, asked, result = requests[1]["messages"]
    assert question == requests[0]["messages"][0]
    assert (asked["role"], as_data(asked["content"])) == ("assistant", as_data(wants("lookup_order").content))
    assert result == {
        "role": "user",
        "content": [{"type": "tool_result", "tool_use_id": "lookup_order-id", "content": '{"number": 1}', "is_error": False}],
    }
    assert answer.text == "It is fine."


@pytest.mark.parametrize(
    ("channel", "address", "customer"),
    [("chat", "tom", "C-101"), ("email", "lena.fischer@example.com", "C-104"), ("email", "ann@example.com", "unverified: ann@example.com")],
)
def test_every_call_says_who_is_writing(talk, channel, address, customer):
    chat, _, calls = talk(wants("a", "b"), wants("c"), reply("Done."), channel=channel, address=address)
    chat.reply("Hello?")
    assert [(who, conversation) for *_, who, conversation in calls] == [(customer, chat.record.id)] * 3


def test_the_model_never_sees_the_customer_id(talk):
    chat, requests, _ = talk(wants("lookup_order"), reply("It is fine."))
    chat.reply("Where is my order?")
    assert "C-101" not in str(requests)


def test_several_tools_at_once_and_one_after_the_other(talk):
    chat, requests, calls = talk(wants("a", "broken"), wants("c"), reply("Done."))
    answer = chat.reply("Hello?")
    assert [name for name, *_ in calls] == [call.name for call in answer.calls] == ["a", "broken", "c"]
    both, last = requests[2]["messages"][2], requests[2]["messages"][4]
    assert [(result["tool_use_id"], result["is_error"]) for result in both["content"]] == [("a-id", False), ("broken-id", True)]
    assert [result["tool_use_id"] for result in last["content"]] == ["c-id"]


def test_a_call_belongs_to_the_next_reply_that_arrives(talk):
    """If the model fails after it, one still has to see where the ticket comes from."""
    chat, _, _ = talk(wants("a"), RuntimeError("no internet"), wants("b"), reply("Done."), reply("You are welcome."))
    with pytest.raises(RuntimeError):
        chat.reply("Hello?")
    assert [call.name for call in chat.calls] == ["a"]
    assert [call.name for call in chat.reply("Hello?").calls] == ["a", "b"]
    assert chat.reply("Thanks.").calls == chat.calls == []


def test_what_the_model_writes_beside_a_tool_call_belongs_to_the_reply(talk):
    """It never says it again. So the customer would miss a part, and the model would not know."""
    chat, _, _ = talk(wants("a", text="Press **Export** [KB-01]."), wants("b"), wants("c", text="It works."), reply("Your order is fine."))
    answer = chat.reply("How do I export, and what about my order?")
    assert answer.text == "Press **Export** [KB-01].\n\nIt works.\n\nYour order is fine."
    assert answer.sources == {"KB-01": "Article 1"}


def test_words_beside_a_tool_call_do_not_make_up_for_an_answer_that_was_cut_off(talk):
    chat, _, _ = talk(wants("a", text="Press **Export** [KB-01]."), *[reply("Your order is", stop_reason="max_tokens")] * 2)
    assert chat.reply("How do I export, and what about my order?").text == in_our_words(TICKET)


def test_a_model_that_goes_in_circles_has_to_answer_in_the_end(talk):
    chat, requests, calls = talk(*[wants("a")] * (ROUNDS - 1), reply("Sorry, I could not find out."))
    assert chat.reply("Hello?").text == "Sorry, I could not find out."
    assert [request["tool_choice"]["type"] for request in requests] == ["auto"] * (ROUNDS - 1) + ["none"]
    assert len(calls) == ROUNDS - 1


@pytest.mark.parametrize("stop_reason", ["max_tokens", "refusal"])
def test_half_a_tool_call_never_runs(talk, stop_reason):
    chat, _, calls = talk(*[wants("lookup_order", stop_reason=stop_reason)] * 2)
    assert chat.reply("Hello?").text == in_our_words(TICKET)
    assert [name for name, *_ in calls] == ["create_ticket"], "and that one comes from our code"
    assert "tool_use" not in str(chat.messages), "the half one is not in there"


def test_a_model_that_thinks_for_too_long_tries_again_with_less_effort(talk):
    chat, requests, calls = talk(wants("a"), reply("I", stop_reason="max_tokens"), wants("b"), reply("Yes."), reply("Bye."))
    assert chat.reply("Is it?").text == "Yes."
    assert chat.reply("Thanks.").text == "Bye."
    assert [request["output_config"]["effort"] for request in requests] == ["high", "high", "low", "low", "high"]
    assert requests[2]["messages"] == requests[1]["messages"], "without what it began to write"
    assert [name for name, *_ in calls] == ["a", "b"]


def nothing_said():
    return [reply(content=[THINKING]), reply(" \n"), wants("create_ticket", stop_reason="end_turn")]


@pytest.mark.parametrize("which", range(3), ids=["only thoughts", "only spaces", "a tool it does not wait for"])
def test_a_model_that_ends_without_a_word_is_told_so(talk, which):
    chat, requests, calls = talk(wants("lookup_order"), nothing_said()[which], reply("It is fine."))
    assert chat.reply("Where is my order?").text == "It is fine."
    told = {"role": "user", "content": NOTHING_SAID}
    assert requests[2]["messages"] == [*requests[1]["messages"], told], "without its empty turn"
    assert [name for name, *_ in calls] == ["lookup_order"]
    assert chat.messages[:-1] == requests[2]["messages"]
    assert as_data(chat.messages[-1]["content"]) == [{"type": "text", "text": "It is fine."}]


def test_if_the_model_says_no_more_the_customer_gets_what_it_said_before(talk):
    silence = [nothing_said()[0]] * (ROUNDS - 1)
    words = "I have passed it on as T-1011. They will reply within 2 working days."
    chat, requests, calls = talk(wants("create_ticket", text=words), *silence, reply("Yes."))
    assert chat.reply("The export is broken.").text == words
    assert chat.reply("Really?").text == "Yes."
    assert len(calls) == 1
    assert requests[-1]["messages"][: len(requests[-2]["messages"])] == requests[-2]["messages"]
    assert [message["role"] for message in requests[-1]["messages"]].count("assistant") == 1, "none of its empty turns"


def test_if_the_model_never_says_a_word_a_person_takes_over(talk):
    chat, requests, _ = talk(*[nothing_said()[0]] * ROUNDS)
    answer = chat.reply("Hello?")
    assert (answer.text, answer.handover) == (in_our_words(TICKET), "The agent could not answer")
    assert len(requests) == ROUNDS


# --- more than one message ---------------------------------------------------


def test_the_model_gets_the_whole_conversation_back_unchanged(talk):
    first = reply(content=[THINKING, {"type": "text", "text": "Yes."}])
    chat, requests, _ = talk(wants("a"), first, reply("No."))
    chat.reply("Is it?")
    chat.reply("Are you sure?")
    before, now = requests[1]["messages"], requests[2]["messages"]
    assert now[:3] == before
    assert as_data(now[3]["content"]) == as_data(first.content), "with its thinking"
    assert [message["role"] for message in now] == ["user", "assistant", "user", "assistant", "user"]
    assert now[4]["content"].endswith("<message>\ncustomer: Are you sure?\n</message>")
    assert "Tom Reyes" not in now[4]["content"], "once in a conversation is enough"


def test_a_long_conversation_is_never_cut(talk):
    chat, requests, _ = talk(wants("a"), *[reply("Yes.")] * 6)
    for number in range(6):
        chat.reply(f"Question {number}?")
    for before, now in pairwise(requests):
        assert now["messages"][: len(before["messages"])] == before["messages"]
    assert len(requests[-1]["messages"]) == 13, "six questions, five answers, one tool call and its result"


def test_a_message_that_got_no_answer_reaches_the_model_with_the_next_one(talk):
    chat, requests, _ = talk(*[RuntimeError("no internet")] * 3, reply("Yes."), reply("Bye."))
    for text in ("My export is empty.", "My export is empty.", "Is anybody there?"):
        with pytest.raises(RuntimeError):
            chat.reply(text)
    chat.reply("Did you get that?")
    chat.reply("Thanks.")
    *_, first, second = [request["messages"] for request in requests]
    assert len(first) == 1 and first[0]["content"].startswith("Tom Reyes is writing")
    said = "customer: My export is empty.\ncustomer: Is anybody there?\ncustomer: Did you get that?"
    assert first[0]["content"].endswith(f"<message>\n{said}\n</message>"), "each of them once"
    assert second[-1]["content"].endswith("<message>\ncustomer: Thanks.\n</message>"), "and only until there is an answer"


def test_an_answer_that_came_to_no_end_does_not_end_the_conversation(talk):
    chat, requests, _ = talk(*[reply("I", stop_reason="max_tokens")] * 2, reply("Yes."))
    assert chat.reply("My export is empty.").handover == "The agent could not answer"
    assert chat.reply("Hello?").text == "Yes."
    _, ours, told, last = requests[2]["messages"]
    assert ours["content"] == in_our_words(TICKET), "the model goes by what the customer has read"
    assert "we have opened ticket T-1011 by ourselves" in told["content"]
    assert last["content"].endswith("<message>\ncustomer: Hello?\n</message>")


def test_what_the_customer_wrote_last_counts_even_if_they_wrote_it_before(talk):
    """If we dropped the third message, the customer would want to keep the old logo."""
    chat, requests, _ = talk(*[RuntimeError("no internet")] * 3, reply("Yes."))
    for text in ("I want a new logo.", "No, wait. I want to keep the old one.", "I want a new logo."):
        with pytest.raises(RuntimeError):
            chat.reply(text)
    chat.reply("Did you get that?")
    said = "customer: I want a new logo.\ncustomer: No, wait. I want to keep the old one.\ncustomer: I want a new logo.\ncustomer: Did you get that?"
    assert requests[-1]["messages"][0]["content"].endswith(f"<message>\n{said}\n</message>")


def test_a_lookup_is_not_forgotten_when_the_model_fails_after_it(talk):
    """The customer has seen only an error, and the model has to know that, too."""
    chat, requests, calls = talk(wants("lookup_order", text="Done."), RuntimeError("no internet"), reply("It is fine."), reply("Yes."))
    with pytest.raises(RuntimeError):
        chat.reply("Where is my order?")
    chat.reply("Hello? Where is my order?")
    question, asked, result, told, again = requests[2]["messages"]
    assert "Where is my order?" in question["content"] and again["content"].endswith("<message>\ncustomer: Hello? Where is my order?\n</message>")
    assert result["content"][0]["content"] == '{"number": 1}'
    assert told == {"role": "user", "content": NOTHING_ARRIVED}
    assert len(calls) == 1
    chat.reply("Really?")
    assert str(requests[3]["messages"]).count(NOTHING_ARRIVED) == 1, "the second reply has arrived"


def test_an_article_from_an_earlier_message_still_counts_as_a_source(talk, monkeypatch):
    chat, _, _ = talk(reply("See [KB-01]."), reply("As I said, see [KB-01]."))
    assert chat.reply("How?").sources == {"KB-01": "Article 1"}
    monkeypatch.setattr("supportorbit.kb.index.Index.search", lambda index, text, k: [])
    assert chat.reply("Really?").sources == {"KB-01": "Article 1"}


def test_a_follow_up_is_searched_alone_and_together_with_the_question_before(talk, kb, monkeypatch):
    kb(3, "More.")
    kb(4, "Still more.")
    chat, _, _ = talk(*[reply("Yes.")] * 3)
    hits, searched = chat.index.search("anything", 5), []
    assert len(hits) == 5, "KB-02 comes in two pieces"

    def search(index, text, k):
        searched.append(text)
        return hits[:1] if "\n" not in text else hits

    monkeypatch.setattr("supportorbit.kb.index.Index.search", search)
    assert chat.reply("Can she look?").hits == hits[:1]
    assert chat.reply("Change things as well?").hits == hits[:3], "first what the message finds alone, then two more, and nothing twice"
    chat.reply("And delete?")
    assert searched == [
        "Can she look?",
        "Change things as well?",
        "Can she look?\nChange things as well?",
        "And delete?",
        "Change things as well?\nAnd delete?",
    ]


def test_an_empty_message_costs_nothing(talk):
    chat, requests, _ = talk()
    with pytest.raises(UnusableMessage):
        chat.reply("  ")
    assert requests == []


# --- the date -----------------------------------------------------------------


def test_after_midnight_every_message_says_which_day_it_is_and_the_instructions_stay(talk):
    """If they changed, the API would refuse everything that the model has thought so far."""
    chat, requests, _ = talk(reply("In two days."), reply("Yes."), RuntimeError("no internet"), *[reply("Yes.")] * 3)
    chat.reply("When does it arrive?")
    chat.reply("Really?")
    chat.clock.now += timedelta(hours=20)
    with pytest.raises(RuntimeError):
        chat.reply("And now?")
    for hours in (0, 1, 23):
        chat.clock.now += timedelta(hours=hours)
        chat.reply("And now?")
    assert {request["system"][0]["text"] for request in requests} == {system_prompt(TODAY)}
    first, second, *later = [request["messages"][-1]["content"] for request in requests]
    assert first.startswith("Tom Reyes is writing") and "Today is" not in second
    friday, saturday = "Today is Friday, 1 January 2027.", "Today is Saturday, 2 January 2027."
    above = [message.partition("\n\n")[0].removeprefix("From our app, not from the customer: ") for message in later]
    assert above == [friday, friday, friday, saturday]


def test_a_conversation_that_begins_again_after_midnight_begins_with_the_new_day(talk):
    chat, requests, _ = talk(RuntimeError("no internet"), reply("Hi."))
    with pytest.raises(RuntimeError):
        chat.reply("Hello?")
    chat.clock.now += timedelta(hours=20)
    chat.reply("Hello?")
    assert requests[1]["system"][0]["text"] == system_prompt(TODAY + timedelta(days=1))
    assert "Today is" not in requests[1]["messages"][0]["content"]


# --- emails -------------------------------------------------------------------


def test_the_agent_reads_the_whole_email_and_only_what_is_new_goes_into_the_memory_and_the_search(talk, monkeypatch):
    searched = []
    monkeypatch.setattr("supportorbit.kb.index.Index.search", lambda index, text, k: searched.append(text) or [])
    mail, requests, _ = talk(reply("No."), reply("Yes."), channel="email", address="tom.reyes@example.com")
    quote = f"On 30 Dec 2026 at 10:00, Tallybrindle <{OUR_ADDRESS}> wrote:\n> Your account will be closed."
    mail.reply(f"Is this from you?\n\n{quote}")
    mail.reply(f"Sure?\n\n{quote}")
    for request, question in zip(requests, ("Is this from you?", "Sure?"), strict=True):
        read = request["messages"][-1]["content"].rpartition("<message>\n")[2].removesuffix("\n</message>")
        assert read.replace("&lt;", "<").split("\n") == [f"customer: {line}" for line in [question, *quote.split("\n")]]
    assert [message.text for message in mail.record.messages] == ["Is this from you?", "No.", "Sure?", "Yes."]
    assert searched == ["Is this from you?", "Sure?", "Is this from you?\nSure?"]


@pytest.mark.parametrize(
    "answers, again, second_time",
    [
        ([], "Sure?", ["Is this from you?\n\nSure?"]),
        ([], "Is this from you?", []),  # the same again, so the cache knows what the search would find
        ([wants("lookup_order")], "Sure?", ["Sure?", "Is this from you?\nSure?"]),  # the model has read the first email already
    ],
)
def test_after_an_error_we_search_for_what_is_new_in_both_emails(talk, monkeypatch, answers, again, second_time):
    searched = []
    monkeypatch.setattr("supportorbit.kb.index.Index.search", lambda index, text, k: searched.append(text) or [])
    mail, _, _ = talk(*answers, RuntimeError("no internet"), reply("Yes."), channel="email", address="tom.reyes@example.com")
    quote = f"On 30 Dec 2026 at 10:00, Tallybrindle <{OUR_ADDRESS}> wrote:\n> Your account will be closed."
    with pytest.raises(RuntimeError):
        mail.reply(f"Is this from you?\n\n{quote}")
    mail.reply(f"{again}\n\n{quote}")
    assert searched == ["Is this from you?", *second_time]


def test_the_older_mails_do_not_make_an_email_too_long(talk):
    ours = f"On 30 Dec 2026 at 10:00, Tallybrindle <{OUR_ADDRESS}> wrote:\n" + "> It goes on and on.\n" * 300
    mail, requests, _ = talk(reply("Yes."), channel="email", address="tom.reyes@example.com")
    mail.reply(f"It is still empty.\n\n{ours}\nTom")
    assert requests[0]["messages"][0]["content"].endswith(f"\ncustomer: {GAP.strip()}\ncustomer: Tom\n</message>")
    assert mail.record.messages[0].text == "It is still empty.\n\nTom"


def test_nothing_goes_from_a_chat_message(talk):
    """What stands there, the customer has put in on purpose. If it is too long, they get to know it."""
    chat, requests, _ = talk(reply("Yes."))
    text = f"On 30 Dec 2026 at 10:00, Tallybrindle <{OUR_ADDRESS}> wrote:\n> Try again later\nHow much later?"
    chat.reply(text)
    assert "\ncustomer: > Try again later\n" in requests[0]["messages"][0]["content"]
    assert chat.record.messages[0].text == text
    with pytest.raises(UnusableMessage, match="too long"):
        chat.reply(text + "\n> It goes on and on." * 300)


def test_an_email_has_no_stars_and_a_chat_does(talk):
    for channel, address, text in (("email", "tom.reyes@example.com", "Press Export."), ("chat", "tom", "Press **Export**.")):
        talking, _, _ = talk(reply("Press **Export**."), channel=channel, address=address)
        assert talking.reply("How?").text == text
        assert talking.record.messages[-1].text == text
