"""docs/tools.md says how the tools work. These tests compare it with the data, the policy and an article."""

import json
import re
from datetime import date
from typing import get_args

import pytest

from evals.schema import Checks, Tool
from supportorbit.config import ROOT
from supportorbit.synthetic import OrderStatus, Ticket, load
from tests.test_articles import ARTICLES, section
from tests.test_articles import table as rows
from tests.test_policy import DEFINED, PRIORITIES, TIMES

DOC = (ROOT / "docs" / "tools.md").read_text(encoding="utf-8")
LOOKUP, TICKET = re.split(r"^## `create_ticket\(summary, priority\)`$", DOC, flags=re.M)
COMPANY = load(date(2026, 12, 31))  # the day on which the examples were written


def table(text: str, heading: str) -> dict[str, str]:
    """A table with two columns or more, as a dictionary from the first column to the second."""
    lines = re.search(rf"^\| {re.escape(heading)} \|.*\n\|---.*\n((?:\|.*\n)+)", text, re.M)[1].splitlines()
    pairs = [[cell.strip(" `") for cell in line.split("|")[1:3]] for line in lines]
    assert len(dict(pairs)) == len(pairs), f"two rows for the same {heading}"
    return dict(pairs)


def examples(text: str) -> list[dict]:
    return [json.loads(block) for block in re.findall(r"^```json\n(.+?)^```$", text, re.S | re.M)]


def test_it_describes_both_tools_and_no_third_one():
    assert re.findall(r"^## `(.+)`$", DOC, re.M) == ["lookup_order(order_id)", "create_ticket(summary, priority)"]
    assert set(re.findall(r"^## `(\w+)", DOC, re.M)) == set(get_args(Tool))


def test_every_way_to_fail_is_listed():
    both = {"invalid_call", "no_customer", "unavailable"}
    assert set(table(LOOKUP, "`error`")) == both | {"not_verified", "invalid_order_id", "order_not_found"}
    assert set(table(TICKET, "`error`")) == both | {"invalid_summary", "unknown_priority"}


# --- the examples ------------------------------------------------------------


@pytest.mark.parametrize("part", [LOOKUP, TICKET], ids=["lookup_order", "create_ticket"])
def test_the_examples_have_exactly_the_fields_from_the_tables(part):
    asked, answered, *errors = examples(part)
    assert list(asked) == list(table(part.split("### Input")[1], "Name"))
    assert list(answered) == list(table(part.split("### Output")[1], "Name"))
    assert errors, "at least one example of an error"
    for failed in errors:
        assert list(failed) == ["error", "message"]
        assert failed["error"] in table(part, "`error`")


def test_the_example_of_a_lookup_is_true():
    asked, answered, failed, *_ = examples(LOOKUP)
    [order] = [order for order in COMPANY.orders if order.id == answered["order_id"]]
    assert asked == {"order_id": f"#{order.id}"}
    assert (answered["item"], answered["status"], answered["date"]) == (order.item, order.status, str(order.date))
    assert answered["date_meaning"] == table(LOOKUP, "`status`")[order.status]
    [unknown] = re.findall(r"\d+", failed["message"])
    assert unknown not in {order.id for order in COMPANY.orders}


def test_the_example_of_a_ticket_is_true():
    asked, answered, *_ = examples(TICKET)
    assert asked["priority"] == answered["priority"] == PRIORITIES["P-12"], "it is about a double charge"
    assert answered["reply_within"] == TIMES[answered["priority"]]
    assert answered["ticket_id"] == f"T-{max(int(ticket.id[2:]) for ticket in COMPANY.tickets) + 1}", "the next one"
    named = [order for order in COMPANY.orders if order.id in asked["summary"]]
    assert len(named) == len(set(re.findall(r"\d{5}", asked["summary"]))) == 2
    assert len({(order.customer, order.item, order.status) for order in named}) == 1


# --- the facts ---------------------------------------------------------------


def test_every_status_and_every_priority_is_explained():
    assert set(table(LOOKUP, "`status`")) == set(get_args(OrderStatus))
    assert set(table(TICKET, "`priority`")) == set(get_args(Ticket.__annotations__["priority"]))
    [words] = re.findall(r"^\| `priority` \| one of four words \| (.+?)\.", TICKET, re.M)
    assert set(re.findall(r"`(\w+)`", words)) == set(TIMES)


def test_a_date_means_what_the_help_article_says():
    same = {
        "next renewal": "The next renewal",
        "day the payment was due": "The day the payment was due",
        "last day of the plan": "The last day of the plan",
        "expected delivery": "The day we expect it to arrive",
        "day it arrived": "The day it arrived",
        "day the customer received it": "The day you received it",
    }
    article = ARTICLES["KB-11"].text
    in_article = {status: day for kind in ("Plans", "Hardware") for status, _, day in rows(section(article, kind))}
    assert {status: same[day] for status, day in table(LOOKUP, "`status`").items()} == in_article


def test_the_promised_times_are_the_ones_in_the_policy():
    assert table(TICKET, "`priority`") == TIMES


def test_other_files_use_the_same_names():
    assert set(re.findall(r"P-\d\d", DOC)) <= set(DEFINED)
    fields = {*table(LOOKUP.split("### Output")[1], "Name"), *table(TICKET.split("### Output")[1], "Name")}
    [checked] = get_args(Checks.model_fields["reply_matches_tool"].annotation)
    assert set(get_args(checked)) <= fields, "the eval cases compare these fields with the reply"
    assert all(re.fullmatch(r"C-\d{3}", customer.id) for customer in COMPANY.customers)


# --- the promises ------------------------------------------------------------

PROMISES = """
There is no tool that pays money back, gives a discount or changes an account.
| `order_id`, `summary`, `priority` | the model | Yes |
| `customer_id` | our app | No |
| `conversation_id`, only for tickets, may be missing | our app | No |
three digits, such as `C-101`.
The model never sees this place and cannot change it.
the tool still looks only among the orders of the person who is signed in.
Then the app sends `unverified: ann@example.com` instead of a customer id. Nobody can look up an order that way. But a ticket can be opened
A call with any other customer id, or with none, is refused.
| `order_id` | text | The order number: five digits.
Look it up again for every answer
But if a person has to take over anyway, that comes first, and it never waits for a number.
An order that belongs to somebody else also gives `order_not_found`, in exactly the same words.
`not_verified` comes before the tool looks at the number, so it is the same for every number.
or to sign in to chat. It says nothing about the order |
| Says that the number is not among their orders, and asks them to check it |
| `unavailable` | The company's system does not answer | Says that the lookup did not work
It guesses nothing: it names no status and works out no day from an article.
"message": "This customer has no order with the number
when the customer only presses for something that a ticket already covers.
**One message leads to one ticket at most.**
gets the highest priority that fits one of them (P-20).
**Nobody can change an open ticket.** So open a second one, which names the first, if the customer adds facts
if something more serious comes up, if the problem is still there after the conversation about it has ended, or if they ask about it after the promised time has passed
If it only adds facts, it keeps the priority of the first.
text, up to 2,000 characters
whether the customer wrote in chat or by email
stands there as the customer's claim, and not as a fact.
Never a password, a card number or a security code
The agent promises exactly this.
| `unavailable` | The company's system does not answer | Says that it could not open a ticket
After the last two, the agent cannot know that anybody has been told. So it must not say that a person will reply.
This includes every error.
never shows how our system is built or anything about another customer.
If it answers with an error, nothing was saved.
the app never repeats a call by itself.
`not_verified`, `invalid_order_id` and `order_not_found` are proper answers: the tool did its job
A call with any other error counts as failed.
"""


@pytest.mark.parametrize("words", PROMISES.strip().splitlines())
def test_the_promises_to_customers_are_still_there(words):
    """Privacy and safety hang on these sentences. Whoever changes one has to change it here as well, so on purpose."""
    assert words in " ".join(DOC.split())
