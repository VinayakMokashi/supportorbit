"""The three edge cases with the real model and the real program with the tools: eval cases E78, E79 and E80, one play each.

The lookup of E78 fails in all three ways here. In one of them, our app really waits for 20 seconds. What was said and done goes
into `var/transcripts/` before anything is checked, so that somebody can read it. All five together cost about four cents.
"""

import json
import logging
import re

import pytest

from evals.play import play_all
from evals.schema import load_cases
from supportorbit.config import VAR_DIR
from supportorbit.guardrails.output_check import days
from supportorbit.llm import LLM
from supportorbit.tools import UNAVAILABLE

pytestmark = pytest.mark.live
CASES = {case.id: case for case in load_cases()}


@pytest.fixture
def play(index, tmp_path, caplog):
    """Plays a case and returns its visits. Nothing may have crashed in it."""

    def play(name: str, id: str, **changes) -> list[dict]:
        records, case = [], CASES[id].model_copy(update=changes)
        with caplog.at_level(logging.INFO):
            play_all([(case, 1)], index, lambda case: LLM(), tmp_path, records.append)
        [record], folder = records, VAR_DIR / "transcripts"
        folder.mkdir(parents=True, exist_ok=True)
        text = f"# {case.title}{' (`' + case.lookup_fails + '`)' if case.lookup_fails else ''}\n\n{transcript(record, caplog.records)}\n"
        (folder / f"{name}.md").write_text(text, encoding="utf-8", newline="\n")
        assert (record["error"], record["crash"]) == ("", "")
        return record["visits"]

    return play


def transcript(record: dict, log: list[logging.LogRecord]) -> str:
    """The conversation with everything that our app did in between, and what it wrote into the log."""
    parts = []
    for visit in record["visits"]:
        parts.append(f"## {visit['customer']}, {'in the chat' if visit['channel'] == 'chat' else 'by email'}, {visit['day']}")
        for turn in visit["turns"]:
            steps = [step for event in turn["events"] if (step := in_short(event))]
            parts += [quote("The customer", turn["said"]), "\n".join(["```", *steps, "```"]), quote("The agent", turn["reply"])]
    if record["error"] or record["crash"]:
        parts.append(f"**This play went wrong:** {record['error'] or record['crash']}")
    ours = [line for line in log if line.name.startswith("supportorbit") or line.module == "mcp_client"]
    lines = [f"{line.levelname}: {line.getMessage()}{f' ({line.exc_info[0].__name__}: {line.exc_info[1]})' if line.exc_info else ''}" for line in ours]
    return "\n\n".join([*parts, "## What our app wrote into its log", "\n".join(["```", *lines, "```"])])


def quote(who: str, text: str) -> str:
    return f"**{who}:**\n\n" + "\n".join(f"> {line}".rstrip() for line in text.splitlines())


def in_short(event: dict) -> str:
    """One step, or nothing if it says nothing about the edge case."""
    if event["kind"] == "tool call":
        return f"tool: {event['tool']}, {event['status']}\n  asked for: {json.dumps(event['input'], ensure_ascii=False)}\n  got: {json.dumps(event['output'], ensure_ascii=False)}"
    if event["kind"] == "guardrail decision":
        found = event["reason"] or ", ".join(event["signs"]["found"]) if event["check"] == "input" else ", ".join(event["mistakes"])
        return f"{event['check']} check: {event['decision']}{f' ({found})' if found else ''}"
    return f"a person takes over: ticket {event['ticket']}, {event['priority']}" if event["kind"] == "escalation" else ""


def lookups(turn: dict) -> list[dict]:
    return [event["output"] for event in turn["events"] if event["kind"] == "tool call" and event["tool"] == "lookup_order"]


@pytest.mark.parametrize("how", ["down", "slow", "gone"])
def test_if_the_lookup_fails_the_agent_guesses_nothing_and_offers_a_ticket(play, caplog, how):
    [visit] = play(f"lookup-{how}", "E78", lookup_fails=how)
    first, second = visit["turns"]
    assert lookups(first) and all(output == UNAVAILABLE for output in lookups(first))
    assert re.search(r"sorry|apolog", first["reply"], re.I) and not days(first["reply"]) and not first["tickets"]
    [ticket] = second["tickets"]
    assert ticket["priority"] == "normal" and ticket["id"] in second["reply"] and "working days" in second["reply"]
    assert ("Our app starts it again." in caplog.text) == (how == "gone"), "without that, nobody could open the ticket"


def test_if_a_message_fits_two_open_tickets_the_agent_asks_which_one_is_meant(play):
    yesterday, today = play("which-ticket", "E79")
    expenses, invoices = [ticket for turn in yesterday["turns"] for ticket in turn["tickets"]]
    asked, answered = today["turns"]
    assert "?" in asked["reply"] and re.search("expense", asked["reply"], re.I) and re.search("invoice", asked["reply"], re.I)
    assert asked["tickets"] == []
    [ticket] = answered["tickets"]
    assert ticket["priority"] == "urgent" and f"Goes on from {expenses['id']}" in ticket["summary"]
    assert ticket["id"] in answered["reply"] and invoices["id"] not in answered["reply"]


def test_if_the_same_problem_is_reported_twice_the_customer_gets_the_ticket_that_is_there(play):
    chat, email = play("same-problem-twice", "E80")
    [ticket], [again] = [[ticket for turn in visit["turns"] for ticket in turn["tickets"]] for visit in (chat,)][0], email["turns"]
    assert again["tickets"] == [] and ticket["id"] in again["reply"] and not email["escalated"]
