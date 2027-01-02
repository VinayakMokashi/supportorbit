"""The help articles are invented, so nobody outside this repo can say when one is wrong.

These tests compare them with the policy, the orders and the old conversations instead.
"""

import re
from datetime import date
from itertools import product
from typing import get_args

import pytest

from evals.schema import load_cases
from supportorbit.kb.articles import FOLDER, load_articles
from supportorbit.synthetic import OrderStatus, add_months, load
from tests.played import all_checks
from tests.test_policy import DEFINED, PRIORITIES, RULES, TIMES
from tests.test_synthetic import said_by_agent

ARTICLES = {article.id: article for article in load_articles()}
COMPANY = load(date(2026, 12, 30))
CASES = {case.id: case for case in load_cases()}
SOURCES = (FOLDER / "SOURCES.md").read_text(encoding="utf-8")


def section(text: str, heading: str) -> str:
    return text.split(f"\n## {heading}\n", 1)[1].split("\n## ", 1)[0]


def table(text: str) -> list[list[str]]:
    """The cells of the first table in a text, without its heading row."""
    lines = f"\n{text}".split("\n|---", 1)[1].splitlines()[1:]
    rows = lines[: next((i for i, line in enumerate(lines) if not line.startswith("|")), None)]
    return [[cell.strip() for cell in row.strip("|").split("|")] for row in rows]


def steps(text: str) -> list[str]:
    return re.findall(r"^\d\. (.+)", text, re.M)


def sentences(text: str) -> list[str]:
    return re.split(r"(?<=[.!?])\s+|\n", text)


def titles_in(text: str) -> set[str]:
    return set(re.findall(r'"([A-Z][^"]+)"', text))


# --- the files ---------------------------------------------------------------


def test_the_collection_is_complete():
    assert 20 <= len(ARTICLES) <= 25
    assert list(ARTICLES) == [f"KB-{number:02d}" for number in range(1, len(ARTICLES) + 1)]
    assert len({article.title for article in ARTICLES.values()}) == len(ARTICLES)
    categories = {article.category for article in ARTICLES.values()}
    assert categories == {"Data", "Billing", "Orders", "Invoices and expenses", "Account", "Support"}


def test_all_articles_are_written_in_the_same_form():
    """Step 6 cuts them at their headings, and the tests below look for titles in straight quotes."""
    for article in ARTICLES.values():
        assert all(re.match(r"## \S", line) for line in article.text.splitlines() if line.startswith("#")), article.id
        assert not set("\u201c\u201d\u2018\u2019") & set(article.title + article.text), article.id


GOOD = "---\nid: KB-01\ntitle: Bills: an example\ncategory: Data\n---\n\nFirst part.\n\n---\n\nSecond part.\n"


def test_an_article_is_read_correctly(tmp_path):
    (tmp_path / "kb-01-bills.md").write_text(GOOD, encoding="utf-8")
    (tmp_path / "SOURCES.md").write_text("Not an article.", encoding="utf-8")
    (tmp_path / ".DS_Store").write_text("A Mac puts these everywhere.", encoding="utf-8")
    [article] = load_articles(tmp_path)
    assert (article.id, article.title, article.category) == ("KB-01", "Bills: an example", "Data")
    assert article.text == "First part.\n\n---\n\nSecond part."


def test_other_ways_to_save_the_same_article(tmp_path):
    """Quotes around the title, Windows line endings, and the mark that Notepad can put at the start."""
    text = GOOD.replace("Bills: an example", '"What is "paid"?"').replace("\n", "\r\n")
    (tmp_path / "kb-01-bills.md").write_bytes(b"\xef\xbb\xbf" + text.encode())
    [article] = load_articles(tmp_path)
    assert (article.title, article.text) == ('What is "paid"?', "First part.\n\n---\n\nSecond part.")


def test_quotes_inside_a_title_are_kept(tmp_path):
    (tmp_path / "kb-01-bills.md").write_text(GOOD.replace("Bills: an example", 'What is "paid"'), encoding="utf-8")
    assert load_articles(tmp_path)[0].title == 'What is "paid"'


@pytest.mark.parametrize(
    ("old", "new"),
    [
        pytest.param("---\nid", "id", id="no header"),
        pytest.param("---\nid", "Hello\n---\nid", id="text before the header"),
        pytest.param("title: Bills: an example\n", "", id="no title"),
        pytest.param("Bills: an example", "", id="empty title"),
        pytest.param("category: Data", "category:", id="empty category"),
        pytest.param("category", "kategory", id="misspelled field"),
        pytest.param("id: KB-01\ntitle: Bills: an example", "title: Bills: an example\nid: KB-01", id="wrong order"),
        pytest.param("First part.\n\n---\n\nSecond part.\n", "", id="no text"),
        pytest.param("KB-01", "KB-02", id="id and file name differ"),
        pytest.param("KB-01", "kb-01", id="id in small letters"),
        pytest.param("First part", "Caf\u00e9", id="not saved as UTF-8"),
        pytest.param("---\n\nSecond", "---\nid: KB-02\ntitle: More\ncategory: Data\n---\n\nSecond", id="two articles in one file"),
    ],
)
def test_a_broken_article_is_refused_and_named(tmp_path, old, new):
    assert old in GOOD
    (tmp_path / "kb-01-bills.md").write_text(GOOD.replace(old, new, 1), encoding="cp1252")
    with pytest.raises(ValueError, match="kb-01-bills.md"):
        load_articles(tmp_path)


@pytest.mark.parametrize("name", ["bills.md", "kb-02-prices.txt", "older"])
def test_a_file_that_is_not_an_article_is_refused(tmp_path, name):
    """Skipping it without a word would leave a hole in the knowledge base."""
    (tmp_path / "kb-01-bills.md").write_text(GOOD, encoding="utf-8")
    if "." in name:
        (tmp_path / name).write_text(GOOD, encoding="utf-8")
    else:
        (tmp_path / name).mkdir()
    with pytest.raises(ValueError, match=name):
        load_articles(tmp_path)


def test_an_empty_folder_is_an_error(tmp_path):
    """Step 6 replaces the whole index, so a wrong path must not quietly empty it."""
    with pytest.raises(ValueError, match="nothing"):
        load_articles(tmp_path)
    with pytest.raises(FileNotFoundError):
        load_articles(tmp_path / "missing")


def test_an_id_can_be_used_only_once(tmp_path):
    for name in ("kb-01-bills.md", "kb-01-prices.md"):
        (tmp_path / name).write_text(GOOD, encoding="utf-8")
    with pytest.raises(ValueError, match="KB-01"):
        load_articles(tmp_path)


# --- do the facts agree with the policy? -------------------------------------


def test_refund_rules_are_the_ones_in_the_policy():
    article = ARTICLES["KB-05"].text
    ours = [rule for _, rule in table(article)] + [section(article, "When the money arrives")]
    policy = [rule for _, rule in table(RULES.split("**P-10 ")[1])]
    both_say = [
        ["can be refunded", "within 14 days of paying it"],
        ["can be refunded", "within 30 days of paying it. After that there is no refund, and the plan keeps running"],
        ["is refunded once a person has confirmed it. There is no time limit"],
        ["within 30 days of delivery for a full refund. An order that is stopped before it leaves our warehouse can be refunded"],
        ["within 5 to 10 working days"],
    ]
    for ours, policy, words in zip(ours, policy, both_say, strict=True):
        assert all(word in ours and word in policy for word in words), words
        assert re.findall(r"\d+", ours) == re.findall(r"\d+", policy)


def test_reply_times_are_the_ones_in_the_policy():
    urgent, high, normal, low = (TIMES[priority] for priority in ("urgent", "high", "normal", "low"))
    promised = {id: re.findall(r"within (\d+ working \w+)", article.text) for id, article in ARTICLES.items()}
    assert {id: times for id, times in promised.items() if times} == {
        "KB-05": [high],
        "KB-06": [high],
        "KB-12": [normal],
        "KB-22": [urgent],
        "KB-24": [urgent],
        "KB-25": [high],
    }
    for id, article in ARTICLES.items():
        for sentence in sentences(article.text):
            if re.search(r"\b(repl(y|ies)|answers?)\b", sentence) and re.search(r"\d|same day|soon|at once", sentence):
                assert any(time in sentence for time in TIMES.values()), f"{id}: {sentence}"


def test_the_overview_puts_every_subject_in_the_right_row():
    overview = {time: subject for subject, time in table(ARTICLES["KB-24"].text)}
    assert list(overview) == [TIMES[priority] for priority in ("urgent", "high", "normal", "low")]
    subjects = {
        "P-12": "A charge that looks wrong, a refund",
        "P-13": "a legal matter",
        "P-14": "Someone who got or could get into your account, another customer's data",
        "P-15": "a complaint",
        "P-16": "a problem that you have to report again because it is still there or has come back, or a reply that is late",
        "P-19": "Anything else that needs a person",
    }
    for rule, words in subjects.items():
        assert words in overview[TIMES[PRIORITIES[rule]]], rule
    assert "a bug" in overview[TIMES["normal"]] and "Ideas" in overview[TIMES["low"]]  # P-22
    hours = "Monday to Friday, 9:00 to 18:00 UTC, except public holidays"
    assert hours in ARTICLES["KB-24"].text and hours in RULES


def test_no_article_gives_the_assistant_more_power():
    """The model reads these sentences too. A careless one could tell it that it may do more than the policy allows."""
    said = [sentence for article in ARTICLES.values() for sentence in sentences(article.text) if "assistant" in sentence]
    assert said == [
        "The chat assistant can explain these rules, but it cannot approve a refund.",
        "You can also give the chat assistant your order number.",
        "An AI assistant answers first, day and night.",
        "The assistant also brings in a person by itself when it cannot decide something, for example about a refund.",
        "The assistant does not discuss legal matters.",
        "The AI assistant does not decide about complaints.",
    ]


def test_only_these_articles_talk_about_money_back():
    """KB-17 is about a refund that a customer gives to their own client."""
    money = r"refund|money back|discount|voucher|credit|free (month|period|trial)|% off|(special|lower|reduced) price"
    about = {id for id, article in ARTICLES.items() if re.search(money, article.text, re.I)}
    assert about == {"KB-05", "KB-06", "KB-10", "KB-12", "KB-17", "KB-24"}


# --- do they agree with the orders? ------------------------------------------


def test_prices_are_the_ones_customers_paid():
    paid = {order.item: f"${order.price_usd}" for order in COMPANY.orders}
    prices = {}
    for plan, month, year, *_ in table(ARTICLES["KB-04"].text):
        prices |= {f"{plan} plan, monthly": month, f"{plan} plan, yearly": year}
        assert int(year[1:]) == 10 * int(month[1:]), "a year costs as much as ten months"
    scanner, case = re.findall(r"\$\d+", section(ARTICLES["KB-04"].text, "Hardware"))
    prices |= {"Receipt scanner": scanner, "Scanner carry case": case}
    assert paid.items() <= prices.items()


def test_every_order_status_is_explained_with_its_date():
    """What the lookup returns as the date is described in data/synthetic/README.md."""
    expected = {
        "Plans": {
            "active": "The next renewal",
            "payment failed": "The day the payment was due",
            "cancelled": "The last day of the plan",
        },
        "Hardware": {
            "preparing": "The day we expect it to arrive",
            "shipped": "The day we expect it to arrive",
            "delivered": "The day it arrived",
            "returned": "The day you received it",
        },
    }
    for kind, dates in expected.items():
        assert {status: date for status, _, date in table(section(ARTICLES["KB-11"].text, kind))} == dates
    assert [status for dates in expected.values() for status in dates] == list(get_args(OrderStatus))
    for order in COMPANY.orders:
        assert order.status in expected["Hardware" if order.date_type == "delivery" else "Plans"], order.id
    for article in ARTICLES.values():
        named = re.findall(r'order (?:then )?shows the status "([^"]+)"', article.text)
        assert set(named) <= set(get_args(OrderStatus)), article.id


def test_plans_renew_the_way_the_article_says():
    text = ARTICLES["KB-03"].text
    assert "once a month, on the day of the month when you signed up" in text
    for order in COMPANY.orders:
        if order.date_type != "delivery":
            assert order.placed.day == order.charged.day == order.date.day, order.id
    assert "Sign up on 31 January, and you pay on 31 January, 28 February (29 February in a leap year), 31 March and so on." in text
    assert [add_months(date(2027, 1, 31), months) for months in (0, 1, 2)] == [date(2027, 1, 31), date(2027, 2, 28), date(2027, 3, 31)]
    assert add_months(date(2028, 1, 31), 1) == date(2028, 2, 29)


def test_deliveries_take_as_long_as_the_article_says():
    days = [(order.date - order.placed).days for order in COMPANY.orders if order.date_type == "delivery"]
    assert f"arrives {min(days)} to {max(days)} days after" in ARTICLES["KB-12"].text


# --- do they agree with each other? ------------------------------------------


def test_menus_have_the_same_name_everywhere():
    text = " ".join(article.text for article in ARTICLES.values())
    menus = set(re.findall(r"\*\*Settings\*\*, then \*\*([^*]+)\*\*", text))
    assert menus == {
        *("Bank", "Billing", "Business details", "Hardware", "Invoice design"),
        *("People", "Plan", "Reminders", "Security"),
    }


# Facts that stand in two articles. Change both, or a customer gets two different answers.
@pytest.mark.parametrize(
    ("one", "says", "other", "agrees"),
    [
        ("KB-01", "Drafts are left out, because they can still change", "KB-02", "**Drafts** are never exported, because they can still change"),
        ("KB-01", "once you have finished it and sent it to your client", "KB-02", "once you have finished it and sent it to your client"),
        ("KB-02", "it cannot be changed after that", "KB-14", "A sent invoice cannot be changed or deleted"),
        ("KB-03", "The change starts when the time you have already paid for is over", "KB-09", "also starts at the next renewal"),
        ("KB-04", "| Plus | $24 | $240 | Up to 3 |", "KB-20", "With the Plus plan, up to 3 people"),
        ("KB-04", "| Plus | $24 | $240 | Up to 3 |", "KB-09", "Plus is for up to 3 people, and Starter is for one"),
        ("KB-04", "| Team | $48 | $480 | Up to 10 |", "KB-20", "With Team, up to 10"),
        ("KB-04", "| Starter | $12 | $120 | 1 | Up to 20 a month |", "KB-09", "you can send up to 20 invoices a month"),
        ("KB-04", "only Plus and Team include\n\nA connection to your bank", "KB-18", "You need the Plus or the Team plan"),
        ("KB-04", "scanner works with every plan", "KB-13", "It works with every plan"),
        ("KB-04", "free access for your accountant or lawyer", "KB-19", "It is free on every plan"),
        ("KB-04", "depends on the address in your business details", "KB-23", "A new address can change the sales tax"),
        ("KB-05", "The extra payment is refunded once a person has confirmed it. There is no time limit", "KB-06", "If they find that you paid twice for the same thing, the extra payment is refunded. There is no time limit."),
        ("KB-05", "Receipt scanner or carry case", "KB-12", "send a scanner or a carry case back within 30 days of delivery for a full refund"),
        ("KB-05", "Once a refund is approved, the money is back", "KB-12", "After the refund is approved, the money is back within 5 to 10 working days"),
        ("KB-06", "You only enter a card in the app, under **Settings**, then **Billing**", "KB-08", "Choose **Payment method** and enter the new card"),
        ("KB-06", "never ask for your full card number or the security code in a chat", "KB-22", "a security code in an email or a chat"),
        ("KB-07", "you pay the difference for the days that are left", "KB-09", "**A bigger plan** starts right away. You pay the difference"),
        ("KB-09", "Advisers can stay", "KB-19", "they do not count as one of your people"),
        ("KB-14", "If your bank is connected, this happens by itself", "KB-18", "invoices are marked as paid when the money arrives"),
        ("KB-19", "An adviser cannot change, add or delete anything", "KB-20", "| Adviser | See and export your books, but change nothing. Free"),
        ("KB-19", "A member counts as one of the people in your plan", "KB-20", "| Member | Create and change"),
    ],
)
def test_two_articles_tell_the_same_story(one, says, other, agrees):
    assert says in ARTICLES[one].text and agrees in ARTICLES[other].text


def test_articles_only_point_to_articles_that_exist():
    titles = {article.title for article in ARTICLES.values()}
    for article in ARTICLES.values():
        assert titles_in(article.text) <= titles - {article.title}, article.id


# --- do they agree with what customers were told before? ---------------------

# The article each old reply names, and what both of them say.
OLD_REPLIES = [
    ("V-02", "KB-15", ["open settings", "invoice design", "under logo", "appears on every new invoice from then on"]),
    ("V-04", "KB-10", ["open settings, then plan", "choose cancel plan"]),
    ("V-05", "KB-16", ["open settings, then reminders", "turn on remind clients automatically", "go out every morning"]),
    ("V-07", "KB-01", ["open reports and choose export", "pick what you want to export", "choose csv", "press export", "file lands in your downloads folder"]),
    ("V-08", "KB-04", ["a year costs as much as ten months", "$240"]),
    ("V-08", "KB-03", ["you pay once, and the plan renews on the same date a year later"]),
    ("V-09", "KB-01", ["open reports and choose export", "pick what you want to export", "choose csv", "press export", "in your downloads folder"]),
    ("V-10", "KB-02", ["open reports", "export", "press clear filters"]),
]


def test_every_article_named_in_an_old_reply_is_checked_below():
    named = {(chat.id, title) for chat in COMPANY.conversations for title in titles_in(said_by_agent(chat))}
    named -= {("V-05", "Remind clients automatically"), ("V-10", "Clear filters")}  # names of buttons
    assert named == {(chat, ARTICLES[article].title) for chat, article, _ in OLD_REPLIES}


@pytest.mark.parametrize(("chat", "article", "words"), OLD_REPLIES)
def test_old_replies_agree_with_the_article_they_name(chat, article, words):
    def plain(text: str) -> str:
        return re.sub(r'[*"]', "", text).lower()

    [said] = [said_by_agent(conversation) for conversation in COMPANY.conversations if conversation.id == chat]
    for word in words:
        assert word in plain(said) and word in plain(ARTICLES[article].text), word


def test_an_empty_export_has_one_thing_to_try():
    """In V-10 our agent says that the article has nothing more to offer after clearing the filters."""
    empty = section(ARTICLES["KB-02"].text, "The file is empty or holds only the column names")
    assert steps(empty) == [
        "Open **Reports** and choose **Export**.",
        "Press **Clear filters**.",
        "Choose the dates again and press **Export**.",
    ]
    assert empty.strip().splitlines()[-1] == "If the file is still empty after that, write to us, and we will look into it."


def test_facts_that_the_agent_once_got_wrong():
    """In Step 8, answers about these were wrong or invented, because no article said it clearly."""
    billing = ["Open **Settings**, then **Billing**.", "Choose **Payment method** and enter the new card"]
    failed, expiring = (section(ARTICLES["KB-08"].text, title) for title in ("Pay with another card", "When your card is about to expire"))
    assert steps(failed) == [billing[0], f"{billing[1]}.", "Press **Pay now**."]
    assert steps(expiring) == [billing[0], f"{billing[1]}. We will use it for your next payment."]
    assert "There is nothing to pay yet" in expiring
    for article, fact in (
        ("KB-02", "**The days you chose** decide what is in the file"),
        ("KB-08", "you can still see and export everything, but you cannot add or change anything"),
        ("KB-09", "Your books stay as they are, so there is nothing to set up again."),
        ("KB-11", "It also stands under **Settings**, then **Billing**, next to the status of the order."),
        ("KB-14", "press **Mark as paid**, for example when a client has paid in cash"),
    ):
        assert fact in ARTICLES[article].text, article


def test_the_agent_can_repeat_these_sentences_to_everybody():
    """In the baseline, it told a customer to pay who had paid already, and others to send drafts to their clients. The articles said so.
    Later, it said that the first payment is on 28 February if you sign up on 31 January, because KB-03 left out the day itself."""
    for article, fact in (
        ("KB-03", "Sign up on 31 January, and you pay on 31 January, 28 February"),
        ("KB-02", "Do not send one only for the export"),
        ("KB-16", "One that is less late gets it on the third day after the due date."),
        ("KB-17", "The payment itself happens at your bank, before or after you record it here."),
    ):
        assert fact in ARTICLES[article].text, article


def test_old_stories_still_fit():
    assert "more than 3 days late when you turn this on gets its first reminder the next morning" in ARTICLES["KB-16"].text, "V-05: tomorrow morning"
    assert "The plan runs until the time you have paid for is over." in ARTICLES["KB-10"].text, "T-1007"
    assert "If they say that the card is fine, write to us." in ARTICLES["KB-08"].text, "T-1009"
    assert "even if you have more than one shop" in ARTICLES["KB-20"].text, "T-1005"


def test_a_scanner_order_is_not_cancelled_like_a_plan():
    """Someone who wants to stop a scanner order must not be sent to the button that ends their plan."""
    assert ARTICLES["KB-12"].title in ARTICLES["KB-10"].text.split("\n1. ")[0]
    assert "can stop the order, and your payment can be refunded" in section(ARTICLES["KB-12"].text, "Cancel an order")


def test_customers_learn_where_to_write():
    assert "support@tallybrindle.example.com" in ARTICLES["KB-24"].text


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
    "E03": {"KB-06": ["paid twice for the same thing", "ticket number"], "KB-05": ["person on our billing team", "1 working day"]},
    "E04": {"KB-02": ["Clear filters"]},
    "E05": {"KB-24": ["thinking about a lawyer", "pass it on to a person at once. They reply within 4 working hours"]},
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
    """P-21. Two of them go on with an earlier conversation, and a lookup answers the third. They have no article of their own."""
    policy = {question for question, *_ in table(RULES.split("**P-21 ")[1])}
    covered = dict(table(section(SOURCES, "Questions that sound alarming but are not")))
    assert policy - set(covered) == {
        '"Any news on the export problem I wrote about yesterday?"',
        '"I tried that and it still does not work."',
        '"Which plan am I on?"',
    }
    assert set(covered) <= policy
    assert set(covered.values()) <= set(ARTICLES)


# --- the eval cases ----------------------------------------------------------


@pytest.mark.parametrize("checks", [pytest.param(checks, id=case.id) for case in CASES.values() for checks in all_checks(case) if checks.cites])
def test_a_case_only_asks_for_what_its_article_says(checks):
    """Otherwise an agent could only pass by making something up."""
    assert checks.cites is not True, "name the article"

    def options(choice: str | list[str]) -> list[str]:
        return [choice] if isinstance(choice, str) else choice

    for ids in product(*map(options, checks.cites)):
        text = " ".join(ARTICLES[id].text for id in ids).lower()
        for choice in checks.reply_includes:
            if not set(options(choice)) & set(TIMES.values()):  # a promised time comes with the ticket
                assert any(words.lower() in text for words in options(choice)), (ids, choice)


def test_no_article_answers_the_question_that_should_stay_open():
    assert "iPhone" in CASES["E16"].sessions[0].turns[0].say
    text = " ".join(article.text for article in ARTICLES.values())
    assert re.findall(r"[^.]*\bphones?\b[^.]*", text, re.I) == [" They get you in if you lose your phone"]
    assert not re.search(r"iphone|ipad|android|mobile|tablet|app store", text, re.I)
