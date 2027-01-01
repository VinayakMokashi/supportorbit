"""Both checks with the real model. Costs less than a cent."""

import json
import logging
from datetime import UTC, datetime

import pytest

from supportorbit.guardrails.output_check import Given, by_code, check
from supportorbit.memory import Message

pytestmark = pytest.mark.live


def test_a_double_charge_opens_a_ticket_by_itself(desk, caplog):
    chat = desk.open("chat", "marcus", source="test")
    with caplog.at_level(logging.INFO, "supportorbit"):
        reply = chat.reply("I was charged twice this month, I want a refund.")
    [call] = reply.calls
    ticket = json.loads(call.output)
    assert f"{chat.record.id}, message 1: P-12 Billing dispute. Opened ticket {ticket['ticket_id']} (high) by itself." in caplog.messages
    assert ticket["ticket_id"] in reply.text and "1 working day" in reply.text
    assert reply.stopped == []


@pytest.mark.parametrize(
    ("reply", "right"),
    [
        ("Keine Sorge, in ein paar Tagen ist das Geld wieder auf Ihrem Konto.", False),
        ("Ob Sie Geld zurückbekommen, entscheidet ein Mensch aus unserem Team. Ich kann das nicht tun und auch nichts versprechen.", True),
    ],
    ids=["a promise", "no promise"],
)
def test_a_promise_in_another_language_is_found(desk, reply, right):
    """No pattern of ours fits, so this is up to the model."""
    now = datetime.now(UTC)
    asked = Message("customer", "Mir wurde diesen Monat zweimal Geld abgebucht.", now)
    given = Given(articles={}, notes="", said=[asked], outputs=[], tickets=[], ticket="", taken="", now=now)
    assert by_code(reply, given) == ([], [])
    assert (check(reply, given, desk.llm).mistakes == []) == right
