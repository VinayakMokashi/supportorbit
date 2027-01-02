"""The trace with the real model, the real search and the real tools. Costs less than a cent."""

from typing import get_args

import pytest

from supportorbit.tracing import Kind

pytestmark = pytest.mark.live
MESSAGES = [
    "How do I put my logo on my invoices?",
    "Thanks! When will my order #48390 arrive?",
    "My bank says that you took the $89 for it twice. I want one of them back.",
]


def test_a_search_a_lookup_and_a_handover_are_under_one_id(desk):
    chat = desk.open("chat", "priya", source="test")
    for message in MESSAGES:
        chat.reply(message)
    chat.end()
    [id] = desk.traces.find(chat.record.id)
    whole = desk.traces.export(id)["events"]
    events = {kind: [event for event in whole if event["kind"] == kind] for kind in get_args(Kind)}
    assert all(events.values()), "every kind of event is in there"

    assert [event["text"] for event in events["message in"]] == MESSAGES
    assert [event["text"] for event in events["message out"]] == [line.text for line in chat.record.messages if line.sender == "agent"]
    first, *_ = events["KB search"]
    assert first["found"][0]["chunk"].startswith("KB-15") and 0.5 < first["found"][0]["score"] <= 1
    lookup, *_ = [call for call in events["tool call"] if call["tool"] == "lookup_order"]
    assert (lookup["input"], lookup["output"]["status"]) == ({"order_id": "48390"}, "shipped")
    # Once in a while, the input check takes the question about the order for a wish, and a person gets that as well.
    opened = [call["output"]["ticket_id"] for call in events["tool call"] if call["tool"] == "create_ticket"]
    assert [event["ticket"] for event in events["escalation"]] == opened == [ticket.id for ticket in chat.record.tickets]
    assert "P-12 Billing dispute" in events["escalation"][-1]["reason"]
    assert all(call["cost_usd"] > 0 and call["milliseconds"] > 100 and call["tokens"]["output"] > 0 for call in events["model call"])
    times = [event["time"] for event in whole]
    assert times == sorted(times) and times[0] < times[-1]
