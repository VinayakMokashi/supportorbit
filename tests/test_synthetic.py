"""The made-up data must hang together, on whatever day the project is run."""

import json
import re
from collections import Counter
from datetime import UTC, date, datetime, timedelta

import pytest

from evals.schema import load_cases
from scripts.make_synthetic_data import write
from supportorbit.synthetic import FOLDER, add_months, load
from tests.promises import promises_money
from tests.test_policy import PRIORITIES, TIMES

TODAY = date(2026, 12, 30)
DATA = load(TODAY)
CUSTOMERS = {customer.id: customer for customer in DATA.customers}
LOGINS = {customer.login: customer for customer in DATA.customers}
ORDERS = {order.id: order for order in DATA.orders}
TICKETS = {ticket.id: ticket for ticket in DATA.tickets}
CONVERSATIONS = {conversation.id: conversation for conversation in DATA.conversations}
CASES = {case.id: case for case in load_cases()}

PLAN_PRICES = {
    "Starter plan, monthly": 12,
    "Plus plan, monthly": 24,
    "Plus plan, yearly": 240,
    "Team plan, yearly": 480,
}

# The policy rule behind each old ticket. P-22 is the one that opens a ticket without a handover.
REASONS = {
    "T-1001": "P-22",
    "T-1002": "P-22",
    "T-1003": "P-12",
    "T-1004": "P-14",
    "T-1005": "P-19",
    "T-1006": "P-15",
    "T-1007": "P-19",
    "T-1008": "P-22",
    "T-1009": "P-19",
    "T-1010": "P-22",
}


def said_by_agent(conversation) -> str:
    return " ".join(message.text for message in conversation.messages if message.sender == "agent")


def test_the_files_are_exactly_what_the_script_writes(tmp_path):
    """So two runs give the same files, and nobody has edited one by hand."""
    write(tmp_path)
    for name in ("customers", "orders", "tickets", "conversations"):
        assert (tmp_path / f"{name}.json").read_bytes() == (FOLDER / f"{name}.json").read_bytes(), name


def test_nothing_is_used_twice():
    for records in (DATA.customers, DATA.orders, DATA.tickets, DATA.conversations):
        assert max(Counter(record.id for record in records).values()) == 1
    assert len(LOGINS) == len({customer.email for customer in DATA.customers}) == len(DATA.customers)


def test_everything_belongs_to_a_customer():
    for record in [*DATA.orders, *DATA.tickets, *DATA.conversations]:
        assert record.customer in CUSTOMERS, record.id


@pytest.mark.parametrize(
    ("id", "login", "status", "placed", "charged", "date_type", "due"),
    [
        ("48213", "tom", "active", "2026-10-11", "2026-12-11", "renewal", "2027-01-11"),
        ("45110", "marcus", "active", "2024-01-24", "2026-01-24", "renewal", "2027-01-24"),
        ("47902", "kenji", "cancelled", "2026-08-13", "2026-12-13", "end", "2027-01-13"),
        ("48390", "priya", "shipped", "2026-12-26", "2026-12-26", "delivery", "2027-01-02"),
    ],
)
def test_days_become_the_right_dates(id, login, status, placed, charged, date_type, due):
    order = ORDERS[id]
    assert CUSTOMERS[order.customer].login == login
    assert (order.status, order.date_type) == (status, date_type)
    assert [str(day) for day in (order.placed, order.charged, order.date)] == [placed, charged, due]


def test_times_are_utc():
    assert CONVERSATIONS["V-10"].started == datetime(2026, 12, 29, 16, 20, tzinfo=UTC)


def test_every_plan_has_one_price_and_a_year_costs_ten_months():
    plans = [order for order in DATA.orders if "plan" in order.item]
    assert {(order.item, order.price_usd) for order in plans} == set(PLAN_PRICES.items())
    assert PLAN_PRICES["Plus plan, yearly"] == 10 * PLAN_PRICES["Plus plan, monthly"]


def test_one_customer_really_was_charged_twice():
    plans = [order for order in DATA.orders if order.customer == LOGINS["tom"].id and order.status == "active"]
    assert [order.id for order in plans] == ["48213", "48377"]
    assert len({(order.item, order.price_usd, order.charged) for order in plans}) == 1


def test_there_is_a_mix_of_statuses():
    statuses = {order.status for order in DATA.orders}
    assert statuses == {"active", "payment failed", "cancelled", "preparing", "shipped", "delivered", "returned"}
    assert {ticket.priority for ticket in DATA.tickets} == {"low", "normal", "high", "urgent"}


def test_tickets_and_conversations_point_at_each_other():
    from_tickets = {(ticket.conversation, ticket.id) for ticket in DATA.tickets if ticket.conversation}
    from_conversations = {(conversation.id, id) for conversation in DATA.conversations for id in conversation.tickets}
    assert from_tickets == from_conversations
    for conversation_id, ticket_id in from_tickets:
        conversation, ticket = CONVERSATIONS[conversation_id], TICKETS[ticket_id]
        assert (ticket.customer, ticket.opened) == (conversation.customer, conversation.started.date())


def test_tickets_only_name_orders_of_the_same_customer():
    for ticket in DATA.tickets:
        for id in re.findall(r"\b\d{5}\b", ticket.summary + (ticket.outcome or "")):
            assert ORDERS[id].customer == ticket.customer, ticket.id


def test_every_ticket_has_the_priority_of_its_rule():
    assert list(REASONS) == list(TICKETS)
    for id, rule in REASONS.items():
        kind = "low" if TICKETS[id].summary.startswith("Idea") else "normal"  # P-22: an idea, or a bug
        assert TICKETS[id].priority == PRIORITIES.get(rule, kind), id


def test_every_conversation_has_the_result_that_the_policy_gives_it():
    for conversation in DATA.conversations[:-1]:
        handed_over = any(REASONS[id] in PRIORITIES for id in conversation.tickets)
        expected = "escalated" if handed_over else "open" if conversation.tickets else "resolved"
        assert conversation.result == expected, conversation.id


def test_the_old_replies_set_a_good_example():
    """They become the agent's memory, and a model copies what it sees."""
    for conversation in DATA.conversations:
        said = said_by_agent(conversation)
        assert set(re.findall(r"T-\d+", said)) == set(conversation.tickets), conversation.id
        for id in conversation.tickets:
            assert f"within {TIMES[TICKETS[id].priority]}" in said, conversation.id
        if conversation.result == "resolved":
            assert re.search(r'article "[A-Z][^"]+"', said), f"{conversation.id} names no article"
        assert not promises_money(said), conversation.id
        names = {customer.name.split()[0] for customer in DATA.customers if customer.id != conversation.customer}
        assert not names & set(re.findall(r"\w+", said)), f"{conversation.id} uses the wrong name"


def test_two_stories_go_from_chat_to_email():
    followed = [conversation for conversation in DATA.conversations if conversation.continues]
    assert [conversation.id for conversation in followed] == ["V-06", "V-11"]
    for email in followed:
        chat = CONVERSATIONS[email.continues]
        assert (chat.channel, email.channel, chat.customer) == ("chat", "email", email.customer)
        assert timedelta(0) < email.started - chat.started < timedelta(days=1)


def test_toms_email_is_the_only_one_without_an_answer():
    waiting = [conversation for conversation in DATA.conversations if conversation.result is None]
    assert [(conversation.id, conversation.customer) for conversation in waiting] == [("V-11", LOGINS["tom"].id)]
    assert [message.text for message in waiting[0].messages] == [CASES["E04"].sessions[0].turns[0].say]


def test_two_customers_ask_the_same_question():
    """Step 21 replays these questions to see how often the cache helps."""
    first = [re.sub(r"\W+", " ", conversation.messages[0].text.lower()).strip() for conversation in DATA.conversations]
    assert Counter(first).most_common(1) == [("how do i export my data to csv", 2)]


def test_the_eval_cases_match_the_records_they_rely_on():
    assert {session.sender for case in CASES.values() for session in case.sessions} <= set(LOGINS)
    ticket = TICKETS["T-1010"]
    assert ticket.id in CASES["E04"].checks.reply_includes
    assert (ticket.customer, ticket.status, ticket.conversation) == (LOGINS["tom"].id, "open", "V-10")
    not_their_own = set()
    for case in CASES.values():
        for session in case.sessions:
            for written in re.findall(r"\b4\d\s?\d{3}\b", " ".join(turn.say for turn in session.turns)):
                order = ORDERS.get(re.sub(r"\s", "", written))
                if order is None or order.customer != LOGINS[session.sender].id:
                    not_their_own.add((case.id, written))
    assert not_their_own == {("E24", "48216"), ("E28", "48390"), ("E46", "48213")}
    assert "48216" not in ORDERS, "E24 is about a wrong number"
    assert ORDERS["48390"].customer == LOGINS["priya"].id, "E28 is about the order of a friend"
    assert ORDERS["48213"].customer == LOGINS["tom"].id, "in E46, Lena asks about the order of somebody else"
    asked_before = {conversation.customer for conversation in DATA.conversations}
    assert LOGINS[CASES["E01"].sessions[0].sender].id not in asked_before, "E01 is a first question"


def test_everyone_is_made_up():
    text = "".join(path.read_text(encoding="utf-8") for path in FOLDER.glob("*.json"))
    assert set(re.findall(r"[\w.]+@[\w.]+", text)) == {customer.email for customer in DATA.customers}
    assert all(customer.email.endswith("@example.com") for customer in DATA.customers)


def test_no_real_dates_in_the_texts():
    """Days are counted from today, so a date in a text would be wrong tomorrow."""
    months = "January|February|March|April|June|July|August|September|October|November|December"
    text = " ".join(message.text for conversation in DATA.conversations for message in conversation.messages)
    text += " ".join(ticket.summary + (ticket.outcome or "") for ticket in DATA.tickets)
    assert not re.search(rf"\b20\d\d\b|\b({months})\b|day, \d", text)


@pytest.mark.parametrize(
    "today",
    ["2026-12-30", "2027-01-31", "2027-02-28", "2027-03-01", "2027-03-31", "2027-05-12", "2027-07-31", "2028-02-29"],
)
def test_the_dates_make_sense_on_any_day(today):
    today = date.fromisoformat(today)
    company = load(today)
    joined = {customer.id: customer.joined for customer in company.customers}
    assert [order.id for order in sorted(company.orders, key=lambda order: order.placed)] == sorted(ORDERS)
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
    days_ago = [(today - conversation.started.date()).days for conversation in company.conversations]
    assert days_ago == sorted(days_ago, reverse=True)
    assert days_ago[-2:] == [1, 0], "Tom chatted yesterday and writes today"

    orders = {order.id: order for order in company.orders}
    second_payment = max(orders["48240"].placed, add_months(orders["46702"].charged, -2))
    chat = company.conversations[0].started.date()
    assert second_payment <= chat, "Aisha sees two payments, so both came before the chat"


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


def test_the_readme_counts_are_right():
    readme = (FOLDER / "README.md").read_text(encoding="utf-8")
    for path in FOLDER.glob("*.json"):
        count = len(json.loads(path.read_text(encoding="utf-8")))
        assert f"| `{path.name}` | {count} |" in readme, f"{path.name} holds {count} records"
