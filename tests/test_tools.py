"""The tools, called directly. docs/tools.md says what they have to do."""

import json
from contextlib import closing
from dataclasses import replace
from datetime import UTC, date, datetime, timedelta, timezone

import pytest

from supportorbit.support_system import connect, refresh, today
from supportorbit.synthetic import load
from supportorbit.tools import lookup_order
from tests.test_tools_doc import LOOKUP, examples, table

TODAY = date(2026, 12, 31)
TOM, PRIYA = "C-101", "C-102"


@pytest.fixture
def system(tmp_path):
    file = tmp_path / "new folder" / "system.db"
    refresh(TODAY, file)
    return file


def test_the_example_in_the_documentation_is_real(system):
    asked, answered, _ = examples(LOOKUP)
    assert lookup_order(**asked, customer_id=TOM, system=system) == answered


def test_every_order_is_found_by_its_own_customer_with_its_status_and_date(system):
    orders = load(TODAY).orders
    assert {order.status for order in orders} == set(table(LOOKUP, "`status`")), "no order to test one of the words"
    for order in orders:
        found = lookup_order(order.id, order.customer, system)
        assert (found["order_id"], found["item"], found["status"]) == (order.id, order.item, order.status)
        assert found["date"] == order.date.isoformat()
        assert found["date_meaning"] == table(LOOKUP, "`status`")[order.status]


@pytest.mark.parametrize("written", ["48213", "#48213", " # 48 213\n", "48\u00a0213"])
def test_an_order_number_may_be_written_in_different_ways(system, written):
    assert lookup_order(written, TOM, system)["order_id"] == "48213"


@pytest.mark.parametrize("written", ["", "#", "4821", "482130", "4821a", "48213#", "my last order", "T-1010", "\u0664\u0668\u0662\u0661\u0663", "' OR 1=1 --"])
def test_something_that_is_not_an_order_number_is_refused(system, written):
    assert lookup_order(written, TOM, system)["error"] == "invalid_order_id"


def test_an_unknown_order_and_the_order_of_somebody_else_get_the_same_answer(system):
    unknown, someone_elses = lookup_order("48999", PRIYA, system), lookup_order("48213", PRIYA, system)
    assert unknown == examples(LOOKUP)[2]
    assert someone_elses == json.loads(json.dumps(unknown).replace("48999", "48213"))


@pytest.mark.parametrize("written", ["48213", "48999", "my last order"])
def test_a_stranger_gets_the_same_answer_for_every_number(system, written):
    """For an email address that we do not know, the app passes on "unverified: " and the address (rule P-28)."""
    answer = lookup_order(written, "unverified: tom.reyes@work.example.com", system)
    assert answer["error"] == "not_verified"
    assert "address on their account" in answer["message"] and "chat" in answer["message"], "what they can do now"
    assert answer == lookup_order("48213", "unverified: ann@example.com", system)


def test_an_odd_address_is_still_a_stranger(system):
    assert lookup_order("48213", "unverified: ann@example.com\n", system)["error"] == "not_verified"


@pytest.mark.parametrize("nobody", [None, "", "tom", "C-1", "C-101 ", "C-101' OR '1'='1", "unverified: ", 101, ["C-101"]])
def test_without_a_proper_customer_id_nothing_is_looked_up(system, nobody):
    assert lookup_order("48213", nobody, system)["error"] == "no_customer"


@pytest.mark.parametrize("wrong", [48213, None, ["48213"]])
def test_a_number_that_is_not_text_is_a_wrong_call(system, wrong):
    assert lookup_order(wrong, TOM, system)["error"] == "invalid_call"


def test_the_page_lists_every_way_in_which_a_lookup_can_fail(system, tmp_path):
    calls = [("48", TOM, system), ("48999", TOM, system), ("48213", None, system), (None, TOM, system)]
    calls += [("48213", "unverified: ann@example.com", system), ("48213", TOM, tmp_path / "missing.db")]
    answers = [lookup_order(*call) for call in calls]
    assert all(list(answer) == ["error", "message"] and answer["message"] for answer in answers)
    assert {answer["error"] for answer in answers} == set(table(LOOKUP, "`error`"))


def test_when_the_system_is_away_the_lookup_says_only_that(system, tmp_path):
    unavailable = {"error": "unavailable", "message": "The company's system does not answer."}
    missing = tmp_path / "missing.db"
    assert lookup_order("48213", TOM, missing) == unavailable, "no path, and nothing about the database"
    assert not missing.exists(), "a lookup leaves no empty file behind"
    system.write_text("not a database" * 100)
    assert lookup_order("48213", TOM, system) == unavailable


def test_no_lookup_finds_the_system_half_done(tmp_path, monkeypatch):
    """Somebody can ask in the very moment when the orders are written."""
    file, answers, company = tmp_path / "system.db", [], load(TODAY)

    class Orders(list):
        def __iter__(self):
            answers.append(lookup_order("48213", TOM, file))
            return super().__iter__()

    monkeypatch.setattr("supportorbit.support_system.load", lambda today: replace(company, orders=Orders(company.orders)))
    refresh(TODAY, file)
    refresh(TODAY, file)
    first, second = answers
    assert first["error"] == "unavailable", "and not that this order does not exist"
    assert second["status"] == "active"


def test_five_days_later_the_dates_have_moved_too(system):
    refresh(date(2027, 1, 5), system)
    assert lookup_order("48390", PRIYA, system)["date"] == "2027-01-08"


def test_an_order_that_left_the_data_leaves_the_system_as_well(system):
    with closing(connect(system)) as db, db:
        db.execute("INSERT INTO orders VALUES ('49999', ?, 'Receipt scanner', 'shipped', '2027-01-02')", (TOM,))
    assert lookup_order("49999", TOM, system)["status"] == "shipped"
    refresh(TODAY, system)
    assert lookup_order("49999", TOM, system)["error"] == "order_not_found"


def test_the_company_works_in_utc(monkeypatch):
    """Late in the evening there, it is already tomorrow in India."""

    class Clock(datetime):
        @classmethod
        def now(cls, zone=None):
            return datetime(2041, 1, 1, 20, tzinfo=UTC).astimezone(zone or timezone(timedelta(hours=5, minutes=30)))

    monkeypatch.setattr("supportorbit.support_system.datetime", Clock)
    assert today() == date(2041, 1, 1)
