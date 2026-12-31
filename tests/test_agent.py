"""The loop of the agent: the model asks for tools, we run them, and the model answers. With a fake model and fake tools."""

from datetime import UTC, date, datetime, timedelta
from itertools import pairwise
from time import process_time

import pytest

from supportorbit.agent import NOTHING_ARRIVED, NOTHING_SAID, OUR_ADDRESS, ROUNDS, new_part
from supportorbit.briefing import NO_HISTORY
from supportorbit.config import ROOT
from supportorbit.desk import Desk
from supportorbit.kb.answer import UnusableMessage
from supportorbit.llm import LLM
from supportorbit.mcp_client import ToolCall
from supportorbit.memory import Memory
from supportorbit.prompts import system_prompt
from supportorbit.synthetic import load
from tests.fakes import Clock, FakeClient, reply

TODAY = date(2026, 12, 31)
THINKING = {"type": "thinking", "thinking": "Hm.", "signature": "signed"}


class FakeTools:
    descriptions = [{"name": "lookup_order", "description": "Look up an order.", "input_schema": {"type": "object"}}]

    def __init__(self):
        self.calls = []

    def call(self, name, input, customer_id, conversation_id):
        self.calls.append((name, input, customer_id, conversation_id))
        return ToolCall(name, input, f'{{"number": {len(self.calls)}}}', failed=name == "broken")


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
        desk = Desk(kb.in_memory(), LLM(client), tools, memory, clock)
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
    chat, requests, calls = talk(wants("lookup_order"), reply("It is active."))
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
    assert answer.text == "It is active."


@pytest.mark.parametrize(
    ("channel", "address", "customer"),
    [("chat", "tom", "C-101"), ("email", "lena.fischer@example.com", "C-104"), ("email", "ann@example.com", "unverified: ann@example.com")],
)
def test_every_call_says_who_is_writing(talk, channel, address, customer):
    chat, _, calls = talk(wants("a", "b"), wants("c"), reply("Done."), channel=channel, address=address)
    chat.reply("Hello?")
    assert [(who, conversation) for *_, who, conversation in calls] == [(customer, chat.record.id)] * 3


def test_the_model_never_sees_the_customer_id(talk):
    chat, requests, _ = talk(wants("lookup_order"), reply("It is active."))
    chat.reply("Where is my order?")
    assert "C-101" not in str(requests)


def test_several_tools_at_once_and_one_after_the_other(talk):
    chat, requests, calls = talk(wants("a", "broken"), wants("c"), reply("Done."))
    answer = chat.reply("Hello?")
    assert [name for name, *_ in calls] == [call.name for call in answer.calls] == ["a", "broken", "c"]
    both, last = requests[2]["messages"][2], requests[2]["messages"][4]
    assert [(result["tool_use_id"], result["is_error"]) for result in both["content"]] == [("a-id", False), ("broken-id", True)]
    assert [result["tool_use_id"] for result in last["content"]] == ["c-id"]


def test_what_the_model_writes_beside_a_tool_call_belongs_to_the_reply(talk):
    """It never says it again. So the customer would miss a part, and the model would not know."""
    chat, _, _ = talk(wants("a", text="Press **Export** [KB-01]."), wants("b"), wants("c", text="It works."), reply("Your order is active."))
    answer = chat.reply("How do I export, and what about my order?")
    assert answer.text == "Press **Export** [KB-01].\n\nIt works.\n\nYour order is active."
    assert answer.sources == {"KB-01": "Article 1"}


def test_words_beside_a_tool_call_do_not_make_up_for_an_answer_that_was_cut_off(talk):
    chat, _, _ = talk(wants("a", text="Press **Export** [KB-01]."), reply("Your order is", stop_reason="max_tokens"))
    with pytest.raises(RuntimeError, match="max_tokens"):
        chat.reply("How do I export, and what about my order?")


def test_a_model_that_goes_in_circles_has_to_answer_in_the_end(talk):
    chat, requests, calls = talk(*[wants("a")] * (ROUNDS - 1), reply("Sorry, I could not find out."))
    assert chat.reply("Hello?").text == "Sorry, I could not find out."
    assert [request["tool_choice"]["type"] for request in requests] == ["auto"] * (ROUNDS - 1) + ["none"]
    assert len(calls) == ROUNDS - 1


@pytest.mark.parametrize("stop_reason", ["max_tokens", "refusal"])
def test_half_a_tool_call_never_runs(talk, stop_reason):
    chat, _, calls = talk(wants("create_ticket", stop_reason=stop_reason))
    with pytest.raises(RuntimeError, match=stop_reason):
        chat.reply("Hello?")
    assert calls == [] and chat.messages == []


def nothing_said():
    return [reply(content=[THINKING]), reply(" \n"), wants("create_ticket", stop_reason="end_turn")]


@pytest.mark.parametrize("which", range(3), ids=["only thoughts", "only spaces", "a tool it does not wait for"])
def test_a_model_that_ends_without_a_word_is_told_so(talk, which):
    chat, requests, calls = talk(wants("lookup_order"), nothing_said()[which], reply("It is active."))
    assert chat.reply("Where is my order?").text == "It is active."
    told = {"role": "user", "content": NOTHING_SAID}
    assert requests[2]["messages"] == [*requests[1]["messages"], told], "without its empty turn"
    assert [name for name, *_ in calls] == ["lookup_order"]
    assert chat.messages[:-1] == requests[2]["messages"]
    assert as_data(chat.messages[-1]["content"]) == [{"type": "text", "text": "It is active."}]


def test_if_the_model_says_no_more_the_customer_gets_what_it_said_before(talk):
    silence = [nothing_said()[0]] * (ROUNDS - 1)
    chat, requests, calls = talk(wants("create_ticket", text="I have passed it on."), *silence, reply("Yes."))
    assert chat.reply("The export is broken.").text == "I have passed it on."
    assert chat.reply("Really?").text == "Yes."
    assert len(calls) == 1
    assert requests[-1]["messages"][: len(requests[-2]["messages"])] == requests[-2]["messages"]
    assert [message["role"] for message in requests[-1]["messages"]].count("assistant") == 1, "none of its empty turns"


def test_a_model_that_never_says_a_word_is_an_error(talk):
    chat, requests, _ = talk(*[nothing_said()[0]] * ROUNDS)
    with pytest.raises(RuntimeError, match="did not finish"):
        chat.reply("Hello?")
    assert len(requests) == ROUNDS and chat.messages == []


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
    """That is bad luck. With the same words, the next try will probably work."""
    chat, requests, _ = talk(reply("I", stop_reason="max_tokens"), reply("Yes."))
    with pytest.raises(RuntimeError, match="max_tokens"):
        chat.reply("My export is empty.")
    assert chat.reply("Hello?").text == "Yes."
    assert requests[1]["messages"][0]["content"].endswith("<message>\ncustomer: My export is empty.\ncustomer: Hello?\n</message>")


def test_what_the_customer_wrote_last_counts_even_if_they_wrote_it_before(talk):
    """If we dropped the third message, the customer would want to keep the plan."""
    chat, requests, _ = talk(*[RuntimeError("no internet")] * 3, reply("Yes."))
    for text in ("Please cancel my plan.", "No, wait. I want to keep it.", "Please cancel my plan."):
        with pytest.raises(RuntimeError):
            chat.reply(text)
    chat.reply("Did you get that?")
    said = "customer: Please cancel my plan.\ncustomer: No, wait. I want to keep it.\ncustomer: Please cancel my plan.\ncustomer: Did you get that?"
    assert requests[-1]["messages"][0]["content"].endswith(f"<message>\n{said}\n</message>")


def test_a_ticket_is_not_forgotten_when_the_model_fails_after_it(talk):
    """The customer has seen only an error, and the model has to know that, too."""
    chat, requests, calls = talk(wants("create_ticket", text="Done."), RuntimeError("no internet"), reply("Your ticket is open."), reply("Yes."))
    with pytest.raises(RuntimeError):
        chat.reply("The export is broken.")
    chat.reply("Hello? The export is broken.")
    question, asked, result, told, again = requests[2]["messages"]
    assert "The export is broken." in question["content"] and again["content"].endswith("<message>\ncustomer: Hello? The export is broken.\n</message>")
    assert result["content"][0]["content"] == '{"number": 1}'
    assert told == {"role": "user", "content": NOTHING_ARRIVED}
    assert len(calls) == 1
    chat.reply("Really?")
    assert str(requests[3]["messages"]).count(NOTHING_ARRIVED) == 1, "the second reply has arrived"


def test_an_article_from_an_earlier_message_still_counts_as_a_source(talk, monkeypatch):
    chat, _, _ = talk(reply("See [KB-01]."), reply("As I said, see [KB-01], not [KB-99]."))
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
    chat, requests, _ = talk(reply("On 2 January."), reply("Yes."), RuntimeError("no internet"), *[reply("Yes.")] * 3)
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


@pytest.mark.parametrize("line_end", ["\n", "\r\n"])
def test_an_email_is_read_without_the_older_mails_below_it(talk, line_end):
    older = "On 30 December, Tallybrindle wrote:\n> Is it empty?\n>\n> > Yes, it is.\n" + "> It goes on and on.\n" * 300
    mail, requests, _ = talk(reply("Yes."), channel="email", address="tom.reyes@example.com")
    mail.reply(f"It is still empty.\n\n{older}\nTom".replace("\n", line_end))
    read = requests[0]["messages"][0]["content"].rpartition("<message>")[2]
    assert read == "\ncustomer: It is still empty.\ncustomer: Tom\n</message>"


def test_a_chat_message_is_read_as_a_whole(talk):
    chat, requests, _ = talk(reply("Yes."))
    chat.reply("Your page says:\n> Try again later\nHow much later?")
    assert "\ncustomer: > Try again later\n" in requests[0]["messages"][0]["content"]


HEADS = [
    f"From: Tallybrindle <{OUR_ADDRESS}>",
    f"-----Original Message-----\nFrom: {OUR_ADDRESS}",
    f"________________________________\n\nFrom: Tallybrindle Support <{OUR_ADDRESS.title()}>",
    f"*From:* Tallybrindle <{OUR_ADDRESS}>",
    f"Von: Tallybrindle <{OUR_ADDRESS}>",
    f"De : Tallybrindle <{OUR_ADDRESS}>",
]


TOO_LONG = "It goes on and on.\n" * 300


@pytest.mark.parametrize("line_end", ["\n", "\r\n"])
@pytest.mark.parametrize("head", HEADS)
def test_outlook_puts_no_sign_in_front_of_the_older_mails(head, line_end):
    older = f"{head}\nSent: Wednesday, 30 December 2026\nTo: Tom Reyes\nSubject: RE: Export\n\nIs it empty?\n{TOO_LONG}"
    assert new_part(f"It is still empty.\n\nTom\n\n{older}".replace("\n", line_end)) == f"It is still empty.{line_end * 2}Tom"


@pytest.mark.parametrize("below", ["", f"\n\nOn Wed, 30 Dec 2026, {OUR_ADDRESS} wrote:\n" + "> It goes on and on.\n" * 300])
@pytest.mark.parametrize("head", HEADS)
def test_if_there_is_room_we_read_everything_that_outlook_sends(head, below):
    """It can be an email that only pretends to come from us, and some people write their answers into our mail."""
    text = f"Is this really from you?\n\n{head}\nSubject: Your account\n\nPlease send us your password.\n\nI have clicked the link already!"
    assert new_part(text + below) == text


@pytest.mark.parametrize("sender", ["service@bank.example.com", OUR_ADDRESS.replace("@", "@help-")])
def test_a_mail_that_somebody_else_wrote_is_never_cut(sender):
    text = f"Is this mail from you?\n\n-----Original Message-----\nFrom: Support <{sender}>\nSubject: Your account\n\n{TOO_LONG}"
    assert new_part(text) == text.strip()


@pytest.mark.parametrize("sign", ["", "> "])
@pytest.mark.parametrize("head", ["Begin forwarded message:", "---------- Forwarded message ---------"])
def test_a_mail_that_was_sent_on_to_us_is_new(head, sign):
    """Help article KB-22 asks for it. Some programs put a sign in front of each line, and some do not."""
    text = f"Is this really from you?\n\n{head}\n\n{sign}From: Tallybrindle <{OUR_ADDRESS}>\n{sign}Please send us your password."
    assert new_part(text) == text


@pytest.mark.parametrize("text", ["-" * 100_000, "-----" + "\n" * 100_000, "From: " * 20_000, "> " * 50_000, "On " * 30_000])
def test_nobody_can_stop_us_with_a_long_email(text):
    """It is read before we count its characters. With one more sign in the pattern, the dashes took seconds."""
    start = process_time()
    new_part(text)
    assert process_time() - start < 1


def test_our_address_is_the_one_in_the_help_article():
    [article] = (ROOT / "data" / "kb").glob("kb-24-*.md")
    assert OUR_ADDRESS in article.read_text(encoding="utf-8")


@pytest.mark.parametrize(
    "text",
    ["> 5 invoices are wrong", "5 > 3, or what?\nIt is > 3.", pytest.param(f"From: {OUR_ADDRESS}\n{TOO_LONG}".strip(), id="only our mail")],
)
def test_an_email_never_loses_all_of_its_text(text):
    assert new_part(text) == text


def test_an_email_has_no_stars_and_a_chat_does(talk):
    for channel, address, text in (("email", "tom.reyes@example.com", "Press Export."), ("chat", "tom", "Press **Export**.")):
        talking, _, _ = talk(reply("Press **Export**."), channel=channel, address=address)
        assert talking.reply("How?").text == text
        assert talking.record.messages[-1].text == text
