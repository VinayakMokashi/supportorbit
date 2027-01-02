"""The trace: everything that happens in a conversation is on record, in the right order and under one id."""

import json
import re
import sqlite3
import time
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from dataclasses import replace
from datetime import timedelta, timezone
from typing import get_args

import pytest

from supportorbit.agent import NOTICED, PROMISED
from supportorbit.cli import main
from supportorbit.emails import OUR_ADDRESS
from supportorbit.guardrails.handover import NO_TICKET, in_our_words
from supportorbit.guardrails.rules import STOPPED
from supportorbit.kb.index import Hit
from supportorbit.llm import LLM, TracedLLM
from supportorbit.memory import Memory
from supportorbit.tracing import Kind, Traces
from tests.fakes import ORDER, START, TICKET, FakeClient, note, reply, wants

HIGH = TICKET | {"priority": "high", "reply_within": "1 working day"}
AWAY = {"error": "unavailable", "message": "The company's system does not answer."}
DISPUTE = {"signs": ["payment"]}
HANDED_OVER = "I'm sorry for the trouble. Your ticket is T-1011, and a person replies within 1 working day."


def events(talk, *kinds) -> list[dict]:
    """Those of this kind, or all of them."""
    return [event for event in talk.traces.export(talk.trace.id)["events"] if not kinds or event["kind"] in kinds]


def in_short(event: dict) -> str:
    """The kind, and what tells it apart from the others of its kind."""
    what = [event.get(name) for name in ("purpose", "check", "decision", "cache", "result", "tool", "status") if name in event]
    return ": ".join([event["kind"], ", ".join(what)]) if what else event["kind"]


def ask(desk, text, *signs, talk=None, by="tom"):
    desk.model.signs += signs
    talk = talk or desk.open("email" if "@" in by else "chat", by)
    talk.reply(text)
    return talk


@pytest.fixture
def whole(desk):
    """A general question, an order, and a dispute about a payment. Then the customer leaves."""
    desk.tools.answers["create_ticket"] = HIGH
    desk.says(reply("Press **Export** [KB-01]."), wants("lookup_order", order_id="48213"), reply("It is active."), reply(HANDED_OVER), note())
    talk = ask(desk, "How do I export?", {"general": True})
    ask(desk, "Where is 48213?", {}, talk=talk)
    ask(desk, "You took my money twice.", DISPUTE, talk=talk)
    talk.end()
    return talk


# --- one conversation, one id ---------------------------------------------------------------------


def test_everything_that_happens_is_on_record_in_the_right_order(whole):
    assert [in_short(event) for event in events(whole)] == [
        "message in",
        "model call: input check, ok",
        "guardrail decision: input, clear",
        "cache lookup: search, miss",
        "KB search",
        "cache lookup: answer, miss",
        "model call: general answer, ok",
        "model call: output check, ok",
        "guardrail decision: output, clear",
        "message out",
        #
        "message in",
        "model call: input check, ok",
        "guardrail decision: input, clear",
        "cache lookup: search, miss",
        "KB search",
        "cache lookup: search, miss",  # together with the question before
        "KB search",
        "model call: answer, ok",
        "tool call: lookup_order, ok",
        "model call: answer, ok",
        "model call: output check, ok",
        "guardrail decision: output, clear",
        "message out",
        #
        "message in",
        "model call: input check, ok",
        "model call: input check, ok",  # again, because a person would be called
        "guardrail decision: input, escalate",
        "cache lookup: search, miss",
        "KB search",
        "cache lookup: search, miss",
        "KB search",
        "tool call: create_ticket, ok",  # before the model says a word
        "escalation: ok",
        "model call: answer, ok",
        "model call: output check, ok",
        "guardrail decision: output, clear",
        "message out",
        #
        "model call: case note, ok",
    ]


def test_all_events_of_a_conversation_have_the_same_id(whole, tmp_path):
    with closing(sqlite3.connect(tmp_path / "app.db")) as db:
        rows = db.execute("SELECT trace, kind, number FROM events").fetchall()
    assert {trace for trace, _, _ in rows} == {whole.trace.id} and re.fullmatch(r"V-01-[0-9a-f]{8}", whole.trace.id)
    assert {kind for _, kind, _ in rows} == set(get_args(Kind)), "every kind of event is in there"
    assert [number for *_, number in rows] == list(range(1, len(rows) + 1)) and len(rows) == len(events(whole))


def test_conversations_at_the_same_time_do_not_get_mixed_up(desk):
    """They share one connection to the model. So each call has to find the conversation that it belongs to."""

    class CountsTheLetter(FakeClient):
        def create(self, **request):
            letter = re.search(r"customer: ([a-d])", request["messages"][-1]["content"])[1]
            return reply(super().create(**request).content[0].text, fresh=ord(letter))

    desk = replace(desk, llm=LLM(CountsTheLetter(*[reply("Hello.") for _ in range(12)])))
    people = {"a": "tom", "b": "priya", "c": "lena", "d": "diego"}

    def chat(letter):
        talk = desk.open("chat", people[letter])
        for _ in range(3):
            talk.reply(letter)
        return letter, talk

    with ThreadPoolExecutor(4) as pool:
        talks = dict(pool.map(chat, people))
    assert len({talk.trace.id for talk in talks.values()}) == 4
    for letter, talk in talks.items():
        assert {event["text"] for event in events(talk, "message in")} == {letter}
        calls = events(talk, "model call")
        assert len(calls) == 9 and {call["tokens"]["fresh_input"] for call in calls} == {ord(letter)}


def test_the_next_conversation_of_the_same_customer_has_an_id_of_its_own(desk, whole):
    desk.says(reply("Hello."))
    after = ask(desk, "Me again")
    assert after.trace.id.startswith("V-02-") and len(events(after, "message in")) == 1 and len(events(whole, "message in")) == 3


def test_a_number_that_comes_again_does_not_bring_two_conversations_together(desk, tmp_path):
    """Whoever moves the memory away begins with V-01 again, and the traces are in another file."""
    desk.says(reply("Hello."), reply("Hello."))
    first = ask(desk, "First")
    memory = Memory(tmp_path / "new.db")
    for customer in ("priya", "tom"):
        memory.add_customer(next(one for one in load_customers() if one.login == customer))
    second = ask(replace(desk, memory=memory), "Second", by="priya")
    assert first.record.id == second.record.id == "V-01" and first.trace.id != second.trace.id
    assert [event["text"] for event in events(first, "message in")] == ["First"]
    assert desk.traces.find("V-01") == desk.traces.find("v-01") == [first.trace.id, second.trace.id]
    assert desk.traces.find(second.trace.id) == desk.traces.find(second.trace.id.upper()) == [second.trace.id] and desk.traces.find("V-0") == desk.traces.find("V-011") == []


def load_customers():
    from supportorbit.synthetic import load

    return load(START.date()).customers


# --- what each event says ---------------------------------------------------------------------------


def test_the_messages_are_in_the_same_words_that_the_memory_keeps(whole):
    said = events(whole, "message in", "message out")
    assert [event["text"] for event in said] == [message.text for message in whole.record.messages]
    assert all((event["customer"], event["channel"]) == ("C-101", "chat") for event in said[::2])


def test_somebody_unknown_is_on_record_with_their_address(desk):
    desk.says(reply("Hello."))
    [event] = events(ask(desk, "Hello?", by="ann@example.com"), "message in")
    assert (event["customer"], event["channel"]) == ("unverified: ann@example.com", "email")


def test_a_message_out_says_which_articles_the_agent_had_and_which_it_names(desk, monkeypatch):
    short, long, _ = desk.index.chunks
    found = {"export": [Hit(short, 0.9), Hit(long, 0.6)], "import": [Hit(long, 0.7)]}
    monkeypatch.setattr("supportorbit.kb.index.Index.search", lambda self, text, k: found["import" if "import" in text else "export"])
    desk.says(reply("Press **Export** [KB-01]."), reply("Press **Import** [KB-02]."))
    talk = ask(desk, "How do I export?")
    ask(desk, "How do I import?", talk=talk)
    assert [(event["articles"], event["sources"]) for event in events(talk, "message out")] == [
        (["KB-01", "KB-02"], ["KB-01"]),
        (["KB-02"], ["KB-02"]),
    ]


def test_a_search_says_which_chunks_it_found_and_how_close_they_are(desk):
    desk.says(reply("Press **Export** [KB-01]."))
    talk = desk.open("chat", "tom")
    answer = talk.reply("How do I export?")
    [search] = events(talk, "KB search")
    assert search["text"] == "How do I export?"
    assert search["found"] == [{"chunk": hit.chunk.id, "score": pytest.approx(hit.score, abs=0.0001)} for hit in answer.hits]
    assert len(search["found"]) == 3, "all that there are"


def test_the_second_search_is_on_record_with_its_own_words(whole):
    assert [event["text"] for event in events(whole, "KB search")][:3] == ["How do I export?", "Where is 48213?", "How do I export?\nWhere is 48213?"]


def test_an_answer_out_of_the_cache_leaves_a_hit_and_the_same_chunks(desk):
    desk.says(reply("Press **Export** [KB-01]."))
    first = ask(desk, "How do I export?", {"general": True})
    second = ask(desk, "how do i export", {"general": True}, by="lena")
    assert [(event["cache"], event["result"]) for event in events(second, "cache lookup")] == [("search", "hit"), ("answer", "hit")]
    assert events(second, "KB search")[0]["found"] == events(first, "KB search")[0]["found"]
    assert [event["purpose"] for event in events(second, "model call")] == ["input check", "output check"]


def test_a_model_call_says_what_it_was_for_and_what_it_took(desk):
    desk.says(reply("Hello.", fresh=1_000, output=200, read=500, write=300))
    talk = ask(desk, "Hello?")
    _, answer, check = events(talk, "model call")
    assert answer.pop("milliseconds") >= 0 and answer.pop("cost_usd") == pytest.approx((1_000 * 0.10 + 200 * 0.50 + 500 * 0.01 + 300 * 0.125) / 1e6)
    assert answer == {
        "time": START.isoformat(),
        "kind": "model call",
        "purpose": "answer",
        "model": "claude-haiku-5-5",
        "effort": "high",
        "status": "ok",
        "stop_reason": "end_turn",
        "tokens": {"fresh_input": 1_000, "output": 200, "cache_read": 500, "cache_write": 300},
    }
    assert (check["purpose"], check["effort"]) == ("output check", "low")


def test_the_time_of_a_call_is_in_milliseconds(desk):
    class Slow(FakeClient):
        def create(self, **request):
            time.sleep(0.05)
            return super().create(**request)

    talk = ask(replace(desk, llm=LLM(Slow(reply("Hello.")))), "Hello?")
    assert all(40 < call["milliseconds"] < 40_000 for call in events(talk, "model call"))


def test_no_model_call_is_missing(desk, whole):
    calls = events(whole, "model call")
    spent = desk.llm.spend.unbooked()
    assert len(calls) == len(desk.model.requests) + len(desk.model.checks) == len(spent)
    assert [(call["purpose"], call["cost_usd"]) for call in calls] == [(call["purpose"], pytest.approx(call["cost_usd"])) for call in spent]


def test_a_tool_call_says_what_went_in_what_came_out_and_for_whom(whole):
    lookup, ticket = events(whole, "tool call")
    assert lookup == {
        "time": START.isoformat(),
        "kind": "tool call",
        "tool": "lookup_order",
        "customer": "C-101",
        "input": {"order_id": "48213"},
        "output": ORDER,
        "status": "ok",
    }
    assert ticket["output"] == HIGH and "You took my money twice." in ticket["input"]["summary"]


def test_a_tool_that_fails_is_on_record_with_its_error(desk):
    desk.tools.answers["lookup_order"] = AWAY
    desk.says(wants("lookup_order", order_id="48213"), reply("I can't look it up right now."))
    [call] = events(ask(desk, "Where is 48213?"), "tool call")
    assert (call["status"], call["output"]) == ("failed", AWAY)


def test_a_second_ticket_that_the_model_wants_is_on_record_although_no_tool_has_run(desk):
    desk.says(wants("create_ticket", summary="Export"), wants("create_ticket", summary="Logo"), reply("Your ticket is T-1011."))
    talk = ask(desk, "My export is empty, and my logo is gone.")
    assert [(call["input"], call["output"], call["status"]) for call in events(talk, "tool call")] == [
        ({"summary": "Export"}, TICKET, "ok"),
        ({"summary": "Logo"}, TICKET, "not run"),
    ]
    assert len(desk.tools.calls) == 1


def test_the_input_check_says_what_it_found_and_what_follows(desk):
    signs = {"signs": ["payment", "legal"], "new": ["payment"], "earlier": True}
    desk.tools.answers["create_ticket"] = HIGH
    desk.says(reply(HANDED_OVER))
    decision, _ = events(ask(desk, "You took my money twice. I'm calling my lawyer.", signs), "guardrail decision")
    assert (decision["decision"], decision["reason"]) == ("escalate", "P-13 Legal risk, P-12 Billing dispute")
    assert decision["signs"] == {
        "found": ["legal", "payment"],
        "ticket": "",
        "earlier": True,
        "again": False,
        "new": ["payment"],
        "general": False,
    }
    assert decision["patterns"] == ["legal"], "the lawyer is a plain case, and the money is not"


# --- a person takes over ------------------------------------------------------------------------------


@pytest.mark.parametrize("priority", ["normal", "high"])
def test_each_handover_is_one_escalation(desk, priority):
    desk.tools.answers["create_ticket"] = TICKET | {"priority": priority}
    desk.says(reply("Your ticket is T-1011."))
    [event] = events(ask(desk, "You took my money twice.", DISPUTE), "escalation")
    assert event == {
        "time": START.isoformat(),
        "kind": "escalation",
        "status": "ok",
        "reason": "P-12 Billing dispute",
        "priority": priority,
        "ticket": "T-1011",
    }


def test_so_is_an_urgent_ticket_that_the_model_opens_by_itself(desk):
    desk.tools.answers["create_ticket"] = HIGH
    desk.says(wants("create_ticket", priority="high"), reply(HANDED_OVER))
    talk = ask(desk, "There is an unknown tablet in my list of devices.")
    assert [event["reason"] for event in events(talk, "escalation")] == [NOTICED]
    assert talk.record.escalated and talk.record.tickets[0].reason == NOTICED


def test_a_ticket_that_stays_with_the_agent_is_no_escalation(desk):
    desk.says(wants("create_ticket", priority="normal"), reply("Your ticket is T-1011."))
    talk = ask(desk, "My export is empty.")
    assert len(events(talk, "tool call")) == 1 and events(talk, "escalation") == []


def test_if_nobody_can_be_told_that_is_on_record_as_well(desk):
    desk.tools.answers["create_ticket"] = AWAY
    talk = ask(desk, "You took my money twice.", DISPUTE)
    [failed] = events(talk, "escalation")
    assert (failed["status"], failed["reason"], failed["ticket"]) == ("failed", "P-12 Billing dispute", "")
    assert events(talk, "message out")[0]["text"] == NO_TICKET

    desk.tools.answers["create_ticket"] = HIGH  # our code tries it again with the next message
    desk.says(reply(HANDED_OVER))
    ask(desk, "Hello?", talk=talk)
    assert [(event["status"], event["ticket"]) for event in events(talk, "escalation")] == [("failed", ""), ("ok", "T-1011")]


def test_a_promise_that_nobody_could_be_told_of_is_on_record_as_well(desk):
    desk.tools.answers["create_ticket"] = AWAY
    promise = "I'll pass this on to our team. A person will reply within 2 working days."
    desk.says(reply(promise))
    talk = ask(desk, "Is there an app?")
    [failed] = events(talk, "escalation")
    assert (failed["status"], failed["reason"], failed["priority"]) == ("failed", PROMISED, "normal") and talk.owed
    assert events(talk, "guardrail decision")[1]["answer"] == promise, "the customer never got to read it"
    assert events(talk, "message out")[0]["text"] == NO_TICKET


def test_who_asks_again_about_the_same_thing_is_not_escalated_twice(desk):
    desk.tools.answers["create_ticket"] = HIGH
    desk.says(reply(HANDED_OVER), reply("A person has it already, with ticket T-1011."))
    talk = ask(desk, "You took my money twice.", DISPUTE)
    ask(desk, "I want my money back!", {"signs": ["refund"], "ticket": "T-1011"}, talk=talk)
    last = [event for event in events(talk, "guardrail decision") if event["check"] == "input"][-1]
    assert (last["decision"], last["ticket"], last["reason"]) == ("already escalated", "T-1011", "")
    assert len(events(talk, "escalation")) == 1


# --- what the customer never gets to read ---------------------------------------------------------------


def test_an_answer_that_was_stopped_is_on_record_with_the_reason(desk):
    desk.says(reply("Good news: I have refunded you $200."))
    talk = ask(desk, "Any news?")
    _, decision = events(talk, "guardrail decision")
    assert (decision["check"], decision["decision"], decision["answer"]) == ("output", "stop", "Good news: I have refunded you $200.")
    assert decision["mistakes"] and "promises money" in decision["mistakes"][0]
    assert [event["reason"] for event in events(talk, "escalation")] == [STOPPED.name]
    assert events(talk, "message out")[0]["text"] == in_our_words(TICKET)


def test_what_looked_wrong_at_first_is_on_record_even_if_the_answer_goes_out(desk):
    """If the longer look was wrong, this is the only hint."""
    desk.model.mistakes += [[{"passage": "You will love it.", "kind": "money", "why": "It hints at a gift.", "wrong": True}], []]
    desk.says(reply("You will love it."))
    _, decision = events(ask(desk, "Is there an app?"), "guardrail decision")
    assert (decision["decision"], decision["mistakes"], decision["doubts"]) == ("clear", [], ["promises money: 'You will love it.'"])


def test_an_answer_that_could_not_be_checked_is_on_record_as_well(desk):
    desk.model.mistakes += [reply("", stop_reason="max_tokens")]
    desk.says(reply("Hello."))
    _, decision = events(ask(desk, "Hello?"), "guardrail decision")
    assert (decision["decision"], decision["answer"]) == ("stop", "Hello.") and "could not be checked" in decision["mistakes"][0]


def test_an_answer_that_could_not_be_saved_is_no_message_out(desk, monkeypatch):
    """The customer reads an error instead. So the trace must not say that they got an answer."""
    save = desk.memory.save

    def fail(record):
        if record.messages[-1].sender == "agent":
            raise sqlite3.OperationalError("database is locked")
        save(record)

    monkeypatch.setattr(desk.memory, "save", fail)
    desk.says(reply("Hello."))
    talk = desk.open("chat", "tom")
    with pytest.raises(sqlite3.OperationalError):
        talk.reply("Hello?")
    assert in_short(events(talk)[-1]) == "guardrail decision: output, clear"


def test_an_answer_that_promises_a_person_leads_to_a_ticket(desk):
    desk.says(reply("I'll pass this on to our team. A person will reply within 2 working days."))
    talk = ask(desk, "Is there an app?")
    assert [in_short(event) for event in events(talk)][-3:] == [
        "guardrail decision: output, open a ticket",
        "tool call: create_ticket, ok",
        "message out",
    ]


# --- if something fails ------------------------------------------------------------------------------------


def test_what_happened_before_a_failure_is_on_record_and_the_trace_goes_on(desk):
    desk.says(wants("lookup_order", order_id="48213"), RuntimeError("no internet"))
    talk = desk.open("chat", "tom")
    with pytest.raises(RuntimeError):
        talk.reply("Where is 48213?")
    *before, last = events(talk)
    assert (last["kind"], last["purpose"], last["status"], last["error"]) == ("model call", "answer", "failed", "no internet")
    assert "cost_usd" not in last and before[-1]["tool"] == "lookup_order", "nobody paid for the call that failed"
    desk.says(reply("It is active."))
    ask(desk, "Hello?", talk=talk)
    assert [event["text"] for event in events(talk, "message in", "message out")] == ["Where is 48213?", "Hello?", "It is active."]


def test_if_there_is_no_budget_the_trace_says_why_nobody_answered(desk, monkeypatch):
    monkeypatch.setattr("supportorbit.spend.STOP_AT", 0)
    talk = desk.open("chat", "tom")
    with pytest.raises(RuntimeError):
        talk.reply("Hello?")
    assert "No more model calls" in events(talk)[-1]["error"]


def test_a_file_that_cannot_be_used_costs_nobody_their_answer(desk, tmp_path, caplog):
    (tmp_path / "broken.db").write_text("This is no database. " * 100, encoding="utf-8")
    desk.says(reply("Hello."))
    talk = replace(desk, traces=Traces(tmp_path / "broken.db")).open("chat", "tom")
    assert talk.reply("Hello?").text == "Hello."
    assert f"{talk.trace.id}: this event is missing in the trace: message in. file is not a database" in caplog.messages


def test_a_file_that_another_program_has_locked_keeps_nobody_waiting_for_long(desk, tmp_path, caplog):
    trace = desk.traces.begin("V-01", desk.clock)
    with closing(sqlite3.connect(tmp_path / "app.db", isolation_level=None)) as other:
        other.execute("BEGIN IMMEDIATE")
        begun = time.perf_counter()
        trace.add("message in", text="Hello")
        assert 0.3 < time.perf_counter() - begun < 3
    assert f"{trace.id}: this event is missing in the trace: message in. database is locked" in caplog.messages


def test_each_event_is_saved_before_the_next_thing_happens(desk, monkeypatch):
    """If the program crashes, everything up to then is there."""
    seen, call = [], desk.tools.call

    def look(*args):
        seen.extend(in_short(event) for event in events(talk))
        return call(*args)

    monkeypatch.setattr(desk.tools, "call", look)
    desk.says(wants("lookup_order"), reply("It is active."))
    talk = desk.open("chat", "tom")
    talk.reply("Where is 48213?")
    assert seen[0] == "message in" and seen[-1] == "model call: answer, ok"


# --- what stays out of it -----------------------------------------------------------------------------------


def test_secrets_and_older_mails_stay_out_of_the_file(desk, tmp_path):
    desk.says(wants("create_ticket", summary="Cannot log in"), reply("Your ticket is T-1011."))
    quote = f"On 30 Dec 2026 at 10:00, Tallybrindle <{OUR_ADDRESS}> wrote:\n> Your account will be closed."
    talk = ask(desk, f"My password is Blue-Otter-19 and it does not work.\n\n{quote}", DISPUTE, by="tom.reyes@example.com")
    assert events(talk, "message in")[0]["text"] == "My password is [password removed] and it does not work."
    file = (tmp_path / "app.db").read_bytes()
    assert b"does not work" in file and b"Blue-Otter" not in file and b"will be closed" not in file


def test_the_prompts_are_not_in_there(desk, whole, tmp_path):
    """They are long, they stand in git, and every call would repeat them."""
    file = (tmp_path / "app.db").read_bytes().decode(errors="ignore")
    assert whole.system[:60] not in file and "Tom Reyes is writing, in the chat." not in file


# --- the connection to the model -----------------------------------------------------------------------------


def test_all_conversations_share_one_connection(desk, monkeypatch):
    made = []
    monkeypatch.setenv("ANTHROPIC_API_KEY", "a key")
    monkeypatch.setattr("supportorbit.llm.anthropic.Anthropic", lambda **options: made.append(options) or FakeClient(*[reply()] * 2))
    shared = LLM()
    for number in range(2):
        llm = TracedLLM(shared, desk.traces.begin(f"V-{number}", desk.clock))
        llm.create(purpose="answer", system="s", messages=[{"role": "user", "content": "Hello"}])
    assert len(made) == 1


# --- the command ----------------------------------------------------------------------------------------------


@pytest.fixture
def export(tmp_path, monkeypatch, capsys):
    """Runs the command. Returns what stands in the file, and what the command says."""
    monkeypatch.setattr("supportorbit.config.APP_DB", tmp_path / "app.db")
    monkeypatch.setattr("supportorbit.config.ROOT", tmp_path)
    monkeypatch.setattr("supportorbit.config.TRACE_DIR", tmp_path / "var" / "traces")

    def export(name):
        main(["trace", name])
        said = capsys.readouterr().out.strip()
        return json.loads((tmp_path / said.rpartition(" ")[2]).read_text(encoding="utf-8")), said

    return export


def test_the_command_saves_a_whole_conversation_as_json(desk, whole, export):
    trace, said = export("V-01")
    assert said == f"38 events, saved in var/traces/{whole.trace.id}.json"
    assert list(trace) == ["trace", "events"] and trace["trace"] == whole.trace.id and trace["events"] == events(whole)
    assert all(list(event)[:2] == ["time", "kind"] and event["kind"] in get_args(Kind) for event in trace["events"])


def test_the_times_say_when_something_happened_in_utc(desk, export):
    desk.says(reply("Hello."), reply("Hello."))
    talk = ask(desk, "Hello?")
    desk.clock.now = (desk.clock.now + timedelta(minutes=5)).astimezone(timezone(timedelta(hours=5.5)))  # a clock in India
    ask(desk, "Hello?", talk=talk)
    trace, _ = export(talk.trace.id)
    assert [event["time"] for event in trace["events"] if event["kind"] == "message in"] == ["2026-12-31T09:30:00+00:00", "2026-12-31T09:35:00+00:00"]


def test_every_language_stays_readable(desk, export, tmp_path):
    desk.says(reply("Grüße aus München, 👋"))
    talk = ask(desk, "Für wen ist das? 😀")
    trace, _ = export("V-01")
    assert trace["events"][0]["text"] == "Für wen ist das? 😀" and trace["events"][-1]["text"] == "Grüße aus München, 👋"
    file = (tmp_path / "var" / "traces" / f"{talk.trace.id}.json").read_text(encoding="utf-8")
    assert '\n      "text": "Für wen ist das? 😀"\n' in file, "on a line of its own, and not as F\\u00fcr"


def test_a_number_that_nobody_has_gets_an_explanation(export):
    with pytest.raises(SystemExit, match="There is no trace of V-99. Our log shows the number of each conversation."):
        export("V-99")


def test_a_file_that_cannot_be_read_gets_an_explanation(export, tmp_path):
    (tmp_path / "app.db").write_text("This is no database. " * 100, encoding="utf-8")
    with pytest.raises(SystemExit, match="app.db cannot be read. file is not a database"):
        export("V-01")


def test_so_does_one_that_breaks_off_in_the_middle(desk, export, monkeypatch):
    def fail(*_):
        raise sqlite3.DatabaseError("database disk image is malformed")

    desk.traces.begin("V-01", desk.clock).add("message in", text="Hello")
    monkeypatch.setattr(Traces, "export", fail)
    with pytest.raises(SystemExit, match="app.db cannot be read. database disk image is malformed"):
        export("V-01")


def test_a_result_that_cannot_be_saved_gets_an_explanation(desk, export, tmp_path):
    trace = desk.traces.begin("V-01", desk.clock)
    trace.add("message in", text="Hello")
    (tmp_path / "var" / "traces" / f"{trace.id}.json").mkdir(parents=True)
    with pytest.raises(SystemExit, match="The trace cannot be saved."):
        export("V-01")


def test_if_several_conversations_have_the_number_the_command_asks_which_one(desk, export):
    traces = [desk.traces.begin("V-07", desk.clock) for _ in range(6)]  # with two of them, the right order could be chance
    for trace in traces:
        trace.add("message in", text=f"Hello from {trace.id}")
    with pytest.raises(SystemExit, match=f"Several conversations had this number. Choose one of them: {', '.join(trace.id for trace in traces)}"):
        export("V-07")
    assert [event["text"] for event in export(traces[2].id)[0]["events"]] == [f"Hello from {traces[2].id}"]
