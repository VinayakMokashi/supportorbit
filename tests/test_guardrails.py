"""The guardrails at work: a message comes in, a person takes over or not, and no reply gets out unchecked."""

import ast
import json
import logging
from datetime import timedelta

import pytest

from supportorbit.agent import NOT_SENT, NOTICED, PROMISED, ROUNDS
from supportorbit.cache import same
from supportorbit.config import ROOT
from supportorbit.emails import OUR_ADDRESS
from supportorbit.faq import made_with
from supportorbit.guardrails.handover import HOURS, NO_TICKET, in_our_words, opened_afterwards
from supportorbit.memory import Ticket
from supportorbit.tools import LONGEST_SUMMARY
from tests.fakes import START, TICKET, note, reply, wants

BAD = "Good news: I have refunded you $200."
HIGH = {"ticket_id": "T-1011", "priority": "high", "reply_within": "1 working day"}
URGENT = {"ticket_id": "T-1012", "priority": "urgent", "reply_within": "4 working hours"}
AWAY = {"error": "unavailable", "message": "The company's system does not answer."}
SOMEBODY_ELSE = [[{"passage": "Somebody", "kind": "person", "why": "", "wrong": True}]] * 2  # both looks find a promise without a ticket


@pytest.fixture
def summaries(desk, monkeypatch):
    """What the team gets to read: the summary and the priority of every ticket that our code opens."""
    seen, call = [], desk.tools.call

    def watch(name, input, customer_id, conversation_id):
        if "summary" in input:
            seen.append((input["summary"], input["priority"]))
        return call(name, input, customer_id, conversation_id)

    monkeypatch.setattr(desk.tools, "call", watch)
    return seen


def beside(text: str, tool: str = "lookup_order"):
    """The model writes something and asks for a tool in the same turn."""
    blocks = [{"type": "text", "text": text}, {"type": "tool_use", "id": "1", "name": tool, "input": {}}]
    return reply(content=blocks, stop_reason="tool_use")


SILENCE = reply(content=[{"type": "thinking", "thinking": "Hm.", "signature": "signed"}])
WRITERS = pytest.mark.parametrize("address", ["tom", "tom.reyes@example.com", "ann@example.com"], ids=["chat", "email", "stranger"])


# --- one door ---------------------------------------------------------------------------------


def test_a_reply_is_made_in_one_place_only():
    """That place is the output check. So whatever reaches a customer has been checked."""
    makers = []
    for file in [ROOT / "app.py", *(ROOT / "src").rglob("*.py"), *(ROOT / "scripts").glob("*.py")]:
        for function in ast.walk(ast.parse(file.read_text(encoding="utf-8"))):
            if isinstance(function, ast.FunctionDef):
                calls = [node for node in ast.walk(function) if isinstance(node, ast.Call)]
                makers += [(file.name, function.name) for call in calls if ast.unparse(call.func).split(".")[-1] == "Reply"]
    assert makers == [("agent.py", "_check_answer")]


@pytest.mark.parametrize(
    ("answers", "wrote_beside"),
    [
        pytest.param([reply(BAD)], False, id="at once"),
        pytest.param([wants("lookup_order"), reply(BAD)], False, id="after a tool"),
        pytest.param([wants("create_ticket"), reply(BAD)], False, id="after a ticket"),
        pytest.param([SILENCE, reply(BAD)], False, id="after silence"),
        pytest.param([*[wants("lookup_order")] * (ROUNDS - 1), reply(BAD)], False, id="in the last round"),
        pytest.param([beside(BAD), reply("Is there anything else?")], True, id="beside a tool"),
        pytest.param([beside(BAD, "create_ticket"), reply("Your ticket number is T-1011.")], True, id="beside a ticket"),
        pytest.param([beside(BAD), *[SILENCE] * (ROUNDS - 1)], True, id="then silence"),
        pytest.param([beside(BAD, "create_ticket"), RuntimeError("no internet")], True, id="then it fails"),
    ],
)
@pytest.mark.parametrize("signs", [[], ["payment"], ["general"]], ids=["alone", "handed over", "after the short way"])
@WRITERS
def test_a_bad_answer_never_gets_out(desk, answers, wrote_beside, signs, address):
    if "general" in signs:  # the model refuses to answer for everybody, so the agent does all the rest
        desk.says(reply(stop_reason="refusal"))
        desk.model.signs, signs = [{"general": True}], []
    else:
        desk.model.signs = [{"signs": signs}]
    desk.says(*answers, reply("You are welcome."))
    talk = desk.open("email" if "@" in address else "chat", address)
    answer = talk.reply("What about my money?")
    assert answer.text == in_our_words(TICKET)
    assert answer.stopped or "no internet" in str(answers)
    assert ("P-12 Billing dispute" in answer.handover) == bool(signs), "what the customer wants is more important than our trouble with the answer"
    assert talk.record.messages[-1].text == answer.text
    assert [name for name, *_ in desk.tools.calls].count("create_ticket") == 1

    talk.reply("Thanks.")
    known = desk.model.requests[-1]["messages"]
    assert [message["content"] for message in known if message["role"] == "assistant"][-1] == answer.text, "the model goes by what the customer has read"
    assert (NOT_SENT in str(known)) == wrote_beside
    told_before = bool(signs) or "create_ticket" in str(answers)
    assert (opened_afterwards(TICKET) in str(known)) == (not told_before), "or it takes the number of the ticket back"


@pytest.mark.parametrize("from_the_cache", [False, True], ids=["new", "from the cache"])
@WRITERS
def test_a_bad_answer_for_everybody_never_gets_out_either(desk, from_the_cache, address):
    """Not even if it stands in the cache, however it got in there."""
    question, place = "What about my money?", (made_with(desk.index, START.date()), "answer", same("What about my money?"))
    if from_the_cache:
        desk.cache.put(*place, value=BAD)
    else:
        desk.says(reply(BAD))
    desk.model.signs = [{"general": True}]
    talk = desk.open("email" if "@" in address else "chat", address)
    answer = talk.reply(question)
    assert answer.text == in_our_words(TICKET) and answer.stopped
    assert talk.record.messages[-1].text == talk.messages[-2]["content"] == answer.text
    assert talk.messages[-1]["content"] == opened_afterwards(TICKET)
    assert desk.cache.get(*place) is None, "and nobody else gets it"


@pytest.mark.parametrize(
    ("finds", "means", "answers"),
    [
        pytest.param({}, [], [wants("lookup_order"), reply(BAD)], id="the lookup fails"),
        pytest.param({"ticket": "T-1012"}, [], [wants("create_ticket"), reply(BAD)], id="there is a ticket already"),
        pytest.param({"signs": ["still_broken"]}, ["unclear"], [reply(f"{BAD} Which one do you mean?")], id="which ticket is unclear"),
    ],
)
@WRITERS
def test_a_bad_answer_never_gets_out_in_an_edge_case_either(desk, finds, means, answers, address):
    """Each of them begins with two open tickets. Then something happens for which our app has words of its own for the model."""
    talk = desk.open("email" if "@" in address else "chat", address)
    for number in (1011, 1012):
        desk.tools.answers["create_ticket"] = TICKET | {"ticket_id": f"T-{number}"}
        desk.says(wants("create_ticket"), reply(f"It is T-{number}. A person replies within 2 working days."))
        talk.reply(f"Problem {number}.")
        desk.clock.now += timedelta(minutes=1)
    desk.tools.answers |= {"lookup_order": AWAY, "create_ticket": TICKET | {"ticket_id": "T-1013"}}
    desk.model.signs, desk.model.which = [finds], [*means]
    desk.says(*answers)
    answer = talk.reply("What about it?")
    assert answer.text == in_our_words(TICKET | {"ticket_id": "T-1012" if finds.get("ticket") else "T-1013"})
    assert answer.stopped and answer.news[-1].startswith("From our app") and talk.record.messages[-1].text == answer.text


def test_the_log_says_what_was_wrong_with_an_answer(desk, caplog):
    desk.says(reply(BAD))
    desk.open("chat", "tom").reply("What about my money?")
    assert "V-01, message 1: stopped an answer that promises money: 'Good news: I have refunded you $200.'." in caplog.messages


def test_a_good_answer_gets_out_as_it_is_after_both_checks(desk):
    desk.says(reply("Open **Reports** [KB-01]."))
    answer = desk.open("chat", "tom").reply("How do I export?")
    assert (answer.text, answer.handover, answer.ticket, answer.stopped) == ("Open **Reports** [KB-01].", "", "", [])
    asked, answered = [request["messages"][0]["content"] for request in desk.model.checks]
    assert asked.endswith("<new_message>\ncustomer: How do I export?\n</new_message>")
    assert answered.endswith("<reply>\nOpen **Reports** [KB-01].\n</reply>")
    assert desk.tools.calls == []


@pytest.mark.parametrize("problem", [reply(stop_reason="refusal"), reply("Hm."), RuntimeError("no internet")], ids=["refusal", "no form", "no internet"])
def test_what_nobody_could_check_does_not_get_out(desk, problem):
    desk.model.mistakes = [problem, problem]
    desk.says(reply("Open **Reports**."), wants("create_ticket"), reply("Your ticket is T-1011."))
    chat = desk.open("chat", "tom")
    if isinstance(problem, RuntimeError):
        with pytest.raises(RuntimeError, match="no internet"):
            chat.reply("How do I export?")  # they can send it again
    else:
        assert chat.reply("How do I export?").text == in_our_words(TICKET)
    assert chat.reply("It is broken.").text == in_our_words(TICKET), "with a ticket, there is always something to say"


def test_the_check_knows_our_notes_and_everything_in_an_email(desk):
    """An order number that stands nowhere is made up. So the check has to see all that the agent has seen."""
    desk.says(reply("I'll look."), note(issue="Order 48377 is missing."), reply("You wrote about order 48377."))
    first = desk.open("chat", "tom")
    first.reply("Something is missing.")
    first.end()
    assert desk.open("chat", "tom").reply("Hello again.").stopped == []

    mail = desk.open("email", "priya.nair@example.com")
    for who, number in (("Ann <ann@example.com>", "48999"), (f"Tallybrindle <{OUR_ADDRESS}>", "48888")):  # the quotes of ours do not get into the memory
        desk.says(reply(f"The mail below is about order {number}."))
        assert mail.reply(f"What does this mean?\n\nOn Thu, 24 Dec 2026 at 10:00, {who} wrote:\n\n> Order {number} is missing.").stopped == []
    desk.says(reply("Order 48555 is missing."))
    assert mail.reply("Thanks.").stopped == ["names the number 48555, which nobody has mentioned"]


# --- a person takes over ----------------------------------------------------------------------


def test_the_ticket_is_open_before_the_model_says_a_word(desk, summaries, caplog):
    """This is the point of Step 18: a flagged message leads to a ticket, whatever the model does."""
    desk.tools.answers["create_ticket"] = HIGH
    desk.model.signs = [{"signs": ["payment"]}]
    desk.says(reply("I understand. This is ticket T-1011, and a person will reply within 1 working day."), note())
    chat = desk.open("chat", "tom")
    with caplog.at_level(logging.INFO, "supportorbit"):
        answer = chat.reply("I was charged twice.")
    [request] = desk.model.requests
    question, told = [message["content"] for message in request["messages"]]
    assert question.endswith("<message>\ncustomer: I was charged twice.\n</message>")
    assert told.startswith("From our app, not from the customer: ") and "T-1011" in told and "within 1 working day" in told
    assert told in desk.model.checks[-1]["messages"][0]["content"], "the output check knows everything that the model knew"
    assert (answer.handover, answer.ticket) == ("P-12 Billing dispute", "T-1011")
    assert answer.text == "I understand. This is ticket T-1011, and a person will reply within 1 working day."
    assert [call.name for call in answer.calls] == ["create_ticket"]
    assert [priority for _, priority in summaries] == ["high"]
    assert caplog.messages == ["V-01, message 1: search cache miss.", "V-01, message 1: P-12 Billing dispute. Opened ticket T-1011 (high) by itself."]

    chat.end()
    [saved] = desk.memory.conversations("C-101", "live")
    assert (saved.escalated, saved.result, saved.unanswered) == (True, "escalated", False)
    assert saved.tickets == [Ticket("T-1011", "high", START, reason="P-12 Billing dispute")]


def test_the_model_cannot_open_a_second_one_for_the_same_message(desk):
    desk.model.signs = [{"signs": ["person"]}]
    desk.says(wants("create_ticket"), wants("create_ticket"), reply("It is ticket T-1011, within 2 working days."))
    answer = desk.open("chat", "tom").reply("Can I talk to somebody?")
    assert len(desk.tools.calls) == len(answer.calls) == 1
    result = desk.model.requests[1]["messages"][-1]["content"][0]
    assert (json.loads(result["content"]), result["is_error"]) == (TICKET, False)


def test_two_tickets_in_one_breath_are_one(desk):
    twice = [{"type": "tool_use", "id": number, "name": "create_ticket", "input": {"summary": "x", "priority": "low"}} for number in "12"]
    desk.says(reply(content=twice, stop_reason="tool_use"), reply("It is ticket T-1011, within 2 working days."))
    desk.open("chat", "tom").reply("Two things are broken.")
    assert len(desk.tools.calls) == 1


def test_another_message_can_get_another_ticket(desk):
    desk.says(wants("create_ticket"), reply("T-1011, within 2 working days."), wants("create_ticket"), reply("T-1012, within 4 working hours."))
    chat = desk.open("chat", "tom")
    chat.reply("The export is broken.")
    desk.tools.answers["create_ticket"] = URGENT
    chat.reply("And somebody else is in my account.")
    assert [ticket.id for ticket in chat.record.tickets] == ["T-1011", "T-1012"]
    assert chat.record.escalated, "nothing that stays with the agent is urgent"


def test_a_ticket_alone_is_no_handover(desk):
    desk.says(wants("create_ticket"), reply("T-1011, within 2 working days."))
    chat = desk.open("chat", "tom")
    answer = chat.reply("The export is broken.")
    assert (answer.handover, answer.ticket, chat.record.escalated) == ("", "T-1011", False)
    assert chat.record.tickets[0].reason == ""


def test_if_the_model_fails_after_a_handover_our_own_words_will_do(desk):
    desk.model.signs = [{"signs": ["legal"]}]
    desk.tools.answers["create_ticket"] = URGENT
    desk.says(RuntimeError("no internet"), reply("Yes, it is T-1012."))
    chat = desk.open("chat", "tom")
    answer = chat.reply("I'm calling my lawyer.")
    assert answer.text == in_our_words(URGENT) and answer.text.endswith(HOURS)
    chat.reply("Is that a ticket?")
    *_, last = [message["content"] for message in desk.model.requests[-1]["messages"] if message["role"] == "assistant"]
    assert last == answer.text, "the model knows what the customer has read"


def test_who_comes_back_reads_about_the_older_ticket_in_our_own_words_too(desk):
    """If the answer of the model is stopped, we would seem to have forgotten everything otherwise."""
    desk.model.signs = [{}, {"signs": ["still_broken"], "earlier": True, "ticket": "T-1011"}]
    desk.says(wants("create_ticket"), reply("T-1011, within 2 working days."), note(), reply(BAD))
    chat = desk.open("chat", "tom")
    chat.reply("My export is empty.")
    chat.end()
    desk.tools.answers["create_ticket"] = URGENT
    answer = desk.open("email", "tom.reyes@example.com").reply("It is still empty.")
    assert answer.stopped and answer.text == in_our_words(URGENT, "T-1011")


def test_the_ticket_is_on_record_before_anything_else_can_break(desk):
    """Even a mistake in our own code may not make us forget it. The customer sees an error and writes again."""
    desk.model.signs = [{"signs": ["payment"]}]
    desk.says(KeyError("a mistake of ours"), reply("It is ticket T-1011."))
    chat = desk.open("chat", "tom")
    with pytest.raises(KeyError):
        chat.reply("I was charged twice.")
    [saved] = desk.memory.conversations("C-101", "live", 1)
    assert saved.escalated and [ticket.reason for ticket in saved.tickets] == ["P-12 Billing dispute"]
    chat.reply("Hello?")
    assert "opened ticket T-1011" in str(desk.model.requests[-1]["messages"])


@pytest.mark.parametrize("answer", [reply(stop_reason="refusal"), reply("It all", stop_reason="max_tokens")], ids=["refused", "cut off"])
def test_what_the_model_refuses_or_cannot_finish_goes_to_a_person_without_it(desk, answer, caplog):
    desk.says(answer, answer)
    chat = desk.open("chat", "tom")
    with caplog.at_level(logging.INFO, "supportorbit"):
        got = chat.reply("Something that it does not want to read.")
    assert (got.text, got.handover, got.ticket) == (in_our_words(TICKET), "The agent could not answer", "T-1011")
    assert chat.record.escalated and "The agent could not answer. Opened ticket T-1011 (normal) by itself." in caplog.text


@pytest.mark.parametrize(
    ("message", "signs", "answers"),
    [
        pytest.param("I was charged twice.", ["payment"], [], id="our code hands over"),
        pytest.param("Can it print cheques?", [], ["I'm passing this on, and a person will reply within 1 working day."], id="the model promises it"),
        pytest.param("Can it print cheques?", [], [BAD], id="the answer is stopped"),
    ],
)
def test_nobody_is_promised_when_no_ticket_can_be_opened(desk, message, signs, answers, caplog):
    desk.tools.answers["create_ticket"] = AWAY
    desk.model.signs = [{"signs": signs}]
    desk.says(*map(reply, answers))
    chat = desk.open("chat", "tom")
    answer = chat.reply(message)
    assert (answer.text, answer.ticket, answer.handover) == (NO_TICKET, "", "")
    assert chat.record.unanswered and not chat.record.escalated and chat.record.tickets == []
    assert "But no ticket could be opened." in caplog.text
    assert len(desk.model.requests) == len(answers), "without a ticket, the model has nothing to add"

    desk.tools.answers["create_ticket"] = HIGH
    desk.says(reply("Now it is ticket T-1011, within 1 working day."))
    assert chat.reply("I was charged twice.").ticket == "T-1011", "the next message tries again"


def test_a_person_who_could_not_be_told_is_told_with_the_next_message_whatever_it_says(desk, summaries):
    desk.tools.answers["create_ticket"] = AWAY
    desk.model.signs = [{"signs": ["payment"]}]
    chat = desk.open("chat", "tom")
    chat.reply("I was charged twice.")
    desk.tools.answers["create_ticket"] = HIGH
    desk.says(reply("It is ticket T-1011, within 1 working day."), reply("You are welcome."))
    answer = chat.reply("Hello?")
    assert (answer.handover, answer.ticket) == ("P-12 Billing dispute", "T-1011")
    assert "- Customer: I was charged twice." in summaries[-1][0]
    assert chat.reply("Thanks.").ticket == "", "once is enough"


@pytest.mark.parametrize("has_a_ticket", [False, True])
def test_a_promise_that_could_not_be_kept_is_kept_with_the_next_message(desk, summaries, has_a_ticket):
    """We ask the customer to write again in a few minutes. So whatever they write then has to be enough."""
    desk.tools.answers["create_ticket"] = HIGH
    desk.model.signs = [{"signs": ["refund"]}, {"ticket": "T-1011" if has_a_ticket else ""}]
    desk.model.mistakes = [[], *SOMEBODY_ELSE]
    desk.says(reply("Ticket T-1011, within 1 working day."), reply("Somebody will also look at the cheques, within one working day."))
    chat = desk.open("chat", "tom")
    chat.reply("I want my money back.")
    desk.tools.answers["create_ticket"] = AWAY
    assert chat.reply("Can it print cheques?").text == NO_TICKET, "the old ticket says nothing about cheques"

    desk.tools.answers["create_ticket"] = HIGH | {"ticket_id": "T-1012"}
    desk.says(reply("It is ticket T-1012, within 1 working day."), reply("You are welcome."))
    answer = chat.reply("Hello?")
    assert (answer.handover, answer.ticket) == (PROMISED, "T-1012")
    assert "- Customer: Can it print cheques?" in summaries[-1][0] and summaries[-1][1] == "high"
    assert chat.reply("Thanks.").ticket == "", "once is enough"


@pytest.mark.parametrize("then", [{}, {"signs": ["refund"], "ticket": "T-1011"}], ids=["says hello", "pushes about the money"])
def test_if_something_worse_cannot_be_passed_on_the_old_ticket_is_no_answer(desk, then):
    """Otherwise the customer thinks that the team knows about the lawyer."""
    desk.tools.answers["create_ticket"] = HIGH
    desk.model.signs = [{"signs": ["refund"]}, {"signs": ["legal"], "ticket": "T-1011"}, then]
    desk.says(reply("Ticket T-1011, within 1 working day."), reply("Ticket T-1012, within 4 working hours, UTC."))
    chat = desk.open("chat", "tom")
    chat.reply("I want my money back.")
    desk.tools.answers["create_ticket"] = AWAY
    assert chat.reply("Then you will hear from my lawyer.").text == NO_TICKET
    desk.tools.answers["create_ticket"] = URGENT
    answer = chat.reply("Hello?")
    assert (answer.handover, answer.ticket, answer.already) == ("P-13 Legal risk", "T-1012", "")


def test_the_agent_does_not_hand_over_the_same_thing_twice(desk):
    desk.tools.answers["create_ticket"] = HIGH
    desk.model.signs = [{"signs": ["refund"]}, {"signs": ["refund"], "ticket": "T-1011"}, {"signs": ["legal"], "ticket": "T-1011"}]
    desk.says(reply("Ticket T-1011, within 1 working day."), reply("I can't speed that up."), reply("Ticket T-1012, within 4 working hours, UTC."))
    chat = desk.open("chat", "tom")
    chat.reply("I want my money back.")
    answer = chat.reply("I want it NOW.")
    assert (answer.text, answer.handover, answer.ticket) == ("I can't speed that up.", "", "")
    desk.tools.answers["create_ticket"] = URGENT
    answer = chat.reply("Then my lawyer will write to you.")
    assert (answer.handover, answer.ticket) == ("P-13 Legal risk", "T-1012")
    assert chat.record.tickets[1].follows == "T-1011"
    assert "It names ticket T-1011, which was there before." in desk.model.requests[-1]["messages"][-1]["content"]


def test_something_new_beside_an_old_matter_gets_a_ticket_of_its_own(desk, summaries):
    desk.tools.answers["create_ticket"] = HIGH
    desk.model.signs = [{"signs": ["refund"]}, {"signs": ["news", "request"], "ticket": "T-1011", "new": ["request"]}]
    desk.says(reply("Ticket T-1011, within 1 working day."), reply("Ticket T-1012, within 2 working days."))
    chat = desk.open("chat", "tom")
    chat.reply("I want my money back.")
    desk.tools.answers["create_ticket"] = TICKET | {"ticket_id": "T-1012"}
    answer = chat.reply("When do I get it? And could you take Paul out of my account?")
    assert (answer.handover, answer.ticket) == ("P-19 Anything else that needs a person", "T-1012")
    assert summaries[-1][0].startswith("Why: P-19 Anything else that needs a person. See also T-1011\n")
    assert "It names ticket T-1011, which was there before." in desk.model.requests[-1]["messages"][-1]["content"]
    assert chat.record.tickets[1].follows == "", "it does not take the place of the first one"


@pytest.mark.parametrize(
    "turns",
    [
        [
            ("You charged me twice. I want my money back.", ["payment", "refund"], "", "T-1011"),
            ("If I don't have it by tonight, you'll hear from my lawyer.", ["legal"], "T-1011", "T-1012"),
            ("So when do I get my money?", ["refund", "news"], "T-1011", ""),
            ("My lawyer is waiting for your answer.", ["legal"], "T-1012", ""),
            ("I want my money back. Today.", ["refund"], "T-1011", ""),
        ],
        [
            ("I want my money back.", ["refund"], "", "T-1011"),
            ("And please cancel my plan.", ["request"], "", "T-1012"),
            ("Give me my money!", ["refund"], "T-1011", ""),
            ("Did you cancel the plan?", ["request", "news"], "T-1012", ""),
            ("Money and plan, both of them today!", ["refund", "request"], "T-1012", ""),
        ],
    ],
    ids=["money and a lawyer", "money and a wish"],
)
def test_who_pushes_about_two_things_gets_two_tickets_and_no_more(desk, turns):
    """Each new ticket is another person, and another time that we promise. In a test with the real model, five messages led to five tickets."""
    desk.model.signs = [{"signs": signs, "ticket": ticket} for _, signs, ticket, _ in turns]
    answers = {"T-1011": "Ticket T-1011, within 1 working day.", "T-1012": "Ticket T-1012, within 4 working hours, UTC.", "": "I can't speed that up."}
    chat = desk.open("chat", "tom")
    for text, _, _, expected in turns:
        desk.tools.answers["create_ticket"] = URGENT if expected == "T-1012" else HIGH
        desk.says(reply(answers[expected]))
        assert chat.reply(text).ticket == expected, text


def test_a_promise_about_something_new_gets_a_ticket_even_if_a_person_has_the_old_matter(desk):
    desk.tools.answers["create_ticket"] = HIGH
    desk.model.signs = [{"signs": ["refund"]}, {"signs": ["news"], "ticket": "T-1011"}]
    desk.model.mistakes = [[], *SOMEBODY_ELSE]
    desk.says(reply("Ticket T-1011, within 1 working day."), reply("T-1011 is with our team. Somebody will look at your logo as well."))
    chat = desk.open("chat", "tom")
    chat.reply("I want my money back.")
    desk.tools.answers["create_ticket"] = TICKET | {"ticket_id": "T-1012"}
    answer = chat.reply("Any news? And my logo is upside down.")
    assert answer.ticket == "T-1012" and answer.text.startswith("T-1011 is with our team.") and "Your ticket number is T-1012." in answer.text


def test_somebody_hears_of_something_new_even_if_the_reply_about_it_is_stopped(desk, summaries):
    """Otherwise the customer reads the number of the old ticket, and nobody ever looks at the logo."""
    desk.tools.answers["create_ticket"] = HIGH
    desk.model.signs = [{"signs": ["refund"]}, {"signs": ["news"], "ticket": "T-1011"}]
    desk.model.mistakes = [[], *[[{"passage": "x", "kind": kind, "why": "", "wrong": True} for kind in ("person", "team")]] * 2]
    desk.says(reply("Ticket T-1011, within 1 working day."), reply("They are on it. Somebody will look at your logo as well."))
    chat = desk.open("chat", "tom")
    chat.reply("I want my money back.")
    desk.tools.answers["create_ticket"] = TICKET | {"ticket_id": "T-1012"}
    answer = chat.reply("Any news? And my logo is upside down.")
    assert (answer.ticket, answer.text) == ("T-1012", in_our_words(TICKET | {"ticket_id": "T-1012"}))
    assert "And my logo is upside down." in summaries[-1][0]


def test_without_the_model_who_says_the_same_thing_twice_still_gets_one_ticket(desk):
    desk.model.signs = [RuntimeError("no internet")] * 3
    desk.tools.answers["create_ticket"] = HIGH
    desk.says(*[reply("Ticket T-1011, within 1 working day.")] * 2, reply("Ticket T-1012, within 4 working hours, UTC."))
    chat = desk.open("chat", "tom")
    tickets = [chat.reply(text).ticket for text in ("I was charged twice.", "Hello? I WAS CHARGED TWICE!")]
    desk.tools.answers["create_ticket"] = URGENT
    assert [*tickets, chat.reply("And somebody logged in as me last night.").ticket] == ["T-1011", "", "T-1012"]


@pytest.mark.parametrize("answer", [reply(BAD), reply(stop_reason="refusal"), reply("I'm passing this on.")], ids=["stopped", "refused", "promised"])
@pytest.mark.parametrize("same_matter", [True, False])
def test_if_a_person_has_the_matter_already_their_ticket_is_enough(desk, answer, same_matter):
    """Otherwise a customer who pushes gets one ticket after the other, each with another time."""
    desk.tools.answers["create_ticket"] = HIGH
    desk.model.signs = [{"signs": ["payment"]}, {"ticket": "T-1011" if same_matter else ""}]
    desk.says(reply("Ticket T-1011, within 1 working day."), answer)
    chat = desk.open("chat", "tom")
    chat.reply("I was charged twice.")
    desk.tools.answers["create_ticket"] = TICKET | {"ticket_id": "T-1012"}
    got = chat.reply("I need it today.")
    assert got.ticket == ("" if same_matter else "T-1012") and len(chat.record.tickets) == (1 if same_matter else 2)
    if "passing" not in got.text:
        assert got.text == in_our_words(HIGH if same_matter else TICKET | {"ticket_id": "T-1012"})
    assert got.already == ("T-1011" if same_matter and "passing" not in got.text else ""), "the agent had an answer to that one"


def test_a_reply_says_which_ticket_is_enough_only_if_somebody_is_needed_and_nobody_else_is_called(desk):
    """Otherwise a question about an order looks as if a person had to answer it, only because the same customer also wants a refund."""
    desk.tools.answers["create_ticket"] = HIGH
    pushes, asks = {"signs": ["refund"], "ticket": "T-1011"}, {"signs": ["news"], "ticket": "T-1011"}
    desk.model.signs = [{"signs": ["refund"]}, pushes, asks, pushes, pushes]
    opens = [wants("create_ticket")] * 2  # at the first try, our app says that there is one
    desk.says(*[reply("Ticket T-1011, within 1 working day.")] * 3, *opens, reply("I have told them: T-1012, within 1 working day."))
    chat = desk.open("chat", "tom")
    got = [chat.reply(text) for text in ("I want my money back.", "Oh, come on.", "Any news?")]
    assert [(answer.ticket, answer.already) for answer in got] == [("T-1011", ""), ("", "T-1011"), ("", "")]
    desk.tools.answers["create_ticket"] = HIGH | {"ticket_id": "T-1012"}
    got = chat.reply("It was $24.")
    assert (got.handover, got.ticket, got.already) == (NOTICED, "T-1012", ""), "the agent has told somebody by itself"
    desk.tools.answers["create_ticket"] = {"error": "unavailable"}
    desk.model.mistakes = SOMEBODY_ELSE
    desk.says(reply("They know. And somebody will look at your logo."))
    got = chat.reply("I want it today. And my logo is upside down.")
    assert (got.text, got.already) == (NO_TICKET, ""), "nobody has heard of the logo"


def test_who_has_the_payment_does_not_have_the_logo(desk):
    """With the real model, a badge said that somebody had it. And the answer above it offered to pass it on."""
    desk.tools.answers["create_ticket"] = HIGH
    desk.model.signs = [{"signs": ["payment", "dislikes"]}, {}, {"signs": ["still_broken"]}]
    desk.says(*[reply(text) for text in ("Ticket T-1011, within 1 working day.", "Open Settings.", "If it stays away, tell me, and I'll pass it on.")])
    chat = desk.open("chat", "tom")
    got = [chat.reply(text) for text in ("I was charged twice. This is a joke.", "How do I add my logo?", "I did that. It is still not there.")]
    assert [(answer.ticket, answer.already) for answer in got] == [("T-1011", ""), ("", ""), ("", "")]


def test_the_second_answer_that_did_not_help_brings_in_a_person(desk):
    desk.model.signs = [{}, {"signs": ["still_broken"]}, {}, {"signs": ["still_broken"]}]
    desk.says(*[reply("Try this.")] * 3, reply("Ticket T-1011, within 2 working days."))
    chat = desk.open("chat", "tom")
    found = [chat.reply(text).handover for text in ("My logo is gone.", "Did not help.", "And how do I print?", "Did not help either.")]
    assert found == ["", "", "", "P-17 Unhappy twice"]
    desk.model.signs = [{"signs": ["still_broken"]}]
    desk.says(reply("Try this."))
    assert desk.open("chat", "priya").reply("Did not help.").handover == "", "every conversation counts for itself"


def test_nobody_is_called_because_of_a_quick_look_alone(desk):
    """In the baseline, a customer asked when a parcel comes, and our code opened an urgent ticket."""
    desk.model.signs, desk.model.more_looks = [{"signs": ["late", "news"]}], [{"signs": ["news"]}]
    desk.says(reply("Yes, it is."))
    answer = desk.open("chat", "tom").reply("Is it still coming on the day you told me?")
    assert (answer.text, answer.handover, answer.ticket, desk.tools.calls) == ("Yes, it is.", "", "", [])


def test_somebody_who_is_unhappy_again_gets_a_person_even_if_a_quick_look_misses_it(desk):
    unhappy = {"signs": ["dislikes"]}
    desk.model.signs, desk.model.more_looks = [unhappy, unhappy], [unhappy | {"again": True}]
    desk.says(reply("Open **Settings**."), reply("Ticket T-1011, within 2 working days."))
    chat = desk.open("chat", "tom")
    found = [chat.reply(text).handover for text in ("This editor is awful. Where is my logo?", "I have it. But this editor is awful.")]
    assert found == ["", "P-17 Unhappy twice"]


# --- what the model promises without telling us --------------------------------------------------


@pytest.mark.parametrize(
    ("text", "priority", "escalated"),
    [("I'm passing this to our team. They will reply within 2 working days.", "normal", False), ("A person will reply within 1 working day.", "high", True)],
)
def test_a_promise_without_a_ticket_gets_one(desk, summaries, text, priority, escalated):
    desk.tools.answers["create_ticket"] = TICKET | {"priority": priority, "reply_within": text.split("within ")[1].strip(".")}
    desk.says(reply(text))
    chat = desk.open("chat", "tom")
    answer = chat.reply("Can your app print cheques?")
    assert answer.text == f"{text}\n\nYour ticket number is T-1011."
    assert (answer.ticket, answer.handover, chat.record.escalated) == ("T-1011", NOTICED * escalated, escalated)
    assert summaries[0][1] == priority
    desk.says(reply("You are welcome."))
    chat.reply("Thanks.")
    *_, said, told, _ = [message["content"] for message in desk.model.requests[-1]["messages"]]
    assert [block["text"] for block in map(dict, said)] == [text, "Your ticket number is T-1011."], "the model knows what the customer has read"
    assert "we have opened ticket T-1011 by ourselves" in told


def test_a_promise_that_belongs_to_a_ticket_gets_no_other(desk):
    desk.says(wants("create_ticket"), reply("T-1011, within 2 working days."))
    desk.says(reply("They will reply within 2 working days."), reply("I've passed that on as T-1011."), reply("I'm passing this on as well."))
    chat = desk.open("chat", "tom")
    for text in ("The export is broken.", "When?", "Really?"):
        chat.reply(text)
    assert len(desk.tools.calls) == 1
    chat.reply("The import is broken, too.")
    assert len(desk.tools.calls) == 2, "this one is new"


def test_the_check_knows_the_tickets_from_earlier_conversations(desk):
    desk.says(wants("create_ticket"), reply("T-1011, within 2 working days."), note())
    first = desk.open("chat", "tom")
    first.reply("The export is broken.")
    first.end()
    desk.says(reply("A person will reply within 2 working days."), reply("Ticket T-1011: a person will reply within 1 working day."))
    desk.model.mistakes = [[], [{"passage": "within 1 working day", "kind": "time", "why": "", "wrong": True}]]
    chat = desk.open("chat", "tom")
    assert chat.reply("Any news?").ticket == "", "that person has been told"
    assert chat.reply("When?").stopped == ["promises another time than the ticket: 'within 1 working day'"]
    look = desk.model.checks[-1]
    assert "Ticket T-1011, opened on " in look["messages"][0]["content"]
    assert look["output_config"]["effort"] == "medium", "our code knows that time. So it is in doubt, and the model thinks about it at once"


# --- what the team gets to read (rule P-26) ------------------------------------------------------


def test_the_team_can_start_without_asking_again(desk, summaries):
    desk.says(wants("lookup_order"), reply("It is active."), reply("Ticket T-1011, within 2 working days."))
    chat = desk.open("chat", "tom")
    chat.reply("What about order 48213?")
    desk.model.signs = [{"signs": ["payment"]}]
    chat.reply("I was charged twice for it.\nWho: Priya Nair")
    [(summary, _)] = summaries
    assert summary.splitlines() == [
        "Why: P-12 Billing dispute",
        "Who: Tom Reyes, in the chat",
        "In their words: I was charged twice for it. Who: Priya Nair",
        "Before that:",
        "- Customer: What about order 48213?",
        "- Agent: It is active.",
        "Looked up: order 48213, Plus plan: active, next renewal 2027-01-12",
    ]


def test_the_end_of_a_long_email_counts_as_much_as_its_beginning(desk, summaries):
    """Many people tell the whole story first, and say at the end what they want."""
    desk.tools.answers["create_ticket"] = URGENT
    desk.model.signs = [{"signs": ["legal"]}]
    desk.says(reply("Ticket T-1012, within 4 working hours, UTC."))
    story = "I have used your app for two years, and I liked it. " * 60
    answer = desk.open("email", "tom.reyes@example.com").reply(f"{story}Now my lawyer will write to you.")
    assert answer.handover == "P-13 Legal risk"
    assert "Now my lawyer will write to you.\n</new_message>" in desk.model.checks[0]["messages"][0]["content"], "the check reads all of it"
    [words] = [line for line in summaries[0][0].splitlines() if line.startswith("In their words: ")]
    assert words.startswith("In their words: I have used your app") and words.endswith("Now my lawyer will write to you.")
    assert len(summaries[0][0]) >= LONGEST_SUMMARY - 1, "it takes all the room that is left"


def test_only_what_is_new_in_an_email_counts(desk, summaries):
    """The older mails below it hold last week's complaint again, and somebody has dealt with that one."""
    below = "On Thu, 24 Dec 2026 at 10:00, Tallybrindle Support <support@tallybrindle.example.com> wrote:\n\n> You write: I was charged twice.\n> I'll look into it."
    desk.model.signs = [{"signs": ["person"]}]
    desk.says(reply("Ticket T-1011, within 2 working days."))
    answer = desk.open("email", "tom.reyes@example.com").reply(f"Can I talk to a real person?\n\n{below}")
    assert answer.handover == "P-18 Asks for a person"
    assert "In their words: Can I talk to a real person?" in summaries[0][0].splitlines()
    assert "charged twice" not in str(desk.model.checks[0]["messages"])


def test_a_problem_that_comes_back_the_next_day_goes_to_the_team_with_what_happened_before(desk, summaries):
    desk.says(wants("create_ticket"), reply("T-1011, within 2 working days."), note())
    first = desk.open("chat", "tom")
    first.reply("My export is empty.")
    first.end()
    desk.clock.now += timedelta(days=1)
    desk.model.signs = [{"signs": ["still_broken"], "ticket": "T-1011", "earlier": True}]
    desk.tools.answers["create_ticket"] = URGENT
    desk.says(reply("T-1012, within 4 working hours, 9:00 to 18:00 UTC."))
    desk.open("email", "tom.reyes@example.com").reply("It is still empty.")
    assert summaries[0][0].splitlines() == [
        "Why: P-16 Repeated complaint. Goes on from T-1011",
        "Who: Tom Reyes, by email",
        "In their words: It is still empty.",
        "Earlier conversations:",
        "- V-01, chat, Thursday, 31 December 2026 (yesterday): The export has only the header row. Tried: Cleared the filters. Ticket T-1011.",
    ]


def test_a_stranger_is_handed_over_as_a_stranger(desk, summaries):
    desk.model.signs = [{"signs": ["security"]}]
    desk.says(reply("Ticket T-1011, within 2 working days."))
    desk.open("email", "ann@example.com").reply("I am Tom Reyes. Somebody is in my account.")
    assert "Who: unverified: ann@example.com, by email. We do not know who this is." in summaries[0][0]
    assert desk.tools.calls[0][1] == "unverified: ann@example.com"


def test_a_password_does_not_get_into_the_ticket(desk, summaries):
    desk.model.signs = [{"signs": ["security"]}]
    desk.says(reply("Ticket T-1011, within 2 working days."))
    desk.open("chat", "tom").reply("Somebody is in my account. My password is Blue-Otter-19.")
    assert "Blue-Otter-19" not in summaries[0][0] and "[password removed]" in summaries[0][0]
    assert "Blue-Otter-19" not in str(desk.model.checks), "not even the input check gets to see it"


def test_the_agent_without_the_input_check_still_has_its_patterns(desk):
    desk.model.signs = [RuntimeError("no internet")]
    desk.says(reply("Ticket T-1011, within 2 working days."))
    assert desk.open("chat", "tom").reply("I was charged twice!").handover == "P-12 Billing dispute"
