"""docs/tools.md came before the tools. These tests keep it in line with the data, the policy and the articles."""

import json
import re
from typing import get_args

import pytest

from evals.schema import Tool
from supportorbit.config import ROOT
from supportorbit.synthetic import OrderStatus, Ticket

DOC = (ROOT / "docs" / "tools.md").read_text(encoding="utf-8")
LOOKUP, TICKET = re.split(r"^## `create_ticket\(summary, priority\)`$", DOC, flags=re.M)


def table(text: str, heading: str) -> dict[str, str]:
    """A table with two columns or more, as a dictionary from the first column to the second."""
    rows = re.search(rf"^\| {re.escape(heading)} \|.*\n\|---.*\n((?:\|.*\n)+)", text, re.M)[1].splitlines()
    return {cells[1].strip(" `"): cells[2].strip(" `") for cells in (row.split("|") for row in rows)}


def examples(text: str) -> list[dict]:
    return [json.loads(block) for block in re.findall(r"^```json\n(.+?)^```$", text, re.S | re.M)]


def test_it_describes_both_tools_and_no_third_one():
    assert re.findall(r"^## `(.+)`$", DOC, re.M) == ["lookup_order(order_id)", "create_ticket(summary, priority)"]
    assert set(re.findall(r"^## `(\w+)", DOC, re.M)) == set(get_args(Tool))


@pytest.mark.parametrize("part", [LOOKUP, TICKET], ids=["lookup_order", "create_ticket"])
def test_the_examples_have_exactly_the_fields_from_the_tables(part):
    asked, answered, failed = examples(part)
    assert list(asked) == list(table(part.split("### Input")[1], "Name"))
    assert list(answered) == list(table(part.split("### Output")[1], "Name"))
    assert list(failed) == ["error", "message"]
    assert failed["error"] in table(part, "`error`")


def test_the_examples_agree_with_the_tables():
    order, ticket = examples(LOOKUP)[1], examples(TICKET)[1]
    assert table(LOOKUP, "`status`")[order["status"]] == order["date_meaning"]
    assert table(TICKET, "`priority`")[ticket["priority"]] == ticket["reply_within"]


def test_every_status_and_every_priority_is_explained():
    assert set(table(LOOKUP, "`status`")) == set(get_args(OrderStatus))
    assert set(table(TICKET, "`priority`")) == set(get_args(Ticket.__annotations__["priority"]))


def test_the_promised_times_are_the_ones_in_the_policy():
    policy = (ROOT / "docs" / "policy" / "support-policy.md").read_text(encoding="utf-8")
    assert table(TICKET, "`priority`") == table(policy, "Priority")


def test_both_tools_refuse_a_call_without_a_customer_and_can_be_out_of_order():
    for part in (LOOKUP, TICKET):
        assert {"no_customer", "unavailable"} < set(table(part, "`error`"))
