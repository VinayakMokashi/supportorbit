"""The agent's tools, exactly as docs/tools.md describes them.

They answer with a dictionary. If something is wrong, it holds an `error` and a `message`.
The customer id comes from our app and never from the model.
"""

import re
import sqlite3
from contextlib import closing
from pathlib import Path

from supportorbit.config import SUPPORT_SYSTEM
from supportorbit.support_system import connect, today

DATE_MEANING = {
    "active": "next renewal",
    "payment failed": "day the payment was due",
    "cancelled": "last day of the plan",
    "preparing": "expected delivery",
    "shipped": "expected delivery",
    "delivered": "day it arrived",
    "returned": "day the customer received it",
}

REPLY_WITHIN = {  # rule P-24 of the support policy
    "low": "5 working days",
    "normal": "2 working days",
    "high": "1 working day",
    "urgent": "4 working hours",
}
LONGEST_SUMMARY = 2000

CUSTOMER = re.compile(r"C-[0-9]{3}")
STRANGER = re.compile(r"unverified: .*\S.*", re.DOTALL)  # an email address that belongs to none of our customers

INVALID_CALL = {"error": "invalid_call", "message": "A part of the call is missing or has the wrong type."}
NO_CUSTOMER = {"error": "no_customer", "message": "The call does not say which customer it is for."}
NOT_VERIFIED = {
    "error": "not_verified",
    "message": "We do not know who is writing. An order can only be looked up for somebody who writes from the "
    "address on their account, or who has signed in to chat.",
}
UNAVAILABLE = {"error": "unavailable", "message": "The company's system does not answer."}


def lookup_order(order_id: str, customer_id: str | None, system: Path = SUPPORT_SYSTEM) -> dict:
    if not isinstance(customer_id, str):
        return NO_CUSTOMER
    if STRANGER.fullmatch(customer_id):
        return NOT_VERIFIED
    if not CUSTOMER.fullmatch(customer_id):
        return NO_CUSTOMER
    if not isinstance(order_id, str):
        return INVALID_CALL
    number = "".join(order_id.split()).removeprefix("#")
    if not (len(number) == 5 and number.isascii() and number.isdigit()):
        return {"error": "invalid_order_id", "message": "An order number has five digits."}
    try:
        with closing(connect(system)) as db:
            order = db.execute(
                "SELECT item, status, date FROM orders WHERE id = ? AND customer = ?", (number, customer_id)
            ).fetchone()
    except sqlite3.Error:
        return UNAVAILABLE
    if order is None:  # it does not exist, or it belongs to somebody else: we do not say which
        return {"error": "order_not_found", "message": f"This customer has no order with the number {number}."}
    return {"order_id": number, **order, "date_meaning": DATE_MEANING[order["status"]]}


def create_ticket(
    summary: str,
    priority: str,
    customer_id: str | None,
    conversation_id: str | None = None,
    system: Path = SUPPORT_SYSTEM,
) -> dict:
    if not isinstance(customer_id, str) or not (CUSTOMER.fullmatch(customer_id) or STRANGER.fullmatch(customer_id)):
        return NO_CUSTOMER
    if not (isinstance(summary, str) and isinstance(priority, str) and isinstance(conversation_id, str | None)):
        return INVALID_CALL
    customer_id, summary = savable(customer_id), savable(summary).strip()
    if len(summary) > LONGEST_SUMMARY or not any(character.isalnum() for character in summary):
        return {"error": "invalid_summary", "message": f"The summary is empty or longer than {LONGEST_SUMMARY:,} characters."}
    if priority not in REPLY_WITHIN:
        return {"error": "unknown_priority", "message": "The priority has to be low, normal, high or urgent."}
    try:
        with closing(connect(system)) as db, db:
            ticket = db.execute(
                "INSERT INTO tickets (customer, priority, opened, summary, conversation) VALUES (?, ?, ?, ?, ?)",
                (customer_id, priority, today().isoformat(), summary, conversation_id),
            )
    except sqlite3.Error:
        return UNAVAILABLE
    return {"ticket_id": f"T-{ticket.lastrowid}", "priority": priority, "reply_within": REPLY_WITHIN[priority]}


def savable(text: str) -> str:
    """A browser can send half an emoji. No database can save that, so a question mark takes its place."""
    return text.encode(errors="replace").decode()
