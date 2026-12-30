"""Write the made-up customers, orders, tickets and conversations to data/synthetic/.

    uv run python scripts/make_synthetic_data.py

The stories below are written by hand. A few ordinary old orders are added by a random
generator with a fixed seed, so every run writes exactly the same files. Change the data
here, never in the files. How the numbers for days work is explained in data/synthetic/README.md.
"""

import json
import random
from pathlib import Path

FOLDER = Path(__file__).resolve().parents[1] / "data" / "synthetic"

TOM, PRIYA, MARCUS, LENA = "C-101", "C-102", "C-103", "C-104"
AISHA, DIEGO, HANNAH, KENJI = "C-105", "C-106", "C-107", "C-108"


def customer(id, name, business, joined_day):
    first, last = name.lower().split()
    email = f"{first}.{last}@example.com"
    return {"id": id, "name": name, "business": business, "login": first, "email": email, "joined_day": joined_day}


CUSTOMERS = [
    customer(TOM, "Tom Reyes", "Reyes Carpentry", -400),
    customer(PRIYA, "Priya Nair", "Nair Translations", -200),
    customer(MARCUS, "Marcus Webb", "Webb Garden Design", -1080),
    customer(LENA, "Lena Fischer", "Fischer Photography", -100),
    customer(AISHA, "Aisha Bello", "Bello Bakery", -540),
    customer(DIEGO, "Diego Santos", "Santos Bike Repair", -70),
    customer(HANNAH, "Hannah Cole", "Cole Ceramics", -495),
    customer(KENJI, "Kenji Mori", "Mori Tea Imports", -150),
]


def plan(id, customer, name, period, price, charged_day, renewals, status="active"):
    """`charged_day` is the latest payment. The first one was `renewals` months or years earlier."""
    return {
        "id": id,
        "customer": customer,
        "item": f"{name} plan, {period}ly",
        "price_usd": price,
        "status": status,
        "period": period,
        "charged_day": charged_day,
        "renewals": renewals,
    }


def hardware(id, customer, charged_day, delivery_day, status, item="Receipt scanner", price=89):
    return {
        "id": id,
        "customer": customer,
        "item": item,
        "price_usd": price,
        "status": status,
        "charged_day": charged_day,
        "delivery_day": delivery_day,
    }


ORDERS = [
    plan("45110", MARCUS, "Team", "year", 480, charged_day=-340, renewals=2),
    hardware("45872", MARCUS, -851, -845, "delivered"),
    plan("46702", AISHA, "Plus", "month", 24, charged_day=-14, renewals=17),
    plan("46871", HANNAH, "Plus", "year", 240, charged_day=-120, renewals=1),
    plan("47033", TOM, "Starter", "month", 12, charged_day=-110, renewals=9, status="cancelled"),
    hardware("47250", TOM, -372, -366, "delivered"),
    plan("47498", PRIYA, "Starter", "month", 12, charged_day=-6, renewals=6),
    plan("47902", KENJI, "Plus", "month", 24, charged_day=-17, renewals=4, status="cancelled"),
    plan("48051", LENA, "Starter", "month", 12, charged_day=-4, renewals=3),
    plan("48213", TOM, "Plus", "month", 24, charged_day=-19, renewals=2),
    plan("48240", AISHA, "Plus", "month", 24, charged_day=-74, renewals=0, status="cancelled"),
    plan("48261", DIEGO, "Starter", "month", 12, charged_day=-34, renewals=1, status="payment failed"),
    plan("48377", TOM, "Plus", "month", 24, charged_day=-19, renewals=0),  # the same plan again: a double charge
    hardware("48390", PRIYA, -4, 3, "shipped"),
    hardware("48402", HANNAH, -2, 6, "preparing"),
]


def ordinary_orders(count: int, rng: random.Random) -> list[dict]:
    """Old orders that nobody has a question about. Order numbers go up by about three a day."""
    orders = []
    for _ in range(count):
        buyer = rng.choice([c for c in CUSTOMERS if c["joined_day"] < -300])
        day = rng.randrange(buyer["joined_day"] + 1, -100)
        item, price = rng.choice([("Receipt scanner", 89), ("Scanner carry case", 15)])
        status = rng.choice(["delivered", "delivered", "delivered", "returned"])
        id = str(48420 + 3 * day + rng.randrange(3))
        orders.append(hardware(id, buyer["id"], day, day + rng.randrange(4, 9), status, item, price))
    return orders


def ticket(id, customer, priority, opened_day, closed_day, summary, outcome=None, conversation=None):
    return {
        "id": id,
        "customer": customer,
        "priority": priority,
        "status": "open" if closed_day is None else "closed",
        "opened_day": opened_day,
        "closed_day": closed_day,
        "summary": summary,
        "outcome": outcome,
        "conversation": conversation,
    }


TICKETS = [
    ticket("T-1001", MARCUS, "low", -160, -155, "Idea: group the invoice list by client.", "Passed on to the product team."),
    ticket("T-1002", HANNAH, "normal", -118, -116, "Long client names are cut off in the PDF of an invoice.", "Fixed in an update."),
    ticket(
        "T-1003", AISHA, "high", -74, -73,
        "Sees two payments of $24 for the Plus plan this month and asks why.",
        "Billing confirmed that order 48240 was a duplicate of 46702, cancelled it and refunded $24.",
        "V-01",
    ),
    ticket(
        "T-1004", LENA, "urgent", -52, -52,
        "Got an alert about a sign-in from an unknown device.",
        "It was the customer's own new phone. They changed their password to be safe.",
    ),
    ticket("T-1005", AISHA, "normal", -33, -31, "Asks for a lower price for a second shop.", "Declined. We explained the Team plan instead."),
    ticket(
        "T-1006", LENA, "high", -27, -26,
        "Formal complaint: the email about new prices came two days after the new price was charged.",
        "The support lead wrote to the customer. Price emails now go out 30 days ahead.",
        "V-03",
    ),
    ticket(
        "T-1007", KENJI, "normal", -12, -11,
        "Wants to cancel the Plus plan because the shop is closing.",
        "Cancelled. The plan runs until the paid month ends.",
        "V-04",
    ),
    ticket(
        "T-1008", PRIYA, "normal", -8, -6,
        "Every client gets each payment reminder twice since reminders were switched on.",
        "Fixed. The reminders had been scheduled twice.",
        "V-06",
    ),
    ticket("T-1009", DIEGO, "normal", -2, None, "The payment for order 48261 failed, but the customer's bank says the card is fine."),
    ticket(
        "T-1010", TOM, "normal", -1, None,
        "The CSV export of last year's invoices holds only the header row. Clearing the filters did not help.",
        conversation="V-09",
    ),
]


def conversation(id, customer, channel, day, time, result, tickets, *texts, continues=None):
    """The customer writes first, then customer and agent take turns."""
    messages = [{"from": "agent" if number % 2 else "customer", "text": text} for number, text in enumerate(texts)]
    return {
        "id": id,
        "customer": customer,
        "channel": channel,
        "day": day,
        "time": time,
        "continues": continues,
        "result": result,
        "tickets": tickets,
        "messages": messages,
    }


CONVERSATIONS = [
    conversation(
        "V-01", AISHA, "chat", -74, "10:12", "escalated", ["T-1003"],
        "Hi, I can see two payments of $24 for my Plus plan this month. Why was I charged twice?",
        "I understand how worrying that looks on a statement. Charges are not something I can decide about, so a "
        "person on our team will take this over. Your ticket is T-1003, and they will reply within 1 working day.",
        "All right, I'll wait for that. Thank you.",
        "You're welcome. If you need anything else in the meantime, just write.",
    ),
    conversation(
        "V-02", LENA, "chat", -41, "13:40", "resolved", [],
        "How do I put my logo on my invoices?",
        "Open Settings, go to Invoice design and upload your logo under Logo. It appears on every new invoice from "
        'then on. The article "Add your logo to invoices" shows each step.',
        "Found it, thanks!",
        "Lovely. Enjoy your new invoices.",
    ),
    conversation(
        "V-03", LENA, "email", -27, "09:25", "escalated", ["T-1006"],
        "Hello, your email about the new prices reached me two days after the new price was charged. I would like to "
        "make a formal complaint about that.",
        "I'm sorry for the trouble this is causing, and I understand that you expected to hear about it first. A "
        "person on our team will take your complaint over, because it is not something I can settle. Your ticket is "
        "T-1006, and they will reply within 1 working day.",
    ),
    conversation(
        "V-04", KENJI, "email", -12, "17:05", "escalated", ["T-1007"],
        "Please cancel my Plus plan. I'm closing the shop at the end of the month.",
        "I'm sorry to see you go, and I wish you well with closing the shop. A person on our team makes changes to a "
        "plan, so I'm passing this on. Your ticket is T-1007, and they will reply within 2 working days. If you would "
        'rather do it yourself, open Settings, then Plan, and choose Cancel plan. The article "Cancel your plan" '
        "explains what happens after that.",
    ),
    conversation(
        "V-05", PRIYA, "chat", -9, "15:05", "resolved", [],
        "My clients don't get any payment reminders, although some invoices are three weeks late.",
        "That's annoying when you're waiting to be paid. Reminders only go out when they are switched on: open "
        'Settings, then Reminders, and turn on "Remind clients automatically". They go out every morning. The article '
        '"Send payment reminders" explains the other settings.',
        "They were off. I've switched them on now, thank you.",
        "Great. The first ones go out tomorrow morning.",
    ),
    conversation(
        "V-06", PRIYA, "email", -8, "09:10", "open", ["T-1008"],
        "Hello, about the reminders from yesterday's chat: they went out this morning, but every client got two of "
        "them.",
        "Thank you for telling me, Priya. That is not what you want your clients to see. None of our articles explains "
        "it, so I've opened ticket T-1008 for our team and described what you switched on yesterday. A person will "
        "reply within 2 working days.",
        continues="V-05",
    ),
    conversation(
        "V-07", DIEGO, "chat", -5, "12:10", "resolved", [],
        "How do I export my data to CSV?",
        "Open Reports and choose Export. Pick what you want to export and the dates, choose CSV, and press Export. The "
        'file lands in your downloads folder. The article "Export your data to CSV" has the details.',
        "That worked, thank you.",
        "Glad to hear it.",
    ),
    conversation(
        "V-08", MARCUS, "chat", -3, "16:45", "resolved", [],
        "Is the yearly plan cheaper than paying every month?",
        "Yes. A year costs as much as ten months, so the Team plan is $480 a year instead of $576. You can compare all "
        'plans in the article "Plans and prices".',
        "And how do billing cycles work when you pay by the year?",
        'You pay once, and the plan renews on the same date a year later. The article "How billing cycles work" has '
        "examples.",
        "Clear, thanks.",
        "You're welcome.",
    ),
    conversation(
        "V-09", TOM, "chat", -1, "16:20", "open", ["T-1010"],
        "Hi, I'm trying to export last year's invoices to CSV for my accountant, but the file comes out empty.",
        "That's frustrating when your accountant is waiting. An empty file usually means that a filter is still on. Open "
        'Reports, then Export, press "Clear filters" and pick the whole year again. That comes from the article "Fix '
        'an export that is empty or incomplete".',
        "I cleared the filters and tried twice more. There's only the header row, no invoices.",
        "Thank you for trying that, Tom. None of our articles covers this, so I've opened ticket T-1010 for our team, "
        "with the steps you have tried. A person will reply within 2 working days.",
        "OK, thank you.",
        "You're welcome. I hope your accountant gets the file soon.",
    ),
    conversation(
        "V-10", TOM, "email", 0, "08:50", None, [],
        "Following up on my chat from yesterday about the export issue.",
        continues="V-09",
    ),
]


def write(folder: Path) -> dict[str, int]:
    """Write the four files and return how many records each one holds."""
    orders = sorted(ORDERS + ordinary_orders(5, random.Random(48213)), key=lambda order: order["id"])
    files = {"customers": CUSTOMERS, "orders": orders, "tickets": TICKETS, "conversations": CONVERSATIONS}
    folder.mkdir(parents=True, exist_ok=True)
    for name, records in files.items():
        text = json.dumps(records, indent=2, ensure_ascii=False)
        (folder / f"{name}.json").write_text(text + "\n", encoding="utf-8", newline="\n")
    return {name: len(records) for name, records in files.items()}


if __name__ == "__main__":
    for name, count in write(FOLDER).items():
        print(f"{count:3} {name}")
