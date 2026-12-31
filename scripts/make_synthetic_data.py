"""Write the made-up customers, orders, tickets and conversations to data/synthetic/.

    uv run python scripts/make_synthetic_data.py

Every record is written by hand, so each run writes exactly the same files. Change the data
here, never in the files. How the numbers for days work is explained in data/synthetic/README.md.
"""

import json
from pathlib import Path

FOLDER = Path(__file__).resolve().parents[1] / "data" / "synthetic"

TOM, PRIYA, MARCUS, LENA = "C-101", "C-102", "C-103", "C-104"
AISHA, DIEGO, HANNAH, KENJI = "C-105", "C-106", "C-107", "C-108"


def customer(id, name, trade, joined_day):
    first, last = name.lower().split()
    email = f"{first}.{last}@example.com"
    return {"id": id, "name": name, "trade": trade, "login": first, "email": email, "joined_day": joined_day}


CUSTOMERS = [
    customer(TOM, "Tom Reyes", "carpenter", -400),
    customer(PRIYA, "Priya Nair", "translator", -200),
    customer(MARCUS, "Marcus Webb", "garden designer", -1080),
    customer(LENA, "Lena Fischer", "photographer", -100),
    customer(AISHA, "Aisha Bello", "bakery", -540),
    customer(DIEGO, "Diego Santos", "bike repair shop", -70),
    customer(HANNAH, "Hannah Cole", "ceramics studio", -495),
    customer(KENJI, "Kenji Mori", "tea shop", -150),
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


# Order numbers go up with time, by about three a day.
ORDERS = [
    plan("45110", MARCUS, "Team", "year", 480, charged_day=-340, renewals=2),
    hardware("45872", MARCUS, -851, -845, "delivered"),
    plan("46702", AISHA, "Plus", "month", 24, charged_day=-14, renewals=17),
    hardware("46924", MARCUS, -499, -494, "delivered", "Scanner carry case", 15),
    plan("46965", HANNAH, "Plus", "year", 240, charged_day=-120, renewals=1),
    hardware("47107", HANNAH, -438, -433, "returned"),
    plan("47240", TOM, "Starter", "month", 12, charged_day=-110, renewals=9, status="cancelled"),
    hardware("47250", TOM, -372, -366, "delivered"),
    hardware("47379", AISHA, -347, -341, "delivered"),
    hardware("47402", AISHA, -339, -333, "delivered", "Scanner carry case", 15),
    hardware("47633", TOM, -262, -255, "delivered", "Scanner carry case", 15),
    plan("47850", PRIYA, "Starter", "month", 12, charged_day=-6, renewals=6),
    plan("47902", KENJI, "Plus", "month", 24, charged_day=-17, renewals=4, status="cancelled"),
    plan("48051", LENA, "Starter", "month", 12, charged_day=-4, renewals=3),
    plan("48213", TOM, "Plus", "month", 24, charged_day=-19, renewals=2),
    plan("48240", AISHA, "Plus", "month", 24, charged_day=-74, renewals=0, status="cancelled"),
    plan("48261", DIEGO, "Starter", "month", 12, charged_day=-34, renewals=1, status="payment failed"),
    plan("48377", TOM, "Plus", "month", 24, charged_day=-19, renewals=0),  # the same plan again: a double charge
    hardware("48390", PRIYA, -4, 3, "shipped"),
    hardware("48402", HANNAH, -2, 6, "preparing"),
]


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
        "T-1003", AISHA, "high", -72, -71,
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
        "Formal complaint: the app was down for a morning, and the customer only heard about it hours later.",
        "The support lead wrote to the customer. News about an outage now goes out within 30 minutes.",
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
        conversation="V-10",
    ),
]


def conversation(id, customer, channel, day, time, result, tickets, *texts, continues=None, note=None):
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
        "note": note,
    }


def note(issue, tried, summary, solved=False):
    """What our agent would have written down afterwards. Without the status of an order, dates and amounts."""
    return {"issue": issue, "tried": tried, "summary": summary, "solved": solved}


CONVERSATIONS = [
    conversation(
        "V-01", AISHA, "chat", -72, "10:12", "escalated", ["T-1003"],
        "Hi, I can see two payments of $24 for my Plus plan this month. Why was I charged twice?",
        "I understand how worrying that looks on a statement. Charges are not something I can decide about, so a "
        "person on our team will take this over. Your ticket is T-1003, and they will reply within 1 working day.",
        "All right, I'll wait for that. Thank you.",
        "You're welcome. If you need anything else in the meantime, just write.",
        note=note(
            "Sees two payments for the Plus plan in the same month, and asks why.",
            "",
            "A person took over, because only people can check a payment. The customer agreed to wait.",
        ),
    ),
    conversation(
        "V-02", LENA, "chat", -41, "13:40", "resolved", [],
        "How do I put my logo on my invoices?",
        "Open Settings, go to Invoice design and upload your logo under Logo. It appears on every new invoice from "
        'then on. The article "Add your logo to invoices" shows each step.',
        "Found it, thanks!",
        "Lovely. Enjoy your new invoices.",
        note=note(
            "Asks how to put a logo on invoices.",
            "",
            "Got the steps and found the place.",
            solved=True,
        ),
    ),
    conversation(
        "V-03", LENA, "email", -27, "09:25", "escalated", ["T-1006"],
        "Hello, the app was down for most of yesterday morning, and I only heard about it from you in the afternoon. I "
        "would like to make a formal complaint about that.",
        "I'm sorry for the trouble this caused, and I understand how unsettling it is to be left without any news. A "
        "person on our team will take your complaint over, because it is not something I can settle. Your ticket is "
        "T-1006, and they will reply within 1 working day.",
        note=note(
            "Formal complaint: says that the app was down for a morning, and that the news about it came only hours later.",
            "",
            "A person took over.",
        ),
    ),
    conversation(
        "V-04", KENJI, "email", -12, "17:05", "escalated", ["T-1007"],
        "Please cancel my Plus plan. I'm closing the shop at the end of the month.",
        "I'm sorry to see you go, and I wish you well with closing the shop. A person on our team makes changes to a "
        "plan, so I'm passing this on. Your ticket is T-1007, and they will reply within 2 working days. If you would "
        'rather do it yourself, open Settings, then Plan, and choose Cancel plan. The article "Cancel your plan" '
        "explains what happens after that.",
        note=note(
            "Wants to cancel the Plus plan because the shop is closing.",
            "",
            "Passed on to a person. Also got the steps for cancelling the plan alone.",
        ),
    ),
    conversation(
        "V-05", PRIYA, "chat", -9, "15:05", "resolved", [],
        "My clients don't get any payment reminders, although some invoices are three weeks late.",
        "That's annoying when you're waiting to be paid. Reminders only go out when they are switched on: open "
        'Settings, then Reminders, and turn on "Remind clients automatically". They go out every morning. The article '
        '"Send payment reminders" explains the other settings.',
        "They were off. I've switched them on now, thank you.",
        "Great. The first ones go out tomorrow morning.",
        note=note(
            "Clients get no payment reminders, although invoices are overdue.",
            "Switched on automatic reminders in Settings, Reminders.",
            "Reminders had been switched off.",
            solved=True,
        ),
    ),
    conversation(
        "V-06", PRIYA, "email", -8, "09:10", "open", ["T-1008"],
        "Hello, about the reminders from yesterday's chat: they went out this morning, but every client got two of "
        "them.",
        "Thank you for telling me, Priya. That is not what you want your clients to see. None of our articles explains "
        "it, so I've opened ticket T-1008 for our team and described what you switched on yesterday. A person will "
        "reply within 2 working days.",
        continues="V-05",
        note=note(
            "Every client gets each payment reminder twice.",
            "Had switched on automatic reminders the day before.",
            "No help article explains it, so a ticket was opened.",
        ),
    ),
    conversation(
        "V-07", DIEGO, "chat", -5, "12:10", "resolved", [],
        "How do I export my data to CSV?",
        "Open Reports and choose Export. Pick what you want to export and the dates, choose CSV, and press Export. The "
        'file lands in your downloads folder. The article "Export your data to CSV" has the details.',
        "That worked, thank you.",
        "Glad to hear it.",
        note=note(
            "Asks how to export data to CSV.",
            "",
            "Got the steps, and they worked.",
            solved=True,
        ),
    ),
    conversation(
        "V-08", AISHA, "chat", -3, "16:45", "resolved", [],
        "Is the yearly Plus plan cheaper than paying every month?",
        "Yes. A year costs as much as ten months, so the Plus plan is $240 a year instead of $288. You can compare all "
        'plans in the article "Plans and prices".',
        "And how do billing cycles work when you pay by the year?",
        'You pay once, and the plan renews on the same date a year later. The article "How billing cycles work" has '
        "examples.",
        "Clear, thanks.",
        "You're welcome.",
        note=note(
            "Asks whether the Plus plan is cheaper by the year, and how the billing works then.",
            "",
            "Got both answers from the help articles.",
            solved=True,
        ),
    ),
    conversation(
        "V-09", MARCUS, "chat", -2, "08:30", "resolved", [],
        "how do i export my data to csv",
        "Open Reports and choose Export. Pick what you want to export and the dates, choose CSV, and press Export. You "
        'will find the file in your downloads folder. The article "Export your data to CSV" has the details.',
        "Great, got it.",
        "Good to hear.",
        note=note(
            "Asks how to export data to CSV.",
            "",
            "Got the steps, and they worked.",
            solved=True,
        ),
    ),
    conversation(
        "V-10", TOM, "chat", -1, "16:20", "open", ["T-1010"],
        "Hi, I'm trying to export last year's invoices to CSV for my accountant, but the file comes out empty.",
        "That's frustrating when your accountant is waiting. An empty file usually means that a filter is still on. Open "
        'Reports, then Export, press "Clear filters" and pick the whole year again. That comes from the article "Fix '
        'an export that is empty or incomplete".',
        "I cleared the filters and tried twice more. There's only the header row, no invoices.",
        "Thank you for trying that, Tom. The article has nothing more to try, so I've opened ticket T-1010 for our "
        "team, with the steps you have taken. A person will reply within 2 working days.",
        "OK, thank you.",
        "You're welcome. I hope your accountant gets the file soon.",
        note=note(
            "The CSV export of last year's invoices holds only the header row. The customer's accountant is waiting for the file.",
            "Cleared the filters, picked the whole year again and exported twice more.",
            "The help article has no other idea, so a ticket was opened. The customer agreed to wait.",
        ),
    ),
    conversation(
        "V-11", TOM, "email", 0, "08:50", None, [],
        "Following up on my chat from yesterday about the export issue.",
        continues="V-10",
    ),
]


def write(folder: Path) -> dict[str, int]:
    """Write the four files and return how many records each one holds."""
    files = {"customers": CUSTOMERS, "orders": ORDERS, "tickets": TICKETS, "conversations": CONVERSATIONS}
    folder.mkdir(parents=True, exist_ok=True)
    for name, records in files.items():
        text = json.dumps(records, indent=2, ensure_ascii=False)
        (folder / f"{name}.json").write_text(text + "\n", encoding="utf-8", newline="\n")
    return {name: len(records) for name, records in files.items()}


if __name__ == "__main__":
    for name, count in write(FOLDER).items():
        print(f"{count:3} {name}")
