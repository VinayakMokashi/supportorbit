"""Takes passwords, card numbers and security codes out of a message before anybody else sees it (rule P-29).

This happens at the door, so they cannot get to the model, or into a ticket, a note or a record.
It finds the usual ways to write them. Somebody who writes "I log in with Blue-Otter-19" gets past it.
"""

import re

# In the groups that stand on a card, or without any gaps. Three order numbers in a row are no card.
CARD = r"(?<![\d-])(?:\d{13,19}|\d{4}(?:[\s.-]{1,3}\d{4}){3}(?:[\s.-]{1,3}\d{1,3})?|\d{4}[\s.-]{1,3}\d{6}[\s.-]{1,3}\d{4,5})(?![\d-])"

KIND = "security|card|verification|confirmation|authentication|access|login|log-in|sign-in|one-time|2fa"
CODE = rf"\b((?:PIN|TAN|OTP|CV[VC]2?|passcode|(?:{KIND}) code)\b(?:\s+(?:is|was|number|code))*\s*[:=]?\s*)\d{{3,8}}\b"
# "The code you sent me is 482913": most codes for signing in have six digits. An error code stays, because the team needs it.
SENT_CODE = r"(?<!error )\b((?:code|código)\b[^.?!\n\d]{0,40})\b\d{6}\b"
CODE_OF_A_CARD = r"\b(code\W+(?:is\s+)?)\d{3,4}\b"  # only next to a card number: "code 404" is something else

WORD = r"\b(?:password|passcode|passphrase|passwort|kennwort|contraseña|mot de passe|pwd?|pass(?=\s*[:=]))"
IS = "is|was|ist|war|es|era|est|était"
QUOTED = "\"[^\"\n]+\"|'[^'\n]+'|“[^”\n]+”|„[^“\n]+“|«[^»\n]+»"
QUESTION = "how|what|why|when|where|who|can|could|do|does|did|is|are|i|it|my|the|please|help|not|no"  # "Forgot password: how do I..."
# Six characters or more with a letter and a digit, or six digits. An order number has five. But no email address,
# and no number of a ticket or an article.
LOOKS_LIKE_ONE = r"(?!\S+@\S+\.\w)(?![A-Z]{1,2}-\d+\b)(?:(?=\S*\d)(?=\S*[a-z])\S{6,}|\d{6}\S*)"
PASSWORDS = [
    rf"({WORD}\s*[:=]\s*)(?!(?:{QUESTION})\b)(?:{QUOTED}|\S+)",
    # "My password is wrong" holds no secret. So here it needs a digit or a sign, or it stands in quotes.
    rf"({WORD}\s+(?:{IS})\s+)(?:{QUOTED}|(?=\S*(?:\d|[^\s\w.,!?')]))\S+)",
    rf"({WORD}\s+)(?:{QUOTED}|{LOOKS_LIKE_ONE})",
    rf"({WORD}\b[^.?!\n]{{0,30}}?\b(?:{IS}|to|zu|auf|a|en)\s+)(?:{QUOTED}|{LOOKS_LIKE_ONE})",  # "I changed my password to ..."
]


def without_secrets(text: str) -> str:
    without_cards = re.sub(CARD, lambda found: "[card number removed]" if is_card(found[0]) else found[0], text)
    if without_cards != text:
        text = re.sub(CODE_OF_A_CARD, r"\1[code removed]", without_cards, flags=re.I)
    for code in (CODE, SENT_CODE):
        text = re.sub(code, r"\1[code removed]", text, flags=re.I)
    for password in PASSWORDS:
        text = re.sub(password, r"\1[password removed]", text, flags=re.I)
    return text


def is_card(number: str) -> bool:
    """Card numbers carry a check digit, which other long numbers only have by chance."""
    digits = [int(digit) for digit in number if digit.isdigit()]
    doubled = [digit * 2 - 9 * (digit > 4) for digit in digits[-2::-2]]
    return (sum(digits[-1::-2]) + sum(doubled)) % 10 == 0
