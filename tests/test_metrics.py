"""The numbers for the support lead, counted in small databases where we know beforehand what has to come out."""

from dataclasses import replace
from datetime import UTC, date, datetime, timedelta

import pytest

from evals.schema import load_cases
from supportorbit.history import made_up_past
from supportorbit.memory import Memory, Message, Record, Ticket
from supportorbit.metrics import Share, count
from supportorbit.synthetic import load
from supportorbit.tracing import Traces
from tests.fakes import Clock, note, reply, wants

NOW = datetime(2026, 12, 31, 9, 30, tzinfo=UTC)
TOM, PRIYA, MARCUS, LENA, HANNAH, STRANGER = "C-101", "C-102", "C-103", "C-104", "C-107", "unverified: ann@example.com"
ORDINARY = Ticket("T-1011", "normal", NOW)
FOR_A_PERSON = Ticket("T-1012", "high", NOW, reason="P-12 Billing dispute")

WORKED, FAILED, NOT_RUN = (("tool call", {"tool": "lookup_order", "status": status}) for status in ("ok", "failed", "not run"))
HIT, MISS = (("cache lookup", {"cache": "answer", "result": result}) for result in ("hit", "miss"))
SEARCH_HIT = ("cache lookup", {"cache": "search", "result": "hit"})
PAID, BROKEN = ("model call", {"status": "ok", "cost_usd": 0.002}), ("model call", {"status": "failed"})


@pytest.fixture
def memory(tmp_path):
    memory = Memory(tmp_path / "memory.db")
    for customer in load(NOW.date()).customers:
        memory.add_customer(customer)
    return memory


@pytest.fixture
def traces(tmp_path):
    return Traces(tmp_path / "app.db")


def after(seconds: float) -> datetime:
    return NOW + timedelta(seconds=seconds)


def talk(memory, customer, *steps, channel="chat", source="live", ends=True) -> Record:
    """A conversation that begins now. Each step is the number of seconds since then, and who wrote or which ticket was opened."""
    record = memory.start(customer, channel, source, "Hello", NOW)
    for seconds, step in steps:
        if isinstance(step, Ticket):
            record.tickets.append(replace(step, opened=after(seconds)))
            record.escalated = record.escalated or bool(step.reason)
        else:
            record.messages.append(Message(step, "Words", after(seconds)))
    if ends:
        memory.end(record, after(3600))
    else:
        memory.save(record)
    return record


def leave_a_trace(traces, conversation: str, *events, begins=NOW) -> None:
    """Between two events, two minutes go by."""
    clock = Clock(begins)
    trace = traces.begin(conversation, clock)
    trace.add("message in")
    for kind, data in events:
        clock.now += timedelta(minutes=2)
        trace.add(kind, **data)


def test_every_number_of_a_small_database(memory, traces):
    talks = [
        talk(memory, TOM, (4, "agent"), (60, "customer"), (66, "agent")),  # resolved
        talk(memory, PRIYA, (10, "agent")),  # resolved
        talk(memory, STRANGER, (2, FOR_A_PERSON), (5, "agent"), channel="email"),  # escalated
        talk(memory, MARCUS, (5, ORDINARY), (30, FOR_A_PERSON), (33, "agent")),  # escalated
        talk(memory, TOM, (3, replace(ORDINARY, id="T-1010")), (6, "agent"), channel="email"),  # open, because a ticket is waiting
        talk(memory, LENA, (4, "agent"), (70, "customer")),  # open, because nobody answered the last message
        talk(memory, HANNAH, (7, replace(ORDINARY, id="T-1009")), (8, FOR_A_PERSON), (9, "agent"), ends=False),  # still going on
    ]
    events = [[MISS, SEARCH_HIT, PAID, PAID], [HIT, PAID], [WORKED, PAID], [WORKED, WORKED, NOT_RUN], [FAILED, WORKED, PAID, BROKEN], [MISS], [HIT, FAILED, PAID]]
    for record, happened in zip(talks, events, strict=True):
        leave_a_trace(traces, record.id, *happened)
    numbers = count(memory, traces, "live", after(3600))
    assert (numbers.chats, numbers.emails, numbers.running) == (4, 2, 1)
    assert (numbers.resolved, numbers.escalated, numbers.open) == (Share(2, 6), Share(2, 6), Share(2, 6))
    assert numbers.until_resolved == [timedelta(seconds=66), timedelta(seconds=10)], "up to the last answer, and not up to the end"
    assert numbers.until_handoff == [timedelta(seconds=2), timedelta(seconds=30)], "an ordinary ticket is no handoff"
    assert (numbers.traced, numbers.tool_calls, numbers.cache) == (6, Share(4, 5), Share(1, 3))
    assert numbers.cost == pytest.approx(5 * 0.002)
    assert [(one.ticket.id, one.talk.id, one.talk.name) for one in numbers.escalations] == [
        ("T-1012", "V-04", "Marcus Webb"),
        ("T-1012", "V-07", "Hannah Cole"),
        ("T-1012", "V-03", ""),
    ], "the newest first, and also from a conversation that still goes on"
    assert [ticket.id for ticket in numbers.others] == ["T-1009", "T-1011", "T-1010"], "the agent stayed in charge"


def test_it_counts_since_the_first_conversation_that_is_over(memory, traces):
    assert count(memory, traces, "live", NOW).since is None
    for customer, hours, ends in ((TOM, 3, False), (PRIYA, 2, True), (MARCUS, 1, True)):
        record = memory.start(customer, "chat", "live", "Hello", NOW - timedelta(hours=hours))
        if ends:
            memory.end(record, NOW)
    assert count(memory, traces, "live", NOW).since == NOW - timedelta(hours=2)


def test_each_source_is_counted_by_itself_and_the_made_up_past_never_is(memory, traces):
    memory.set_history(made_up_past(load(date(2026, 12, 31))), last_number=11)
    for customer, source in ((TOM, "live"), (TOM, "test"), (PRIYA, "test"), (TOM, "replay"), (PRIYA, "replay"), (LENA, "replay")):
        leave_a_trace(traces, talk(memory, customer, (1, "agent"), source=source).id, WORKED)
    counted = {source: count(memory, traces, source, after(3600)) for source in ("live", "test", "replay")}
    assert {source: numbers.resolved for source, numbers in counted.items()} == {"live": Share(1, 1), "test": Share(2, 2), "replay": Share(3, 3)}
    assert {source: numbers.tool_calls.whole for source, numbers in counted.items()} == {"live": 1, "test": 2, "replay": 3}
    assert not any(numbers.escalations for numbers in counted.values()), "a person took over four times in the made-up past"


def test_a_conversation_counts_after_a_day_of_silence_even_if_nobody_has_noticed_it_before(memory, traces):
    talk(memory, TOM, (7, "agent"), ends=False)
    assert [(numbers.running, numbers.resolved) for numbers in (count(memory, traces, "live", after(hours * 3600)) for hours in (23, 25))] == [
        (1, Share(0, 0)),
        (0, Share(1, 1)),
    ]
    assert count(memory, traces, "live", after(25 * 3600)).until_resolved == [timedelta(seconds=7)], "the day of silence is not part of it"


def test_a_second_handover_is_another_line_in_the_list_but_the_same_conversation(memory, traces):
    talk(memory, TOM, (5, FOR_A_PERSON), (6, "agent"), (50, "customer"), (55, replace(FOR_A_PERSON, id="T-1013", reason="P-13 Legal risk")), (57, "agent"))
    numbers = count(memory, traces, "live", after(3600))
    assert (numbers.escalated, numbers.until_handoff) == (Share(1, 1), [timedelta(seconds=5)])
    assert [one.ticket.id for one in numbers.escalations] == ["T-1013", "T-1012"]


def test_a_conversation_without_a_trace_counts_but_says_nothing_about_tools_cache_and_costs(memory, traces):
    talk(memory, TOM, (1, "agent"))
    leave_a_trace(traces, talk(memory, PRIYA, (1, "agent")).id, WORKED, PAID)
    numbers = count(memory, traces, "live", after(3600))
    assert (numbers.resolved, numbers.traced, numbers.tool_calls) == (Share(2, 2), 1, Share(1, 1))


@pytest.mark.parametrize("minutes", [-5, 5])
def test_a_trace_from_another_memory_does_not_count_although_it_has_the_same_number(memory, traces, minutes):
    """Somebody has put the memory away and begun with an empty one. Or they have taken the old one out again."""
    record = talk(memory, TOM, (1, "agent"))
    leave_a_trace(traces, record.id, FAILED, FAILED, begins=NOW + timedelta(minutes=minutes))
    leave_a_trace(traces, record.id, WORKED, begins=after(0.02))
    numbers = count(memory, traces, "live", after(3600))
    assert (numbers.traced, numbers.tool_calls) == (1, Share(1, 1))


def test_what_our_agent_writes_down_is_what_the_numbers_count(desk):
    """The databases above were written by hand. Here, the agent writes them."""
    desk.model.signs = [{"general": True}, {}, {}, {}, {"signs": ["refund"]}, {"general": True}]
    desk.says(reply("Press **Export** [KB-01]."), note())
    desk.says(wants("lookup_order", order_id="48213"), reply("Your plan is active."), note())
    desk.says(wants("lookup_order", order_id="1"), wants("create_ticket", summary="No invoices.", priority="normal"), reply("It is with our team under T-1011."), note())
    desk.says(reply("You will hear from a person."), note(), note())
    for login, *messages in (("tom", "How do I export my data?"), ("priya", "What about my order?"), ("marcus", "My invoices are gone."), ("lena", "Hello", "Money back!")):
        talk = desk.open("chat", login)
        if login == "marcus":
            desk.tools.answers["lookup_order"] = {"error": "invalid_input"}
        if login == "lena":
            desk.model.answers.insert(0, reply("Hello!"))
        for message in messages:
            talk.reply(message)
        talk.end()
    again = desk.open("chat", "hannah")
    again.reply("How do I export my data?")  # out of the cache
    again.end()
    numbers = count(desk.memory, desk.traces, "live", desk.clock())
    assert (numbers.resolved, numbers.escalated, numbers.open) == (Share(3, 5), Share(1, 5), Share(1, 5))
    assert (numbers.traced, numbers.tool_calls, numbers.cache) == (5, Share(3, 4), Share(1, 2))
    assert [(one.talk.name, one.ticket.reason) for one in numbers.escalations] == [("Lena Fischer", "P-12 Billing dispute")]
    assert numbers.cost > 0


def test_a_problem_that_our_answer_has_solved_is_resolved_and_not_escalated(desk):
    [case] = [case for case in load_cases() if case.id == "E77"]
    [session] = case.sessions
    desk.says(reply("Look in your spam folder."), reply("Good to hear that."), note(solved=True))
    talk = desk.open(session.channel, session.sender)
    for turn in session.turns:
        talk.reply(turn.say)
    talk.end()
    numbers = count(desk.memory, desk.traces, "live", desk.clock())
    assert (numbers.resolved, numbers.escalated, numbers.open) == (Share(1, 1), Share(0, 1), Share(0, 1))
