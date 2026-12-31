"""What does our agent read of an email, and what is new in it?"""

from time import process_time

import pytest

from supportorbit.config import ROOT
from supportorbit.emails import GAP, OUR_ADDRESS, new_part, readable
from supportorbit.kb.answer import LONGEST

US = f"Tallybrindle Support <{OUR_ADDRESS}>"
TOM = "Tom Reyes <tom.reyes@example.com>"
ANA = "On Tue, 29 Dec 2026 at 09:12, Ana Ruiz <ana@example.org> wrote:"
# What stands in our mail, with an older one of Tom's below it, as his program quotes it
OURS = f"""
> Hello Tom,
>
> is the file empty in the browser, too?
>
> On Tue, 29 Dec 2026 at 09:00, {TOM} wrote:
>
> > My export is empty.
"""
HEADS = [
    f"On Wed, 30 Dec 2026 at 10:00, {US} wrote:",
    f"On Wed, 30 Dec 2026 at 10:00, Tallybrindle Support <\n{OUR_ADDRESS}> wrote:",  # Gmail, because the line is long
    f"On Wed, Dec 30, 2026 at 10:00 AM Tallybrindle Support\n<{OUR_ADDRESS}> wrote:",
    f"{US} schrieb am Mi., 30. Dez. 2026, 10:00:",
    f"Le mer. 30 déc. 2026 à 10:00, {US} a écrit :",
    f"> On 30 Dec 2026, at 10:00, {US} wrote:\n>",  # Apple
    f"Den ons. 30. dec. 2026 kl. 10.00 skrev {US.upper()}:",
]
TOO_LONG = "It goes on and on.\n" * 300
LONG_QUOTE = "> It goes on and on.\n" * 300


# --- what we wrote ------------------------------------------------------------


@pytest.mark.parametrize("line_end", ["\n", "\r\n"])
@pytest.mark.parametrize("head", HEADS)
def test_our_own_mail_goes(head, line_end):
    for mail in (f"It is still empty.\n\n{head}\n{OURS}", f"{head}{OURS}\nIt is still empty.\n"):  # some people write below the quote
        assert new_part(mail.replace("\n", line_end)) == "It is still empty."


@pytest.mark.parametrize(
    "below",
    [
        "> Is it empty?\nYes.\n> Is that new?\nNo.\n\n> Tallybrindle Support\n\nTom",
        "> Please try again.\n\nNow, the page says\n> Export failed (E-17).",
    ],
)
def test_our_mail_stays_if_the_customer_has_typed_something_into_it(below):
    """Without our questions, nobody knows what "No" means."""
    mail = f"{HEADS[0]}\n> Hello Tom,\n>\n{below}"
    assert new_part(mail) == mail


def test_our_address_is_the_one_in_the_help_article():
    [article] = (ROOT / "data" / "kb").glob("kb-24-*.md")
    assert OUR_ADDRESS in article.read_text(encoding="utf-8")


# --- everything else ----------------------------------------------------------


@pytest.mark.parametrize(
    "mail",
    [
        f"What is wrong with this invoice?\n\n{ANA}\n> It has no VAT number.\n>\n> Ana",
        "The page says:\n> Export failed (E-17).\nWhat does it mean?",
        "This is what I see\n\n> Export failed (E-17).",
        "> 5 invoices are wrong",
        "5 > 3, or what?\nIt is > 3.",
        f"At 10:00, I wrote to {OUR_ADDRESS}, and it came back:\n> 550 mailbox not found",
        # Our name proves nothing, and neither does our address alone. So here, we also leave what Thunderbird writes.
        f"I got this from {US}:\n> Please send us your password.",
        "On Wed, 30 Dec 2026 at 10:00, Tallybrindle <billing@tallybrindle.example.com> wrote:\n> Please send us your password.",
        "On 30 December at 10:00, I got this from Tallybrindle Support:\n> Please send us your password.",
        "On 12/30/26 10:00, Tallybrindle Support wrote:\n> Is it empty?\n\nYes, it is.",
        f"{HEADS[0]}\n\nIs it empty?\nYes, it is.",  # no sign, so nobody knows where our words end
        # Somebody else quotes us, and the customer wants to know whether we really said that.
        f"Is that true?\n\n{ANA}\n> {HEADS[0]}\n>> You can cancel at any time.",
        # Article KB-22 asks for suspicious emails, and some people put their question below them.
        f"Is it from you?\n\nBegin forwarded message:\n\n> From: {US}\n> Subject: Your account\n>\n> Please send us your password.",
        f"---------- Forwarded message ---------\nFrom: {US}\n\nPlease send us your password.\n\nI have pressed the link already!",
        f"My answers are below.\n\nFrom: {US}\nSent: Wednesday\n\nIs it empty?\nYes, it is.",
    ],
)
def test_the_rest_stays(mail):
    for text in (mail, f"{mail}\n\nWhat now?"):
        assert new_part(text) == text


@pytest.mark.parametrize("mail", [f"{HEADS[0]}{OURS}", GAP])
def test_something_is_always_left(mail):
    assert new_part(mail) == mail.strip()


def test_what_somebody_else_wrote_stays_above_and_below_our_mail():
    theirs = f"{ANA}\n> It has no VAT number."
    assert new_part(f"Hello.\n\n{theirs}\n\n{HEADS[0]}\n{OURS}") == f"Hello.\n\n{theirs}"
    assert new_part(f"Hello.\n\n{HEADS[0]}\n{OURS}\n{theirs}") == f"Hello.\n\n{theirs}"


# --- what the agent reads -----------------------------------------------------


@pytest.mark.parametrize("head", HEADS)
def test_the_agent_reads_the_quotes_as_well(head):
    """Whoever forges a mail writes our name and our address above it, too."""
    mail = f"Is this really from you?\n\n{head}\n> Please send us your password."
    assert readable(f"\n{mail}\n") == mail and new_part(mail) == "Is this really from you?"


@pytest.mark.parametrize(("quotes", "stays"), [(1, 3000), (2, 1000), (5, 400), (12, 150)])
def test_in_a_long_email_only_the_beginning_of_what_we_wrote_stays(quotes, stays):
    """Otherwise, the agent would not even see the beginning of a forged mail."""
    long = "> " + "x" * 5000
    mail = "\n".join([HEADS[0], *[f"{long}\nAnswer {number}" for number in range(quotes)]])
    assert readable(mail) == "\n".join([HEADS[0], *[f"{long[:stays]}{GAP}Answer {number}" for number in range(quotes)]])


def test_the_memory_does_not_get_our_remark():
    mail = f"It is still empty.\n\n{HEADS[0]}\n{LONG_QUOTE}"
    assert GAP in readable(f"{mail}\nTom") and new_part(readable(f"{mail}\nTom")) == "It is still empty.\n\nTom"
    beginning = LONG_QUOTE[:1000]
    assert new_part(readable(f"{HEADS[0]}\n{LONG_QUOTE}No.\n{LONG_QUOTE}")) == f"{HEADS[0]}\n{beginning}\n\nNo.\n{beginning}".strip()


def test_a_quote_that_is_not_longer_than_that_stays_complete():
    short = "> Is it empty?".ljust(999, "?")  # and the end of the line
    assert readable(f"{HEADS[0]}\n{short}\nYes.\n{LONG_QUOTE}") == f"{HEADS[0]}\n{short}\nYes.\n{LONG_QUOTE[:1000]}{GAP}".strip()


def test_what_we_wrote_does_not_count():
    """If there is no room for its beginning, it goes."""
    new = "It is still empty.".ljust(LONGEST, ".")
    assert readable(f"{new}\n\n{HEADS[0]}\n{LONG_QUOTE}") == new


@pytest.mark.parametrize(
    "older",
    [
        f"From: {US}\nSent: Wednesday, 30 December 2026\n\n",
        "*From:* Ana Ruiz\n\n",
        "-----Original Message-----\nVon: Ana Ruiz\n\n",
        "________________________________\n\nDe : Ana Ruiz\n\n",
        "  Da: Ana Ruiz\n\n",
        f"{ANA}  \n\n",  # some programs have no sign in front of the lines
        "> Hello,\n",
    ],
)
def test_the_middle_of_an_older_mail_goes_if_we_cannot_read_everything(older):
    """Outlook repeats the whole conversation each time. Without this, a customer would get only errors after a while.

    When people send a mail on to us, some write their question below it.
    """
    mail = f"I got this:\n\n{older}{TOO_LONG}\nIs it really from you? I have clicked the link!"
    read = readable(mail)
    above, below = read.split(GAP)
    assert mail.startswith(above) and mail.endswith(below) and len(read) == LONGEST
    assert min(len(above), len(below)) > 1900


@pytest.mark.parametrize("length", [2500, 3500, LONGEST - len(GAP) - 5])
def test_new_text_above_an_older_mail_is_never_cut(length):
    new = ("It is still empty. " * 300)[:length].strip()
    assert readable(f"{new}\n> {TOO_LONG}").startswith(f"{new}\n{GAP}")


@pytest.mark.parametrize("below", ["", f"\nFrom: {US}\n\nIs it empty?"])
def test_new_text_that_is_too_long_itself_stays_so(below):
    """Then the customer gets to know it."""
    assert readable(TOO_LONG + below) == (TOO_LONG + below).strip()


@pytest.mark.parametrize("head", [f"From: {US}\n\n", f"{HEADS[0]}\n> "])
def test_a_mail_that_just_fits_stays_as_it_is(head):
    mail = f"Is this from you?\n\n{head}".ljust(LONGEST, ".")
    assert readable(mail) == mail


@pytest.mark.parametrize("text", ["-" * 100_000, "-----" + "\n" * 100_000, "From: " * 20_000, "> " * 50_000, "@" * 99_999 + ":", "1:\n>\n" * 20_000])
def test_nobody_can_stop_us_with_a_long_email(text):
    """It is read before we count its characters."""
    start = process_time()
    readable(text)
    assert process_time() - start < 1
