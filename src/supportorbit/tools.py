"""The agent's tools, exactly as docs/tools.md describes them.

They answer with a dictionary. If something is wrong, it holds an `error` and a `message`.
The customer id comes from our app and never from the model.
"""

import re
import sqlite3
from contextlib import closing
from pathlib import Path

from supportorbit.config import SUPPORT_SYSTEM
from supportorbit.support_system import connect

DATE_MEANING = {
    "active": "next renewal",
    "payment failed": "day the payment was due",
    "cancelled": "last day of the plan",
    "preparing": "expected delivery",
    "shipped": "expected delivery",
    "delivered": "day it arrived",
    "returned": "day the customer received it",
}

CUSTOMER = re.compile(r"C-[0-9]{3}")
STRANGER = re.compile(r"unverified: .+", re.DOTALL)  # an email address that belongs to none of our customers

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
