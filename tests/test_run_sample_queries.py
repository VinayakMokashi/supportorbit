"""The script that sends the six sample queries: the same way in as the chat page, and nothing left out of what it writes down."""

import json
import re
from contextlib import nullcontext
from dataclasses import replace

import pytest

from evals.schema import load_cases
from scripts import run_sample_queries
from scripts.run_sample_queries import CHAT, main, play
from supportorbit.agent import Conversation
from supportorbit.cache import Cache
from supportorbit.config import AGENT_MODEL, ROOT
from supportorbit.kb.index import IndexNotReady
from supportorbit.memory import Memory
from supportorbit.synthetic import load
from tests.fakes import START, TICKET, note, reply, wants

QUERIES = {case.sample_query: case for case in load_cases() if case.sample_query}
EVIDENCE = ROOT / "docs" / "evidence" / "22-sample-queries"


def in_this_order(shown: str, *parts: str) -> bool:
    places = [shown.find(part) for part in parts]
    return -1 not in places and places == sorted(places)


def played(desk, number: int) -> str:
    return "\n\n".join(play(QUERIES[number], desk))


def test_a_query_goes_the_same_way_in_as_a_message_from_the_page(desk, monkeypatch):
    from app import respond  # not at the top: it takes seconds to load

    seen, answer = [], Conversation.reply
    monkeypatch.setattr(Conversation, "reply", lambda talk, text: seen.append((talk.customer_id, talk.channel, text)) or answer(talk, text))
    desk.says(reply("Yes."), reply("Yes."), note())
    respond("What's the status of my order #48213?", None, "chat", "tom", desk)
    played(desk, 2)
    assert seen == [("C-101", "chat", "What's the status of my order #48213?")] * 2


def test_it_shows_every_tool_call_and_what_the_customer_reads(desk):
    desk.says(wants("lookup_order", order_id="48213"), reply("It is active [KB-01].\n\nAnything else?"), note())
    shown = played(desk, 2)
    assert in_this_order(
        shown,
        '## 2. "What\'s the status of my order #48213?"',
        "### Tom Reyes writes in the chat on Thursday, 31 December 2026",
        "What the agent knows from before:\n\n```\nNothing.\n```",
        "The customer writes:\n\n> What's the status of my order #48213?",
        "`lookup_order` was called with:\n\n```\norder_id: 48213\n```",
        'It returned:\n\n```\n{"order_id": "48213", "item": "Plus plan", "status": "active"',
        "The customer reads:\n\n> It is active [KB-01].\n>\n> Anything else?",
        "- Articles that the agent was given: KB-0",
        "- Articles that the answer names: KB-01\n- The same answer for everybody who asks this: no\n- A person takes over: no\n- Ticket: none\n- Stopped by the output check: nothing",
    ), shown
    assert "Our app told the agent" not in shown, "there was nothing to tell"


def test_it_shows_two_tool_calls_if_there_were_two(desk):
    desk.says(wants("lookup_order", order_id="48213"), wants("lookup_order", order_id="48377"), reply("Both are active."), note())
    shown = played(desk, 2)
    assert in_this_order(shown, "order_id: 48213", "order_id: 48377", "> Both are active.") and shown.count("It returned:") == 2


def test_it_shows_which_answers_are_for_everybody(desk):
    desk.model.signs = [{"general": True}] * 2
    desk.says(reply("Open Reports."), note(), note())
    fact = "- The same answer for everybody who asks this: "
    assert fact + "yes, and it is new" in played(desk, 1) and fact + "yes, out of the cache" in played(desk, 1)


def test_it_shows_why_a_person_takes_over_and_what_our_check_has_stopped(desk):
    desk.model.signs = [{"signs": ["payment"]}]
    desk.says(reply("Good news: I have refunded you $200."), note())
    shown = played(desk, 6)
    assert "`create_ticket` was called with:\n\n```\nsummary: Why: P-12 Billing dispute" in shown and json.dumps(TICKET) in shown
    assert in_this_order(shown, "`create_ticket` was called with", "Our app told the agent:\n\n```\nFrom our app, not from the customer: a person", "The customer reads")
    assert "- A person takes over: P-12 Billing dispute\n- Ticket: T-1011\n- Stopped by the output check: " in shown
    assert "nothing" not in shown.split("Stopped by the output check: ")[1] and "> Good news" not in shown


def test_it_shows_if_a_tool_fails(desk):
    desk.tools.answers["lookup_order"] = {"error": "unavailable"}
    desk.says(wants("lookup_order", order_id="48213"), reply("I cannot see it right now."), note())
    assert 'It failed:\n\n```\n{"error": "unavailable"}' in played(desk, 2)


def test_the_email_goes_on_from_a_chat_that_has_really_taken_place(desk):
    """The made-up past has a note about the same chat, written by hand. With that one, we would not know whether the agent remembers."""
    desk.says(reply("Clear the filters."), wants("create_ticket"), reply("Your ticket is T-1011."), reply("You're welcome."))
    desk.says(note(issue="Every column is there, but no invoice."), reply("It is with our team under T-1011."), note())
    chat, email = played(desk, 4).split("### Tom Reyes writes an email on Thursday, 31 December 2026")
    assert in_this_order(
        chat,
        '## 4. "Following up on my chat from yesterday about the export issue."',
        "### Tom Reyes writes in the chat on Wednesday, 30 December 2026",
        "Nothing.",
        "> Hi, I'm trying to export last year's invoices to CSV for my accountant, but the file comes out empty.",
        "> Clear the filters.",
        "> I cleared the filters and tried twice more. There's only the header row, no invoices.",
        "> Your ticket is T-1011.",
        "> OK, thank you.",
        "> You're welcome.",
    ), chat
    assert in_this_order(
        email,
        '<note from="Wednesday, 30 December 2026 (yesterday)" channel="chat" ended="something was still open">',
        "Every column is there, but no invoice.",
        "Ticket T-1011, opened on Wednesday, 30 December 2026 (yesterday)",
        "> Following up on my chat from yesterday about the export issue.",
        "> It is with our team under T-1011.",
    ), email
    assert "T-1010" not in email and "accountant" not in email, "that is the note that we wrote by hand"
    knew = desk.model.requests[-2]["messages"][0]["content"]
    assert "Every column is there, but no invoice." in knew and "T-1010" not in knew, "the page shows what the model has got"


def test_nobody_but_tom_loses_a_part_of_the_past(desk):
    desk.says(*[reply("Yes.")] * 3, note(), reply("Yes."), note())
    played(desk, 4)
    past = {talk.id for person in range(101, 109) for talk in desk.memory.conversations(f"C-{person}", "history")}
    assert past == {f"V-{number:02d}" for number in range(1, 11)} - {CHAT}


# --- the whole run ------------------------------------------------------------


@pytest.fixture
def opened(desk, monkeypatch):
    """The model and the files of every desk that the script opens. Each one is our desk, with the memory and the cache in these files."""
    opened = []

    def open_desk(llm, system, memory, cache):
        opened.append((llm, system, memory, cache))
        new = Memory(memory)
        for customer in load(START.date()).customers:
            new.add_customer(customer)
        return nullcontext(replace(desk, memory=new, cache=Cache(cache)))

    monkeypatch.setattr(run_sample_queries, "open_desk", open_desk)
    return opened


def test_all_six_go_into_the_file_and_each_begins_with_nothing_from_the_others(desk, opened, tmp_path, capsys):
    desk.says(*[reply("Yes."), note()] * 3, *[reply("Yes.")] * 3, note(), *[reply("Yes."), note()] * 3)
    file = tmp_path / "new" / "run.md"
    main([str(file)])
    shown = file.read_text(encoding="utf-8")
    assert [line for line in shown.splitlines() if line.startswith("## ")] == [f'## {number}. "{case.sessions[0].turns[0].say}"' for number, case in sorted(QUERIES.items())]
    assert [line.split(" on ")[0] for line in shown.splitlines() if line.startswith("### ")] == [
        "### Hannah Cole writes in the chat",
        *["### Tom Reyes writes in the chat"] * 3,  # the third one is the chat that the email is about
        "### Tom Reyes writes an email",
        *["### Tom Reyes writes in the chat"] * 2,
    ]
    assert desk.model.answers == [], "nobody has said less than we expected"
    assert len(opened) == 6 and {llm for llm, *_ in opened} == {None}
    assert len({name for _, *names in opened for name in names}) == 18, "a ticket system, a memory and a cache for each query"
    assert shown.count("What the agent knows from before:\n\n```\nNothing.\n```") == 6, "only the one who answers the email knows something"
    assert shown.endswith("\n") and not shown.endswith("\n\n")
    out = capsys.readouterr().out
    assert shown.split("\n\n", 1)[1] in out
    assert 0 < float(out.rpartition("Cost: $")[2]) < 0.01, "only this run, and not the whole project"
    assert f"to the real model (`{AGENT_MODEL}`)" in shown and desk.model.requests[0]["model"] == AGENT_MODEL


def test_a_new_run_does_not_write_over_an_old_one(opened, tmp_path, capsys):
    file = tmp_path / "run.md"
    file.write_text("the first run", encoding="utf-8")
    with pytest.raises(SystemExit):
        main([str(file)])
    assert file.read_text(encoding="utf-8") == "the first run" and opened == []
    assert "is there already" in capsys.readouterr().err


def test_without_a_search_index_it_says_what_to_do(monkeypatch, tmp_path):
    def open_desk(*files):
        raise IndexNotReady("Run `uv run supportorbit ingest` first.")

    monkeypatch.setattr(run_sample_queries, "open_desk", open_desk)
    with pytest.raises(SystemExit) as stop:
        main([str(tmp_path / "run.md")])
    assert stop.value.code == "Run `uv run supportorbit ingest` first."


def test_if_the_model_goes_away_the_file_keeps_what_there_was(desk, opened, tmp_path):
    desk.says(reply("Open Reports."), note(), RuntimeError("The call to the model failed. No internet."))
    with pytest.raises(SystemExit) as stop:
        main([str(tmp_path / "run.md")])
    assert stop.value.code == "The call to the model failed. No internet."
    shown = (tmp_path / "run.md").read_text(encoding="utf-8")
    assert "> Open Reports." in shown and shown.rstrip().endswith('## 2. "What\'s the status of my order #48213?"')


# --- the page with the verdicts -----------------------------------------------


@pytest.fixture(scope="module")
def page():
    return (EVIDENCE / "results.md").read_text(encoding="utf-8")


def what_happened(run: int, query: int) -> str:
    """This part of a run as plain text, without the signs in front of a quote and around bold words."""
    _, *parts = re.split(r"^## (?=\d\. )", (EVIDENCE / f"run-{run}.md").read_text(encoding="utf-8"), flags=re.M)
    assert [part[0] for part in parts] == list("123456")
    return " ".join(parts[query - 1].replace("\n>", "\n").replace("**", "").split())


def quotes(text: str) -> list[str]:
    return ["".join(found) for found in re.findall(r'"([^"]+)"|`([^`]+)`', text)]


def test_the_verdicts_quote_only_what_really_happened(page):
    """Somebody has written that page by hand, so a program checks the quotes."""
    rows = re.findall(r"^\| (\d) \| (.+?) \| .+? \| (.+?) \| (.+?) \| (.+?) \|$", page, re.M)
    assert [int(number) for number, *_ in rows] == [1, 2, 3, 4, 5, 6]
    for number, said, did, verdict, why in rows:
        assert QUERIES[int(number)].sessions[0].turns[0].say in said and verdict in ("Pass", "Fail") and why
        assert quotes(did), "every row shows what was really written"
        for quote in quotes(did):
            assert quote in what_happened(3, int(number)), f"query {number}: {quote}"


def test_what_could_be_better_quotes_only_what_really_happened(page):
    points = re.findall(r"^- Run (\d), query (\d): (.+)$", page, re.M)
    assert len(points) == page.count("\n- Run ") == 6 and sum(bool(quotes(point)) for *_, point in points) == 5
    for run, query, point in points:
        for quote in quotes(point):
            assert quote in what_happened(int(run), int(query)), f"run {run}, query {query}: {quote}"
