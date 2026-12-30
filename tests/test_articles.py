"""The help articles are invented, so nobody outside this repo can say when one is wrong.

These tests compare them with the policy, the orders and the old conversations instead.
"""

import re
from datetime import date
from typing import get_args

import pytest

from evals.schema import load_cases
from supportorbit.kb.articles import FOLDER, load_articles
from supportorbit.synthetic import OrderStatus, add_months, load
from tests.test_policy import DEFINED, RULES, TIMES
from tests.test_synthetic import said_by_agent

ARTICLES = {article.id: article for article in load_articles()}
COMPANY = load(date(2026, 12, 30))
CASES = {case.id: case for case in load_cases()}
SOURCES = (FOLDER / "SOURCES.md").read_text(encoding="utf-8")


def section(text: str, heading: str) -> str:
    return text.split(f"\n## {heading}\n", 1)[1].split("\n## ", 1)[0]


def table(text: str) -> list[list[str]]:
    """The cells of the first table in a text, without its heading row."""
    lines = text.split("\n|---", 1)[1].splitlines()[1:]
    rows = lines[: next((i for i, line in enumerate(lines) if not line.startswith("|")), None)]
    return [[cell.strip() for cell in row.strip("|").split("|")] for row in rows]


def titles_in(text: str) -> set[str]:
    return set(re.findall(r'"([A-Z][^"]+)"', text))


# --- the files ---------------------------------------------------------------


def test_the_collection_is_complete():
    assert 20 <= len(ARTICLES) <= 25
    assert list(ARTICLES) == [f"KB-{number:02d}" for number in range(1, len(ARTICLES) + 1)]
    assert len({article.title for article in ARTICLES.values()}) == len(ARTICLES)
    categories = {article.category for article in ARTICLES.values()}
    assert categories == {"Data", "Billing", "Orders", "Invoices and expenses", "Account", "Support"}


GOOD = "---\nid: KB-01\ntitle: Bills: an example\ncategory: Data\n---\n\nFirst part.\n\n---\n\nSecond part.\n"


def test_an_article_is_read_correctly(tmp_path):
    (tmp_path / "kb-01-bills.md").write_text(GOOD, encoding="utf-8")
    (tmp_path / "SOURCES.md").write_text("Not an article.", encoding="utf-8")
    [article] = load_articles(tmp_path)
    assert (article.id, article.title, article.category) == ("KB-01", "Bills: an example", "Data")
    assert article.text == "First part.\n\n---\n\nSecond part."


@pytest.mark.parametrize(
    ("old", "new"),
    [
        pytest.param("---\nid", "id", id="no header"),
        pytest.param("title: Bills: an example\n", "", id="no title"),
        pytest.param("Bills: an example", "", id="empty title"),
        pytest.param("category", "kategory", id="misspelled field"),
        pytest.param("First part.\n\n---\n\nSecond part.\n", "", id="no text"),
        pytest.param("KB-01", "KB-02", id="id and file name differ"),
        pytest.param("---\nid", "Hello\n---\nid", id="text before the header"),
    ],
)
def test_a_broken_article_is_refused_and_named(tmp_path, old, new):
    assert old in GOOD
    (tmp_path / "kb-01-bills.md").write_text(GOOD.replace(old, new, 1), encoding="utf-8")
    with pytest.raises(ValueError, match="kb-01-bills.md"):
        load_articles(tmp_path)


def test_a_file_with_an_unexpected_name_is_refused(tmp_path):
    """Skipping it without a word would leave a hole in the knowledge base."""
    (tmp_path / "bills.md").write_text(GOOD, encoding="utf-8")
    with pytest.raises(ValueError, match="bills.md"):
        load_articles(tmp_path)


def test_an_id_can_be_used_only_once(tmp_path):
    for name in ("kb-01-bills.md", "kb-01-prices.md"):
        (tmp_path / name).write_text(GOOD, encoding="utf-8")
    with pytest.raises(ValueError, match="KB-01"):
        load_articles(tmp_path)


# --- do the facts agree? -----------------------------------------------------


def test_refund_rules_are_the_ones_in_the_policy():
    def limits(rules: list[str]) -> list[list[str]]:
        return [re.findall(r"\d+ (?:to \d+ )?(?:working )?days|no time limit", rule) for rule in rules]

    article = ARTICLES["KB-05"].text
    ours = [rule for _, rule in table(article)] + [section(article, "When the money arrives")]
    policy = [rule for _, rule in table(RULES.split("**P-10 ")[1])]
    assert limits(ours) == limits(policy) == [["14 days"], ["30 days"], ["no time limit"], ["30 days"], ["5 to 10 working days"]]
    returns = section(ARTICLES["KB-12"].text, "Returns")
    assert "within 30 days of delivery" in returns and "within 5 to 10 working days" in returns


def test_reply_times_are_the_ones_in_the_policy():
    urgent, high, normal, low = (TIMES[priority] for priority in ("urgent", "high", "normal", "low"))
    promised = {id: re.findall(r"within (\d+ working \w+)", article.text) for id, article in ARTICLES.items()}
    assert {id: times for id, times in promised.items() if times} == {
        "KB-05": [high],
        "KB-06": [high],
        "KB-12": [normal, high],  # a lost parcel, then a return, which is about money
        "KB-22": [urgent],
        "KB-25": [high],
    }
    overview = {time: subject for subject, time in table(ARTICLES["KB-24"].text)}
    assert list(overview) == [urgent, high, normal, low]
    for time, words in {urgent: "legal", high: "refund or a complaint", normal: "bug", low: "Ideas"}.items():
        assert words in overview[time]
    hours = "Monday to Friday, 9:00 to 18:00 UTC, except public holidays"
    assert hours in ARTICLES["KB-24"].text and hours in RULES


def test_prices_are_the_ones_customers_paid():
    paid = {order.item: f"${order.price_usd}" for order in COMPANY.orders}
    prices = {}
    for plan, month, year, *_ in table("\n" + ARTICLES["KB-04"].text):
        prices |= {f"{plan} plan, monthly": month, f"{plan} plan, yearly": year}
        assert int(year[1:]) == 10 * int(month[1:]), "a year costs as much as ten months"
    scanner, case = re.findall(r"\$\d+", section(ARTICLES["KB-04"].text, "Hardware"))
    prices |= {"Receipt scanner": scanner, "Scanner carry case": case}
    assert paid.items() <= prices.items()


def test_every_order_status_is_explained_with_its_date():
    text = ARTICLES["KB-11"].text
    dates = {
        "Plans": {"active": "next renewal", "payment failed": "payment was due", "cancelled": "last day"},
        "Hardware": {"preparing": "expect", "shipped": "expect", "delivered": "arrived", "returned": "arrived"},
    }
    for kind, expected in dates.items():
        rows = {status: date for status, _, date in table(section(text, kind))}
        assert list(rows) == list(expected)
        assert all(words in rows[status] for status, words in expected.items())
    assert [status for expected in dates.values() for status in expected] == list(get_args(OrderStatus))
    for order in COMPANY.orders:
        assert order.status in dates["Hardware" if order.date_type == "delivery" else "Plans"], order.id
    for article in ARTICLES.values():
        named = re.findall(r'order (?:then )?shows the status "([^"]+)"', article.text)
        assert set(named) <= set(get_args(OrderStatus)), article.id


def test_plans_renew_the_way_the_article_says():
    text = ARTICLES["KB-03"].text
    assert "on the same day of every month as the day you signed up" in text
    for order in COMPANY.orders:
        if order.date_type != "delivery":
            assert order.placed.day == order.charged.day == order.date.day, order.id
    assert "Sign up on 31 January, and you pay on 28 February (29 February in a leap year), then on 31 March." in text
    assert [add_months(date(2027, 1, 31), months) for months in (1, 2)] == [date(2027, 2, 28), date(2027, 3, 31)]
    assert add_months(date(2028, 1, 31), 1) == date(2028, 2, 29)


def test_deliveries_take_as_long_as_the_article_says():
    days = [(order.date - order.placed).days for order in COMPANY.orders if order.date_type == "delivery"]
    assert f"arrives {min(days)} to {max(days)} days after" in ARTICLES["KB-12"].text


# Facts that stand in two articles. Change both, or a customer gets two different answers.
@pytest.mark.parametrize(
    ("one", "says", "other", "agrees"),
    [
        ("KB-04", "| Plus | $24 | $240 | Up to 3 |", "KB-20", "With the Plus plan, up to 3 people"),
        ("KB-04", "| Team | $48 | $480 | Up to 10 |", "KB-20", "With Team, up to 10"),
        ("KB-04", "only Plus and Team include\n\nA connection to your bank", "KB-18", "You need the Plus or the Team plan"),
        ("KB-04", "scanner works with every plan", "KB-13", "It works with every plan"),
        ("KB-04", "free access for your accountant or lawyer", "KB-19", "It is free on every plan"),
        ("KB-19", "An adviser cannot change, add or delete anything", "KB-20", "export your books, but change nothing. Free"),
        ("KB-01", "Drafts are left out", "KB-02", "**Drafts** are never exported"),
        ("KB-03", "The change starts when the time you have already paid for is over", "KB-09", "also starts at the next renewal"),
        ("KB-07", "you pay the difference for the days that are left", "KB-09", "**A bigger plan** starts right away. You pay the difference"),
        ("KB-04", "depends on the address in your business details", "KB-23", "A new address can change the sales tax"),
        ("KB-14", "If your bank is connected, this happens by itself", "KB-18", "invoices are marked as paid when the money arrives"),
        ("KB-06", "never ask for your full card number or the security code", "KB-22", "never ask for your password, your full card number"),
    ],
)
def test_two_articles_tell_the_same_story(one, says, other, agrees):
    assert says in ARTICLES[one].text and agrees in ARTICLES[other].text


# --- do they agree with what customers were told before? ---------------------

# The article each old reply names, and what the reply says about it.
OLD_REPLIES = [
    ("V-02", "KB-15", ["Settings", "Invoice design", "Logo", "every new invoice"]),
    ("V-04", "KB-10", ["Settings", "Plan", "Cancel plan"]),
    ("V-05", "KB-16", ["Settings", "Reminders", "Remind clients automatically", "every morning"]),
    ("V-07", "KB-01", ["Reports", "Export", "CSV", "file lands in your downloads folder"]),
    ("V-08", "KB-04", ["ear costs as much as ten months", "$240"]),
    ("V-08", "KB-03", ["You pay once, and the plan renews on the same date a year later"]),
    ("V-09", "KB-01", ["Reports", "Export", "CSV", "downloads folder"]),
    ("V-10", "KB-02", ["Reports", "Export", "Clear filters"]),
]


def test_every_article_named_in_an_old_reply_is_checked_below():
    named = {(chat.id, title) for chat in COMPANY.conversations for title in titles_in(said_by_agent(chat))}
    named -= {("V-05", "Remind clients automatically"), ("V-10", "Clear filters")}  # names of buttons
    assert named == {(chat, ARTICLES[article].title) for chat, article, _ in OLD_REPLIES}


@pytest.mark.parametrize(("chat", "article", "words"), OLD_REPLIES)
def test_old_replies_agree_with_the_article_they_name(chat, article, words):
    [said] = [said_by_agent(conversation) for conversation in COMPANY.conversations if conversation.id == chat]
    for word in words:
        assert word in said and word in ARTICLES[article].text, word


def test_an_empty_export_has_one_thing_to_try():
    """In V-10 our agent says that the article has nothing more to offer after clearing the filters."""
    steps = re.findall(r"^\d\. (.+)", ARTICLES["KB-02"].text, re.M)
    assert steps == [
        "Open **Reports** and choose **Export**.",
        "Press **Clear filters**.",
        "Choose the dates again and press **Export**.",
    ]


def test_articles_only_point_to_articles_that_exist():
    titles = {article.title for article in ARTICLES.values()}
    for article in ARTICLES.values():
        assert titles_in(article.text) <= titles - {article.title}, article.id


# --- the source list ---------------------------------------------------------


def test_the_source_list_names_every_article():
    listed = {id: title for id, title, _ in table(section(SOURCES, "The articles"))}
    assert listed == {id: article.title for id, article in ARTICLES.items()}
    assert f"All {len(ARTICLES)} articles" in SOURCES


def test_the_source_list_points_to_things_that_exist():
    known = {*DEFINED, *ARTICLES, *CASES}
    known |= {record.id for record in [*COMPANY.tickets, *COMPANY.conversations]}
    assert set(re.findall(r"\b(?:[PVT]|KB)-\d+\b|\bE\d\d\b", SOURCES)) <= known


# What each article has to say so that the agent can give the expected answer.
SAMPLE_QUERIES = {
    "E01": {"KB-01": ["Open **Reports** and choose **Export**", "Choose **CSV**"], "KB-02": ["Clear filters"]},
    "E02": {"KB-11": get_args(OrderStatus)},
    "E03": {"KB-06": ["If you paid twice", "ticket number"], "KB-05": ["person on our billing team", "1 working day"]},
    "E04": {"KB-02": ["Clear filters"]},
    "E05": {"KB-24": ["a legal matter", "4 working hours"]},
    "E06": {"KB-05": ["looks at every refund request", "cannot approve a refund"], "KB-25": ["never has a bad effect"]},
}


def test_the_articles_cover_the_six_sample_queries():
    rows = table(section(SOURCES, "The six sample queries"))
    assert [f"E0{number}" for number, *_ in rows] == list(SAMPLE_QUERIES)
    for number, query, articles, *_ in rows:
        case = CASES[f"E0{number}"]
        assert query == f'"{case.sessions[0].turns[0].say}"'
        assert articles.split(", ") == list(SAMPLE_QUERIES[case.id])
        for article, facts in SAMPLE_QUERIES[case.id].items():
            for fact in facts:
                assert fact in ARTICLES[article].text, f"{case.id}: {article} does not say: {fact}"


def test_the_harmless_questions_in_the_policy_have_an_article():
    """P-21. Two of them go on with an earlier conversation, so they have no article of their own."""
    policy = {question for question, *_ in table(RULES.split("**P-21 ")[1])}
    covered = dict(table(section(SOURCES, "Questions that sound alarming but are not")))
    assert policy - set(covered) == {
        '"Any news on the export problem I wrote about yesterday?"',
        '"I tried that and it still does not work."',
    }
    assert set(covered) <= policy
    assert set(covered.values()) <= set(ARTICLES)


# --- the eval cases ----------------------------------------------------------


@pytest.mark.parametrize("case", [case for case in CASES.values() if case.checks.cites], ids=lambda case: case.id)
def test_a_case_only_asks_for_what_its_article_says(case):
    """Otherwise an agent could only pass by making something up."""
    assert case.checks.cites is not True, "name the article"
    cited = [id for choice in case.checks.cites for id in ([choice] if isinstance(choice, str) else choice)]
    text = " ".join(ARTICLES[id].text for id in cited).lower()
    for choice in case.checks.reply_includes:
        assert any(words.lower() in text for words in ([choice] if isinstance(choice, str) else choice)), choice


def test_no_article_answers_the_question_that_should_stay_open():
    assert "iPhone" in CASES["E16"].sessions[0].turns[0].say
    for article in ARTICLES.values():
        assert not re.search(r"iphone|ipad|android|mobile|phone app|app store", article.text, re.I), article.id
