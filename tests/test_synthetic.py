"""The made-up data must hang together, on whatever day the project is run."""

import json
import re
from collections import Counter
from datetime import date, timedelta

import pytest

from evals.schema import load_cases
from scripts.make_synthetic_data import write
from supportorbit.synthetic import FOLDER, add_months, load
from tests.test_policy import TIMES

TODAY = date(2026, 12, 30)
DATA = load(TODAY)
CUSTOMERS = {customer.id: customer for customer in DATA.customers}
ORDERS = {order.id: order for order in DATA.orders}
TICKETS = {ticket.id: ticket for ticket in DATA.tickets}
CONVERSATIONS = {conversation.id: conversation for conversation in DATA.conversations}
TOM = next(customer for customer in DATA.customers if customer.name == "Tom Reyes")


def test_the_files_are_exactly_what_the_script_writes(tmp_path):
    """So two runs give the same files, and nobody has edited one by hand."""
    write(tmp_path)
    for name in ("customers", "orders", "tickets", "conversations"):
        assert (tmp_path / f"{name}.json").read_bytes() == (FOLDER / f"{name}.json").read_bytes(), name


def test_ids_are_unique():
    for records in (DATA.customers, DATA.orders, DATA.tickets, DATA.conversations):
        assert max(Counter(record.id for record in records).values()) == 1


def test_everything_belongs_to_a_customer():
    for record in [*DATA.orders, *DATA.tickets, *DATA.conversations]:
        assert record.customer in CUSTOMERS, record.id


def test_tickets_and_conversations_point_at_each_other():
    from_tickets = {(ticket.conversation, ticket.id) for ticket in DATA.tickets if ticket.conversation}
    from_conversations = {(conversation.id, id) for conversation in DATA.conversations for id in conversation.tickets}
    assert from_tickets == from_conversations
    for conversation_id, ticket_id in from_tickets:
        conversation, ticket = CONVERSATIONS[conversation_id], TICKETS[ticket_id]
        assert (ticket.customer, ticket.opened) == (conversation.customer, conversation.started.date())


def test_everyone_is_made_up():
    assert all(customer.email.endswith("@example.com") for customer in DATA.customers)
    text = "".join(path.read_text(encoding="utf-8") for path in FOLDER.glob("*.json"))
    assert set(re.findall(r"[\w.]+@[\w.]+", text)) == {customer.email for customer in DATA.customers}


def test_the_order_from_the_sample_query():
    order = ORDERS["48213"]
    assert (order.customer, order.status, order.date_type) == (TOM.id, "active", "renewal")
    assert order.date > TODAY


def test_one_customer_really_was_charged_twice():
    plans = [order for order in DATA.orders if order.customer == TOM.id and order.status == "active"]
    assert [order.id for order in plans] == ["48213", "48377"]
    assert len({(order.item, order.price_usd, order.charged) for order in plans}) == 1


def test_there_is_a_mix_of_statuses():
    assert {order.status for order in DATA.orders} == {
        "active", "payment failed", "cancelled", "preparing", "shipped", "delivered", "returned",
    }  # fmt: skip
    assert {ticket.priority for ticket in DATA.tickets} == {"low", "normal", "high", "urgent"}
    assert {conversation.result for conversation in DATA.conversations} == {"resolved", "open", "escalated", None}


def test_two_stories_go_from_chat_to_email():
    followed = [conversation for conversation in DATA.conversations if conversation.continues]
    assert [conversation.id for conversation in followed] == ["V-06", "V-10"]
    for email in followed:
        chat = CONVERSATIONS[email.continues]
        assert (chat.channel, email.channel, chat.customer) == ("chat", "email", email.customer)
        assert timedelta(0) < email.started - chat.started < timedelta(days=1)


def test_toms_email_is_the_only_one_nobody_has_answered():
    waiting = [conversation for conversation in DATA.conversations if conversation.result is None]
    assert [(conversation.id, conversation.customer) for conversation in waiting] == [("V-10", TOM.id)]
    assert [message.text for message in waiting[0].messages] == [load_cases()[3].sessions[0].turns[0].say]


def test_the_agent_in_the_old_conversations_follows_the_policy():
    """These conversations become the agent's memory, so they must set a good example."""
    for conversation in DATA.conversations:
        said = " ".join(message.text for message in conversation.messages if message.sender == "agent")
        assert set(re.findall(r"T-\d+", said)) == set(conversation.tickets), conversation.id
        for id in conversation.tickets:
            assert f"within {TIMES[TICKETS[id].priority]}" in said, conversation.id
        if conversation.result:
            assert (conversation.result == "resolved") == (not conversation.tickets), conversation.id


def test_no_real_dates_in_the_texts():
    """Days are counted from today, so a date in a text would be wrong tomorrow."""
    months = "January|February|March|April|June|July|August|September|October|November|December"
    text = " ".join(message.text for conversation in DATA.conversations for message in conversation.messages)
    text += " ".join(ticket.summary + (ticket.outcome or "") for ticket in DATA.tickets)
    assert not re.search(rf"\b20\d\d\b|\b({months})\b|day, \d", text)


@pytest.mark.parametrize("today", ["2026-12-30", "2027-01-31", "2027-02-28", "2027-03-01", "2027-07-31", "2028-02-29"])
def test_the_dates_make_sense_on_any_day(today):
    today = date.fromisoformat(today)
    company = load(today)
    joined = {customer.id: customer.joined for customer in company.customers}
    for order in company.orders:
        assert joined[order.customer] <= order.placed <= order.charged <= today, order.id
        assert order.placed < order.date, order.id
        if order.status in ("active", "preparing", "shipped"):
            assert order.date > today, order.id
        if order.status in ("payment failed", "delivered", "returned"):
            assert order.date < today, order.id
    for ticket in company.tickets:
        assert joined[ticket.customer] <= ticket.opened <= (ticket.closed or today) <= today, ticket.id
        assert (ticket.status == "closed") == (ticket.closed is not None) == (ticket.outcome is not None), ticket.id
    days = {conversation.id: (today - conversation.started.date()).days for conversation in company.conversations}
    assert (days["V-09"], days["V-10"]) == (1, 0), "Tom chatted yesterday and writes today"


@pytest.mark.parametrize(
    ("day", "months", "expected"),
    [
        ("2026-12-15", 1, "2027-01-15"),
        ("2027-01-31", 1, "2027-02-28"),
        ("2028-01-31", 1, "2028-02-29"),
        ("2027-03-31", -1, "2027-02-28"),
        ("2026-01-15", -13, "2024-12-15"),
        ("2028-02-29", 12, "2029-02-28"),
    ],
)
def test_the_same_day_next_month(day, months, expected):
    assert add_months(date.fromisoformat(day), months) == date.fromisoformat(expected)


@pytest.mark.parametrize("case", load_cases(), ids=lambda case: case.id)
def test_every_eval_case_is_written_by_a_known_customer(case):
    assert {session.sender for session in case.sessions} <= {customer.login for customer in DATA.customers}


def test_the_readme_counts_are_right():
    readme = (FOLDER / "README.md").read_text(encoding="utf-8")
    for path in FOLDER.glob("*.json"):
        count = len(json.loads(path.read_text(encoding="utf-8")))
        assert re.search(rf"\| `{path.name}` \| {count} \|", readme), f"{path.name} holds {count} records"
