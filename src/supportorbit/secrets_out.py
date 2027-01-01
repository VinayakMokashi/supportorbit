"""Takes passwords, card numbers and security codes out of a message before anybody else sees it (rule P-29).

This happens at the door, so they cannot get to the model, or into a ticket, a note or a record.
It finds the usual ways to write them. Somebody who writes "I log in with Blue-Otter-19" gets past it.
"""

import re

IS = "is|was|are|were|ist|war|lautet|heißt|es|era|est|était"
QUOTED = "|".join(
    [r'"[^"\n]+"', r"'[^\n]+?'(?!\w)", "`[^`\n]+`", "“[^”\n]+”", r"‘[^\n]+?’(?!\w)", "„[^“”\n]+[“”]", "«[^»\n]+»", "»[^«\n]+«"]
)
# Six characters or more with a letter and a digit, or six digits. An order number has five. But no email address, no
# link, and no number of a ticket, an article or an invoice, in brackets or not.
LOOKS_SECRET = (
    r"(?![^\s@]{1,99}@\S+\.\w|https?://)(?![(\[]?(?-i:[A-Z]{1,4})-[\d-]*\d(?![\w-]))"
    r"(?:(?=\S*\d)(?=\S*[a-z])\S{6,}|\d{6}\S*)"
)
# "The password that I use here is ...", but not "I forgot my password, and my invoice is ..."
SOMETHING_ELSE = r"(?:and|but) (?:my|the|our)\b(?! (?:(?:new|old|other|first|second|current|temporary) )?(?:one|password|number)\b)"
SIGN = r"(?:[^.?!\n]|[.](?=\w))"  # up to the end of the sentence, but the point in an address is none
WORDS_BETWEEN = rf"(?:(?!\b(?:{SOMETHING_ELSE})){SIGN}){{0,60}}?"
NO_ORDER_BETWEEN = rf"(?:(?!\b(?:(?:invoice|order|receipt|ticket)\b|{SOMETHING_ELSE})){SIGN}){{0,60}}?"

# --- cards

NO_CARD = "[card number removed]"
UNSEEN = "\x1f"  # a sign that counts as a space, and that nobody types
# A line can end inside the number. In an older mail, the next line then begins with signs such as "> > ".
BETWEEN = rf"(?:\n[{UNSEEN} ]*|[\s.-]){{1,3}}"
# In the groups that stand on a card, or without any gaps. Three order numbers in a row are no card.
CARD = re.compile(
    rf"(?<!\d)(?:\d{{13,19}}|\d{{4}}{BETWEEN}\d{{6}}{BETWEEN}\d{{4,5}}"
    rf"|(?P<sixteen>\d{{4}}(?:{BETWEEN}\d{{4}}){{3}})(?:{BETWEEN}\d{{1,3}})?)(?!\d)"
)
# These two only count next to a card number: "code 404" is something else.
CODES_OF_A_CARD = [
    # right behind the number, or behind the date: "4242 4242 4242 4242, valid until 04/29, 123"
    rf"({re.escape(NO_CARD)}(?:(?:\W+[a-z]+){{0,3}}?\W+(?:0?[1-9]|1[0-2])\s?[/.-]?\s?(?:20)?\d\d)?[^\w$€£]+)\d{{3,4}}(?!\d)",
    r"\b(code\W+(?:is\s+)?)\d{3,4}\b",
]

# --- codes

KIND = "security|card|verification|confirmation|authentication|access|login|log-in|sign-in|one-time|2fa|backup|recovery"
CODE = (
    # In India, a PIN code with six digits is a postal code.
    rf"\b(?:PIN(?! code:? \d{{3}} ?\d{{3}}\b)|TAN|OTP|CV[VC]2?|passcode|(?:{KIND}) code"
    r"|sicherheitscode|bestätigungscode|prüfziffer|code de (?:sécurité|vérification)|código de (?:seguridad|verificación))\b"
)
OTHER_CODES = "".join(
    rf"(?<!\b{kind}[ -])"
    for kind in (
        "error status qr bar pin postal zip country area branch sort account ledger gl nominal cost expense tax vat hsn sac hs commodity "
        "product discount promo coupon voucher"
    ).split()
)
QUOTE = "[\"'`“‘„«»]"
CODES = [
    rf"({CODE}(?:\s+(?:number|code))?(?:\s+(?:{IS}))?(?:\s*[:=])?\s*{QUOTE}?)(?:\d{{3}}[ -]?\d{{3}}\b|\d{{3,8}}\b|{LOOKS_SECRET})",
    rf"({CODE}{WORDS_BETWEEN}(?:\b(?:{IS})(?:\s*:)?|:)\s*{QUOTE}?)(?!\d{{5}}\b)\d{{3,8}}\b",  # "The PIN that I use is 4711"
    rf"()(?<![\w-])\d{{3,8}}(?=\s+(?:is|was) (?:my|the) {CODE})",  # "4711 is my PIN"
    rf"\b(on the back\b{NO_ORDER_BETWEEN}\b)\d{{3,4}}\b",  # "The three digits on the back of my card are 123"
    # "The code you sent me is 482913": most codes for signing in have six digits. An error code stays, because the team needs it.
    rf"{OTHER_CODES}\b((?:code|código)\b{NO_ORDER_BETWEEN}\b)\d{{3}}[ -]?\d{{3}}\b(?!\s+(?:comes?|came|appears?|appeared)\b)",
]

# --- passwords

NO_PASSWORD = "[password removed]"
PASSWORD = r"\b(?:passwords?(?! manager)|passwd|passcode|passphrase|passwort|kennwort|contraseña|mot de passe|pwd?|pass(?=\s*[:=]))(?:['’]s)?"
# "Forgot password: how do I ..." and "Password: at least 12 characters"
NO_SECRET = (
    "how|what|which|why|when|where|who|can|could|do|does|did|is|are|i|it|my|the|please|help|not|no|never|must|should|at|too|try"
    "|required|invalid|incorrect|wrong|missing|button|link|email|wie|comment|cómo"
)
NO_SHORT_NUMBER = r"(?!(?:[^\s\w]*\d){1,3}[^\s\w]*(?!\S))"  # "My password is 12 characters long"
PASSWORDS = [
    rf"({PASSWORD}(?:\s+(?:{IS}))?\s*[:=]>?\s*)(?!¿?(?:{NO_SECRET})(?![\w-]))(?:{QUOTED}|{NO_SHORT_NUMBER}\S+)",
    # "My password is wrong" holds no secret. So here it needs quotes, a digit, a sign, a capital letter in the middle, or
    # four words with hyphens between them.
    rf"({PASSWORD}\s+(?:{IS})(?:\s+now)?\s+)(?:{QUOTED}"
    rf"|{NO_SHORT_NUMBER}(?=\S*(?:\d|[@#$%^&*+=~|\\_§€£!]\w|(?-i:[a-z][A-Z])|(?:\w{{1,20}}-){{3}}\w))\S+)",
    rf"({PASSWORD}[\s(>–-]+)(?:{QUOTED}|{LOOKS_SECRET})",
    # "I changed my password from ... to ...". Twice, because there can be an old one and a new one.
    *[
        rf"({PASSWORD}\b{WORDS_BETWEEN}(?:['’]s|\b(?:{IS}|be|from|to|as|von|zu|auf|a|en))(?:\s*:)?\s+)(?:{QUOTED}|{LOOKS_SECRET})"
    ]
    * 2,
    # "My password does not work: Red-Fox-20", but not what an error says
    rf"({PASSWORD}\b(?:(?!:|\b(?:error|code|message|says?|shows?)\b){SIGN}){{0,60}}?:\s+){LOOKS_SECRET}",
    rf"()(?<!\S){LOOKS_SECRET}(?=\s+(?:is|was|as) (?:my|the) (?:new |old )?password)",  # "I typed Blue-Otter-19 as my password"
]


def without_secrets(text: str) -> str:
    # In an email, each line of an older one begins with ">". The patterns would take that for the password.
    text = re.sub("^[> ]+", lambda signs: signs[0].replace(">", UNSEEN), text, flags=re.M)
    if (without_card := without_cards(text)) != text:
        text = replace(CODES_OF_A_CARD, "[code removed]", without_card)
    text = replace(PASSWORDS, NO_PASSWORD, replace(CODES, "[code removed]", text))
    return text.replace(UNSEEN, ">")


def without_cards(text: str) -> str:
    start = 0
    while found := CARD.search(text, start):
        # The digits behind a card number can be its date or its code. Then only the first sixteen pass the check.
        for number in filter(None, (found[0], found["sixteen"])):
            if is_card(number):
                text = text[: found.start()] + NO_CARD + text[found.start() + len(number) :]
                break
        start = found.start() + 1  # and not behind it: after "Room 1207", the card number can begin in the second group
    return text


def is_card(number: str) -> bool:
    """Card numbers carry a check digit, which other long numbers only have by chance."""
    digits = [int(digit) for digit in number if digit.isdigit()]
    doubled = [digit * 2 - 9 * (digit > 4) for digit in digits[-2::-2]]
    return (sum(digits[-1::-2]) + sum(doubled)) % 10 == 0


def replace(patterns: list[str], removed: str, text: str) -> str:
    """The first group of each pattern stays: it holds the words in front of the secret."""
    for pattern in patterns:
        text = re.sub(pattern, rf"\1{removed}", text, flags=re.I)
    return text
