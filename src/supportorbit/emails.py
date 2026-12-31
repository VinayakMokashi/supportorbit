"""Finds what is new in an email. Most programs repeat the older mails of the conversation in every answer."""

import re
from itertools import groupby

from supportorbit.kb.answer import LONGEST

OUR_NAME = "Tallybrindle Support"
OUR_ADDRESS = "support@tallybrindle.example.com"  # as in help article KB-24
# How an older mail begins: "> Hello", "From: Ana Ruiz" or "On Tue, 29 Dec 2026, Ana Ruiz <ana@example.org> wrote:"
OLDER = r"^(?:>|\W{0,9}(?:from|von|de|da) ?:|[^\n@]*@.*:\s*$)"
GAP = "\n[This email is too long for us, so a part of it is missing here.]\n"


def new_part(mail: str) -> str:
    """The email without the quotes of what we wrote. We know that already.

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
                if ours and head == above:
                    kept.pop()
            if ours:
                continue
        kept += lines
    new = "".join(kept).strip() or mail.strip()
    room = LONGEST - len(GAP)
    if len(new) > LONGEST and (older := re.search(OLDER, new[:room], flags=re.M | re.I)):
        # What is new stands above the older mail or below it. If it is too long itself, the customer has to hear it.
        above = max(room // 2, older.start())
        new = new[:above] + GAP + new[len(new) - (room - above) :]
    return new


def from_us(head: str) -> bool:
    """Some programs name only the address in "On 12/30/26 10:00, Tallybrindle Support wrote:", and some only the name.

    A date has to stand before the name, because "The Tallybrindle support page says:" is something else.
    """
    when, name, _ = head.lower().partition(OUR_NAME.lower())
    return f"{OUR_ADDRESS}>" in head.lower() or (bool(name) and any(sign.isdigit() for sign in when))
