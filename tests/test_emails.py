"""What is new in an email, and what do we know already?"""

from time import process_time

import pytest

from supportorbit.config import ROOT
from supportorbit.emails import GAP, OUR_ADDRESS, new_part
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


# --- what we wrote ------------------------------------------------------------


@pytest.mark.parametrize("line_end", ["\n", "\r\n"])
@pytest.mark.parametrize("head", HEADS)
def test_our_own_mail_goes(head, line_end):
    for mail in (f"It is still empty.\n\n{head}\n{OURS}", f"{head}{OURS}\nIt is still empty.\n"):  # some people write below the quote
        assert new_part(mail.replace("\n", line_end)) == "It is still empty."


def test_answers_that_stand_inside_our_mail_stay():
    mail = f"{HEADS[0]}\n> Hello Tom,\n>\n> Is it empty?\nYes, it is.\n> Which year?\n2025.\n\n> Tallybrindle Support\n\nTom"
    assert new_part(mail) == "Yes, it is.\n2025.\nTom"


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


def test_something_is_always_left():
    assert new_part(f"{HEADS[0]}{OURS}") == f"{HEADS[0]}{OURS}".strip()


def test_what_somebody_else_wrote_stays_above_and_below_our_mail():
    theirs = f"{ANA}\n> It has no VAT number."
    assert new_part(f"Hello.\n\n{theirs}\n\n{HEADS[0]}\n{OURS}") == f"Hello.\n\n{theirs}"
    assert new_part(f"Hello.\n\n{HEADS[0]}\n{OURS}\n{theirs}") == f"Hello.\n\n{theirs}"


# --- too long -----------------------------------------------------------------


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
    read = new_part(mail)
    above, below = read.split(GAP)
    assert mail.startswith(above) and mail.endswith(below) and len(read) == LONGEST
    assert min(len(above), len(below)) > 1900


@pytest.mark.parametrize("length", [2500, 3500, LONGEST - len(GAP) - 5])
def test_new_text_above_an_older_mail_is_never_cut(length):
    new = ("It is still empty. " * 300)[:length].strip()
    assert new_part(f"{new}\n> {TOO_LONG}").startswith(f"{new}\n{GAP}")


@pytest.mark.parametrize("below", ["", f"\nFrom: {US}\n\nIs it empty?"])
def test_new_text_that_is_too_long_itself_stays_so(below):
    """Then the customer gets to know it."""
    assert new_part(TOO_LONG + below) == (TOO_LONG + below).strip()


def test_a_mail_that_just_fits_stays_as_it_is():
    mail = f"Is this from you?\n\nFrom: {US}\n\n".ljust(LONGEST, ".")
    assert new_part(mail) == mail


def test_what_goes_does_not_count():
    new = f"It is still empty.\n\n{ANA}\n> It has no VAT number."
    assert new_part(f"{new}\n\n{HEADS[0]}\n" + "> It goes on and on.\n" * 300) == new


@pytest.mark.parametrize("text", ["-" * 100_000, "-----" + "\n" * 100_000, "From: " * 20_000, "> " * 50_000, "@" * 99_999 + ":", "1:\n>\n" * 20_000])
def test_nobody_can_stop_us_with_a_long_email(text):
    """It is read before we count its characters."""
    start = process_time()
    new_part(text)
    assert process_time() - start < 1
