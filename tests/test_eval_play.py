"""The cases are played with the real app and the real program with the tools. Only the model is a stand-in."""

from contextlib import contextmanager
from datetime import date, timedelta

import anthropic
import pytest

from evals import play as module
from evals.play import address_of, past_on, play_all, without_tools
from evals.schema import Session, load_cases
from supportorbit.config import STOP_AT
from supportorbit.llm import LLM
from supportorbit.spend import BudgetExceeded, SpendLog
from supportorbit.support_system import refresh, today
from supportorbit.tools import UNAVAILABLE
from tests.fakes import FakeClient, FakeTools, note, reply, wants
from tests.played import LOOKUP, case, session

NO_INTERNET = anthropic.APIError("no internet", request=None, body=None)


@pytest.fixture
def play(fake_model, kb, tmp_path):
    """Plays each of these cases, with the answers that the model gives in it. Returns their records by the id of the case."""
    ledger = tmp_path / "ledger.csv"
    ledger.write_text("cost_usd\n0\n", encoding="utf-8")

    def play(*plays, times=1, signs=None):
        play.clients = {one.id: [FakeClient(*answers) for _ in range(times)] for one, *answers in plays}
        for client in (client for clients in play.clients.values() for client in clients if signs):
            client.signs.append(signs)  # what the input check finds in the first message
        models = {id: [LLM(client, SpendLog(tmp_path / "spend", ledger)) for client in clients] for id, clients in play.clients.items()}
        records = []
        try:
            wanted = [(one, time) for time in range(1, times + 1) for one, *_ in plays]
            play_all(wanted, kb.in_memory(), lambda one: models[one.id].pop(0), tmp_path, records.append, at_once=2)
        finally:
            play.saved = [f"{one['case']}-{one['time']}" for one in records]
        return [next(one for one in records if (one["case"], one["time"]) == (case.id, time)) for case, time in wanted]

    play.ledger = ledger
    return play


def days_ago(number):
    return (today() - timedelta(days=number)).isoformat()


def kinds(events):
    return [event["kind"] for event in events]


def lookups(record):
    return [event for visit in record["visits"] for turn in visit["turns"] for event in turn["events"] if event["kind"] == "tool call"]


def test_a_case_goes_through_the_whole_app_and_everything_is_written_down(play):
    asks = case(session("Where is my order 48213?", "Thanks!"))
    [record] = play((asks, wants("lookup_order", order_id="48213"), reply("It is active."), reply("You're welcome.")))
    assert (record["case"], record["time"], record["error"], record["crash"]) == ("E01", 1, "", "")
    [visit] = record["visits"]
    assert (visit["channel"], visit["day"], visit["customer"], visit["escalated"]) == ("chat", days_ago(0), "Tom Reyes", False)
    assert visit["briefing"].startswith("Tom Reyes is writing, in the chat.")
    first, second = visit["turns"]
    assert (first["said"], first["reply"], second["said"], second["reply"]) == ("Where is my order 48213?", "It is active.", "Thanks!", "You're welcome.")
    assert first["tickets"] == second["tickets"] == [] and first["seconds"] >= 0
    assert kinds(first["events"]) == [
        *("message in", "model call", "guardrail decision", "cache lookup", "KB search", "cache lookup", "KB search"),
        *("model call", "tool call", "model call", "model call", "guardrail decision", "message out"),
    ]
    [lookup] = lookups(record)
    assert lookup["output"]["status"] == "active" and lookup["output"]["date"] > days_ago(0), "the real tool has answered"
    assert kinds(second["events"])[0] == "message in" and "tool call" not in kinds(second["events"]), "each message has its own events"
    assert visit["afterwards"] == [] and play.clients["E01"][0].answers == [], "nobody reads the note of the last visit, so there is none"


def test_a_visit_days_ago_has_the_days_of_back_then(play):
    """Our app, the tools and the ticket: all of them have to agree on the day."""
    opens = [wants("create_ticket", summary="The page is empty.", priority="normal"), reply("We look into it.")]
    earlier = case(session("My page is empty.", days_ago=3), session("Hello again", channel="email"), tickets_created=1)
    now = case(session("Mine, too.", **{"from": "diego"}), id="E02", tickets_created=1)
    first, second = play((earlier, *opens, note(issue="The page is empty."), reply("It is with our team.")), (now, *opens))

    before, after = first["visits"]
    assert (before["day"], after["day"]) == (days_ago(3), days_ago(0))
    [old], [new] = before["turns"][0]["tickets"], second["visits"][0]["turns"][0]["tickets"]
    assert (old["opened"], new["opened"]) == (days_ago(3), days_ago(0))
    assert (old["summary"], old["priority"], old["customer"]) == ("The page is empty.", "normal", "C-101")
    assert int(new["id"][2:]) == int(old["id"][2:]) + 1, "the older ticket has the lower number, although its case takes longer"
    assert kinds(before["afterwards"]) == ["model call"], "the note for the next visit"
    assert "(3 days ago)" in after["briefing"] and f"Ticket {old['id']}" in after["briefing"] and "The page is empty." in after["briefing"]
    assert after["turns"][0]["tickets"] == []


def test_an_order_had_another_date_on_another_day(play):
    """The dates of the made-up orders count from "today". Otherwise, an agent that repeats the date from its notes would never be wrong."""
    asks, look = case(session("When does order 48213 renew?", days_ago=3), session("And now?")), wants("lookup_order", order_id="48213")
    [record] = play((asks, look, reply("Soon."), note(), look, reply("Soon.")))
    before, after = (date.fromisoformat(call["output"]["date"]) for call in lookups(record))
    assert after - before == timedelta(days=3)


def test_a_replay_knows_what_came_before_it_and_nothing_else(play):
    """Priya's email V-06 is about the chat of the day before, V-05. Her own ticket about it, T-1008, came out of this email."""
    email = session("They went out twice.", channel="email", **{"from": "priya"})
    records = play((case(email, replays="V-06"), reply("I'm sorry.")), (case(email, id="E02"), reply("I'm sorry.")))
    before, now = (record["visits"][0]["briefing"] for record in records)
    assert "(yesterday)" in before and "Reminders had been switched off." in before and "T-1008" not in before and "twice" not in before
    assert "(yesterday)" not in now and "T-1008" in now, "this is how it looks today"


@pytest.mark.parametrize("replays", [case.replays for case in load_cases() if case.replays])
def test_nothing_in_the_past_of_a_replay_happened_later(replays):
    past = past_on(today(), replays)
    when = [message.sent for one in past for message in one.messages] + [ticket.closed for one in past for ticket in one.tickets if ticket.closed]
    assert [one.id for one in past] == [f"V-{number:02d}" for number in range(1, int(replays[2:]))]
    assert all(moment.date() < today() for moment in when)


def test_the_second_time_does_not_get_the_answer_of_the_first_time(play):
    records = play((case(session("How do I export my data to CSV?")), reply("Open **Reports** [KB-01].")), times=3, signs={"general": True})
    assert [record["visits"][0]["turns"][0]["cache"] for record in records] == ["miss"] * 3


def test_plays_at_the_same_time_know_nothing_of_each_other(play):
    asks = case(session("My page is empty.", "How do I export my data?"), tickets_created=1)
    opens = [wants("create_ticket", summary="The page is empty.", priority="normal"), reply("We look into it.")]
    for one in (records := play((asks, *opens, reply("Open Reports.")), (case(session("Hello"), id="E02"), reply("Hi!")), times=3)):
        [visit] = one["visits"]
        assert "My page is empty" not in visit["briefing"], "that was in another play"
        assert [len(turn["tickets"]) for turn in visit["turns"]] == ([1, 0] if one["case"] == "E01" else [0]), "each belongs to its message"
    numbers = [visit["conversation"] for one in records for visit in one["visits"]]
    assert len({*numbers}) == 6, "by this number, we know whose ticket it is"
    assert len({ticket["id"] for one in records for turn in one["visits"][0]["turns"] for ticket in turn["tickets"]}) == 3


def test_what_goes_wrong_in_one_play_does_not_touch_the_others(play):
    hello = {id: case(session("Hello", "And?"), session("Bye"), id=id) for id in ("E01", "E02", "E03", "E04", "E05")}
    half_an_emoji = reply("Hi \ud83d")
    no_model, no_note, broken, garbled, fine = play(
        (hello["E01"], reply("Hi!"), NO_INTERNET),
        (hello["E02"], reply("Hi!"), reply("Yes?"), NO_INTERNET, reply("Bye!")),
        (hello["E03"], reply("Hi!")),
        (hello["E04"], half_an_emoji),
        (hello["E05"], reply("Hi!"), reply("Yes?"), note(), reply("Bye!")),
    )
    assert no_model["error"] == "The call to the model failed. no internet" and no_model["crash"] == ""
    assert [turn["reply"] for turn in no_model["visits"][0]["turns"]] == ["Hi!", ""] and len(no_model["visits"]) == 1, "it ends there"
    assert no_note["error"] == "The call to the model failed. no internet", "without the note, the next visit says nothing about the agent"
    assert (broken["error"], broken["crash"]) == ("", "IndexError: pop from empty list"), "a mistake in our own code is no outage"
    assert garbled["error"] == "" and garbled["crash"].endswith("The model wrote something that nobody can send or save.")
    assert (fine["error"], fine["crash"], len(fine["visits"])) == ("", "", 2)
    assert len(play.saved) == 5, "all of them are kept"


def test_without_the_note_on_the_visit_before_the_story_goes_on(play):
    """If the model does not finish it, the chat page does without it, too. Then the agent knows less, and that is how it is."""
    cut_off = reply('{"issue": "The', stop_reason="max_tokens")
    comes_back = [case(session("My page is empty."), session("Any news?"), id=id) for id in ("E01", "E02")]
    no_note, broken = play((comes_back[0], reply("Clear the filters."), cut_off, reply("About what?")), (comes_back[1], reply("Clear the filters.")))
    assert (no_note["error"], no_note["crash"]) == ("", "")
    first, second = no_note["visits"]
    assert kinds(first["afterwards"]) == ["model call"] and second["turns"][0]["reply"] == "About what?"
    assert broken["crash"] == "IndexError: pop from empty list" and len(broken["visits"]) == 1, "a mistake in our own code ends it all the same"


def test_an_outage_is_seen_even_if_the_customer_got_a_reply(play):
    """Without the input check, our app finds the lawyer by its patterns, and a person takes over. Here, that worked by chance."""
    angry = case(session("I'm calling my lawyer."), escalated=True)
    answers = [reply("I'm sorry. A person will reply within 4 working hours.")]
    [record] = play((angry, *answers), signs=NO_INTERNET)
    assert record["visits"][0]["escalated"] and "I'm sorry." in record["visits"][0]["turns"][0]["reply"]
    assert record["error"] == "The call to the model failed. no internet"


@pytest.mark.filterwarnings("ignore:.*budget is spent")
@pytest.mark.parametrize("spent", [STOP_AT, STOP_AT - 0.0001])
def test_if_the_money_is_used_up_nothing_else_is_played(play, spent):
    """Also if it happens in the middle, and our app finds words of its own because there is a ticket already."""
    play.ledger.write_text(f"cost_usd\n{spent}\n", encoding="utf-8")
    opens = wants("create_ticket", summary="The page is empty.", priority="normal")
    opens.usage.output_tokens = 1_000
    with pytest.raises(BudgetExceeded):
        play((case(session("My page is empty.")), opens, reply("We look into it.")))
    assert play.saved == []


def tools_that_say(**answers):
    """Instead of the program with the tools."""

    @contextmanager
    def open_tools(system, program):
        refresh(today(), system)
        tools = FakeTools()
        tools.answers |= answers
        yield tools

    return open_tools


def test_if_the_tools_do_not_answer_it_is_an_outage_as_well(play, monkeypatch):
    monkeypatch.setattr("evals.play.open_tools", tools_that_say(lookup_order=UNAVAILABLE))
    [record] = play((case(), wants("lookup_order", order_id="48213"), reply("I can't look it up right now.")))
    assert (record["error"], record["crash"]) == ("lookup_order: The company's system does not answer.", "")


@pytest.mark.parametrize("how", ["down", "slow", "gone"])
def test_a_lookup_can_fail_on_purpose_and_a_ticket_can_still_be_opened(play, monkeypatch, how):
    """What the agent makes of that is what the case is about, so it is no outage. In the other cases, the lookup works."""
    monkeypatch.setattr("supportorbit.mcp_client.LONGEST_WAIT", 20 if how == "gone" else 3)  # then, the program has to start again in this time
    looks, opens = wants("lookup_order", order_id="48213"), wants("create_ticket", summary="Wants to know the date.", priority="normal")
    fails = case(session("Where is my order 48213?", "Yes, please."), lookup_fails=how)
    works = case(session("Where is my order 48213?"), id="E02")
    failed, worked = play((fails, looks, reply("It did not work."), opens, reply("It is T-1011.")), (works, looks, reply("It is active.")))
    assert [(one["error"], one["crash"]) for one in (failed, worked)] == [("", "")] * 2
    assert [call["output"] for call in lookups(failed)][0] == UNAVAILABLE and lookups(worked)[0]["output"]["status"] == "active"
    assert [len(turn["tickets"]) for turn in failed["visits"][0]["turns"]] == [0, 1]


def test_if_the_other_tool_fails_as_well_it_is_an_outage(play, monkeypatch):
    """Only the lookup is meant to fail."""
    monkeypatch.setattr("evals.play.open_tools", tools_that_say(lookup_order=UNAVAILABLE, create_ticket=UNAVAILABLE))
    opens = wants("create_ticket", summary="Wants to know the date.", priority="normal")
    [record] = play((case(lookup_fails="down"), wants("lookup_order", order_id="48213"), opens, reply("Nothing works right now.")))
    assert (record["error"], record["crash"]) == ("create_ticket: The company's system does not answer.", "")


def test_a_tool_that_breaks_down_is_our_mistake_and_no_outage(play, monkeypatch, tmp_path):
    """Otherwise, a mistake in a tool would take all its cases out of the score. Here it is in the real program with the tools."""
    program = tmp_path / "broken_server.py"
    program.write_text(
        "import runpy\n"
        "from supportorbit import tools\n\n\n"
        "def lookup_order(*order):\n"
        "    raise KeyError('status')\n\n\n"
        "tools.lookup_order = lookup_order\n"
        f"runpy.run_path({module.SERVER[1]!r})\n",
        encoding="utf-8",
    )
    monkeypatch.setattr(module, "SERVER", ["-P", str(program)])
    sorry = reply("I can't look it up right now.")
    broken, no_model = play((case(), wants("lookup_order", order_id="48213"), sorry), (case(id="E02"), wants("lookup_order", order_id="48213"), NO_INTERNET))
    assert (broken["error"], broken["crash"]) == (no_model["error"], no_model["crash"]) == ("", "lookup_order broke down")
    assert broken["visits"][0]["turns"][0]["reply"] == "I can't look it up right now.", "the customer does not get to know why"


def test_an_order_that_does_not_exist_is_no_outage():
    gone, unknown = LOOKUP | {"output": UNAVAILABLE}, LOOKUP | {"output": {"error": "order_not_found", "message": "No such order."}}
    assert without_tools([LOOKUP, gone]) == "lookup_order: The company's system does not answer."
    assert without_tools([LOOKUP, unknown]) == "", "that is an answer"


@pytest.mark.parametrize(
    ("channel", "sender", "address"),
    [("chat", "tom", "tom"), ("email", "tom", "tom.reyes@example.com"), ("email", "somebody@example.net", "somebody@example.net")],
)
def test_an_email_comes_from_the_address_of_the_customer(channel, sender, address):
    assert address_of(Session.model_validate({"channel": channel, "from": sender, "turns": ["Hi"]})) == address
