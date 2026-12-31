"""The case note: what the next conversation has to know about this one."""

import json
import re
from calendar import month_abbr, month_name
from datetime import date

from supportorbit.kb.answer import finished_text
from supportorbit.llm import LLM
from supportorbit.memory import Record
from supportorbit.prompts import case_note_prompt, said_by
from supportorbit.tools import savable

TEXTS, FLAGS = ("issue", "tried", "summary"), ("unanswered", "solved")
SHAPE = {
    "type": "object",
    "properties": {name: {"type": "string"} for name in TEXTS} | {name: {"type": "boolean"} for name in FLAGS},
    "required": [*TEXTS, *FLAGS],
    "additionalProperties": False,
}
LEFT_OUT = "[left out]"
STATUS = {  # every status of an order, and how else help article KB-11 or a note may say it
    "active": "active|paid and running|plan is running",
    "payment failed": "payment (?:has |had )?failed|failed payment|payment (?:did not|didn't) go through",
    "cancelled": "cancell?ed|(?:will not|won't) renew",
    "preparing": "preparing|being prepared|(?:being )?packed|packing",
    "shipped": "shipped|on (?:its|the) way|left (?:our|the) warehouse",
    "delivered": "delivered|arrived",
    "returned": "returned|sent (?:it )?back",
}
NUMBER = r"\d(?:[\d.,]*\d)?"
AMOUNT = rf"(?:[$€£]|\b(?:USD|EUR|GBP)) ?{NUMBER}|\b{NUMBER} ?(?:[$€£]|(?:(?:US )?dollars?|euros?|pounds?|USD|EUR|GBP)\b)"
SMALL_NUMBERS = ["zero", "one|a", *"two three four five six seven eight nine ten eleven twelve".split()]


def update_note(record: Record, looked_up: list[dict], llm: LLM) -> None:
    """Write the note anew from the whole conversation. If that fails, the old one stays.

    `looked_up` are the orders that the agent has seen. None of that may get into the note: tomorrow it
    can be wrong. The prompt says so. If the model writes it all the same, we take out what we find.
    """
    said = "\n".join(said_by(message.sender, message.text) for message in record.messages)
    answer = llm.create(
        purpose="case note",
        system=case_note_prompt(),
        messages=[{"role": "user", "content": said}],
        effort="low",
        max_tokens=2048,
        output_config={"format": {"type": "json_schema", "schema": SHAPE}},
    )
    note = json.loads(finished_text(answer))
    today = record.messages[-1].sent.date()
    said = "\n".join(message.text for message in record.messages if message.sender == "customer")
    by_customer = re.sub("^>.*", "", said, flags=re.M)  # in an email, this can be what we wrote: "> It has shipped."
    for name in TEXTS:
        # The summary says what we found out. "Has it shipped?" is no reason to write down there that it has.
        may_repeat = "" if name == "summary" else by_customer
        setattr(record, name, without_facts(savable(note[name]), looked_up, today, may_repeat))
    for name in FLAGS:
        setattr(record, name, note[name])
    record.noted = len(record.messages)


def without_facts(text: str, looked_up: list[dict], today: date, by_customer: str = "") -> str:
    """The text without anything that may have changed by next time: the date and the status of an order, and amounts.

    What the customer said may stay, because it is what they claim. Only the exact date always goes.
    """
    for order in looked_up:
        day = date.fromisoformat(order["date"])
        text = replace(spellings(day), text)
        for fact in (STATUS[order["status"]], f"{day:%A}", f"in (?:{day:%B}|{day:%b})", from_today(day, today)):
            if not re.search(rf"\b(?:{fact})\b", by_customer, re.I):
                text = replace(fact, text)
    amounts = {value(amount) for amount in re.findall(AMOUNT, by_customer, re.I)}
    return re.sub(AMOUNT, lambda found: found[0] if value(found[0]) in amounts else LEFT_OUT, text, flags=re.I)


def replace(fact: str, text: str) -> str:
    return re.sub(rf"\b(?:{fact})\b", LEFT_OUT, text, flags=re.I)


def spellings(day: date) -> str:
    """Finds this day in all the usual forms."""
    number, month = rf"0?{day.day}(?:st|nd|rd|th)?", rf"(?:{month_name[day.month]}|{month_abbr[day.month]}\b\.?)"
    year, short_year = rf"(?:,? {day.year})?", f"(?:{day:%Y}|{day:%y})"
    return "|".join(
        [
            day.isoformat(),
            rf"{number}(?: of)? {month}{year}",
            rf"{month} {number}{year}",
            rf"0?{day.day}[./-]0?{day.month}[./-]{short_year}",
            rf"0?{day.month}[./-]0?{day.day}[./-]{short_year}",
            rf"0?{day.day}[./]0?{day.month}",
            rf"0?{day.month}/0?{day.day}",
        ]
    )


def from_today(day: date, today: date) -> str:
    """Finds this day in forms such as "tomorrow", "in three days" and "2 weeks ago".

    A note is read later, so our instructions ask for "the next day" instead of "tomorrow".
    """
    days = (day - today).days
    if abs(days) <= 1:
        return {-1: "yesterday|the (?:day before|previous day)", 0: "today|that day", 1: "tomorrow|the (?:next day|day after|following day)"}[days]
    return rf"(?:in )?(?:{how_many(abs(days))} days|{how_many(abs(days) // 7)} weeks?)(?: ago| from now)?"


def how_many(number: int) -> str:
    return f"(?:{number}|{SMALL_NUMBERS[number]})" if number < len(SMALL_NUMBERS) else str(number)


def value(amount: str) -> str:
    """$24, $24.00 and 24 dollars are the same amount."""
    return re.sub(r"[.,]00$", "", re.sub(r"[^\d.,]", "", amount))
