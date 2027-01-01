"""Reads an email. Most programs repeat the older mails of the conversation in every answer."""

import re
from itertools import groupby

from supportorbit.kb.answer import LONGEST

OUR_ADDRESS = "support@tallybrindle.example.com"  # as in help article KB-24
# How an older mail begins: "> Hello", "From: Ana Ruiz" or "On Tue, 29 Dec 2026, Ana Ruiz <ana@example.org> wrote:"
OLDER = r"^(?:>|\W{0,9}(?:from|von|de|da) ?:|[^\n@]*@.*:\s*$)"
GAP = "\n[This email is too long for us, so a part of it is missing here.]\n"


def readable(mail: str) -> str:
    """The email as our agent reads it: all of it, if it is not too long. If it is, what we wrote gets shorter first.

    It cannot simply go. Anybody can write our address above a forged mail, too. When the agent saw nothing of that one
    and the customer asked "Is this really from you?", it said yes.
    """
    text = mail.strip()
    for most in (3000, 1000, 400, 150, 0):  # 150 is enough for the line that says who wrote it
        if len(text) > LONGEST:
            text = shortened(mail, most)
    room = LONGEST - len(GAP)
    if len(text) > LONGEST and (older := re.search(OLDER, text[:room], flags=re.M | re.I)):
        # What is new stands above the older mail or below it. If it is too long itself, the customer has to hear it.
        above = max(room // 2, older.start())
        text = text[:above] + GAP + text[len(text) - (room - above) :]
    return text


def new_part(mail: str) -> str:
    """The email without what we wrote, for the memory and for the search.

    If the customer has typed answers into it, it comes in several pieces. Then it stays, because an answer such as "No,
    it has 14" says nothing without the question.
    """
    remark = GAP.strip()
    text = mail.replace(remark, "")  # with it, the search finds less
    in_pieces = shortened(text, 1).count(remark) > 1
    return (text if in_pieces else shortened(text, 0)).strip() or mail.strip()


def repeats_another(mail: str) -> bool:
    """Is there an older mail in it? Then the new part can depend on it, such as "And how do I do that for my expenses?"."""
    return bool(re.search(OLDER, mail, flags=re.M | re.I))


def shortened(mail: str, most: int) -> str:
    """The email with no more than so many characters of each quote of what we wrote.

    A quote has a ">" in front of each line, and the line above it says who wrote it. Everything else stays: it can be
    an answer inside the quote, an error message, or a mail from somebody else that the customer wants to show us.
    """
    mail = re.sub(rf"\r?\n(?=<?{re.escape(OUR_ADDRESS)}>)", " ", mail)  # Gmail likes to begin a new line there
    kept, ours = [""], False
    for quoted, block in groupby(mail.splitlines(keepends=True), lambda line: line.startswith(">") or not line.strip()):
        lines = list(block)
        quote = "".join(lines).lstrip()
        if quoted and quote:
            above, first = kept[-1].rstrip(), quote.partition("\n")[0].rstrip()  # Apple says it in the first line of the quote
            head = above if above.endswith(":") else first
            if head.endswith(":"):  # if not, an answer stands in the middle, and the quote from above goes on
                ours = from_us(head)
                if ours and head == above and not most:
                    kept.pop()
            if ours and len(quote) > most:
                lines = [quote[:most], GAP] if most else []
        kept += lines
    return "".join(kept).strip()


def from_us(head: str) -> bool:
    """Is this a line such as "On Wed, 30 Dec 2026 at 10:00, Tallybrindle Support <support@...> wrote:"?

    "I got this from Tallybrindle Support:" is none. A mail program always names the time, and nearly all name the address.
    """
    return f"{OUR_ADDRESS}>" in head.lower() and bool(re.search(r"\d[:.]\d\d", head))
