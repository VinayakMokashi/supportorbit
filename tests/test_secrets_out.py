"""Passwords, card numbers and security codes never get past the door."""

import re
from time import process_time

import pytest

from supportorbit.secrets_out import without_secrets

REMOVED = {"card": "[card number removed]", "code": "[code removed]", "password": "[password removed]"}

# In the lists, <card ...>, <code ...> and <password ...> mark what has to go. The customer types it without the marks.
# The card numbers are the public test numbers of the card companies.
CARDS = """
Charge <card 4242 4242 4242 4242> instead
<card 4242424242424242>
It is <card 3782-822463-10005>.
<card 4242.4242.4242.4242>
<card 4242\u00a04242\u00a04242\u00a04242>
<card 4242 - 4242 - 4242 - 4242>
The long one: <card 6304 0000 0000 0000 000>
Card no.-<card 4242 4242 4242 4242>
card <card 5555555555554444>, cvc <code 123>
<card 4111 1111 1111 1111>, expires 04/29, code <code 123>
<card 4242 4242 4242 4242> 04/29 <code 123>
<card 4242 4242 4242 4242> 0429 <code 123>
<card 4242 4242 4242 4242> 04/2029 <code 123>
<card 4242 4242 4242 4242>, valid until 04/29, <code 123>
<card 4242 4242 4242 4242> 04/29
<card 4242 4242 4242 4242> <code 123>
<card 4242 4242 4242 4242>-<code 123>
<card 4242424242424242>-<code 123>
<card 3782 822463 10005> <code 1234>
<card 3056 930902 5904>
You charged my card <card 4242 4242 4242 4242> $240 twice
Room 1207 <card 4242 4242 4242 4242>
<card 4242 4242 4242 4242> or <card 5555555555554444>
"""
CODES = """
The security code is <code 9876>
My PIN: <code 0000>
My PIN is “<code 4711>”
The CVC “<code 123>” does not work
<code 4711> is my PIN
PIN code <code 4711>
The PIN code I got is <code 493021>
I got the security code for my invoice: <code 482913>
CVV2 = <code 123>
CVV number: <code 123>
I got the verification code <code 493021> twice
The passcode <code 483920> does not work
The security code on the back is <code 123>
The PIN that I use is <code 4711>
The PIN is: <code 4711>
The code on the back of my card is <code 123>
The three digits on the back are <code 123>
The code you sent me is <code 482913>. Why?
I typed the code <code 482913> twice
The code you sent at 10:15 is <code 482 913>
The PIN for tom.reyes@example.com is <code 4711>
The code for tom.reyes@example.com is <code 482913>
The code that you sent to tom.reyes@example.com this morning is <code 482913>
My 2FA code: <code 482-913>
My backup code is <code 8f3k-22lm>
Recovery code: <code ABCD-1234-EFGH>
Der Sicherheitscode ist <code 123>
Le code de sécurité est <code 123>
El código de seguridad es <code 123>
"""
PASSWORDS = """
password: <password sunshine>
password=<password abc!def>
Password => <password Blue-Otter-19>
My password is: <password Blue-Otter-19>
My password is : <password sunshine>
My password : <password my-dog-1>
Password - <password Blue-Otter-19>
Password (<password Blue-Otter-19)>
my password's <password Blue-Otter-19>
My password is <password hunter2> and it fails
His password was <password Herbst2025!> but it fails
My password is now <password otter19>
My password is <password 1234>
password is <password p@ss,> help
My password is <password BlueOtter>
the Password was <password "blue sky">
My password <password Blue-Otter-19> does not work
My password <password 123456> does not work
user tom, pw: <password otter>
user: tom pass: <password otter>
user tom, passwd <password otter19>
The passphrase is <password otter19>
I changed my password to <password Blue-Otter-19> today
I changed my password to <password 12345678> today
I changed my password and it's <password otter19> now
My new password will be <password Blue-Otter-19>
My password, which I changed, is <password Blue-Otter-19>
The password I use is: <password otter19>
<password Blue-Otter-19> is my password
I typed <password Blue-Otter-19> as my new password
My passwords are <password otter19,> I think
My old password was <password Blue-Otter-19> and the new one is <password Red-Fox-20>
I changed my password, and the new one is <password Red-Fox-20>
I changed my password from <password Blue-Otter-19> to <password Red-Fox-20>
My password for the invoice page is <password Red-Fox-20>
My password does not work: <password Red-Fox-20>
My password for tom.reyes@example.com is <password Red-Fox-20>
The password of my account tom.reyes@example.com was changed to <password Red-Fox-20>
My password for tom.reyes@example.com does not work any more: <password Red-Fox-20>
My password is <password correct-horse-battery-staple>
My password is <password ‘sunshine’>
My password is <password ‘it’s me’> and it fails
My password is <password 'it's me'> and it fails
My password is <password `sunshine`>
Mein Passwort ist <password „sunshine”>
Mein Passwort ist <password »sunshine«>
Mein Passwort ist <password Otter19>
Mein Kennwort lautet: <password Otter-19>
Mi contraseña es <password Otter-19> y no funciona
Mi contraseña es: <password Otter-19>
Mon mot de passe est <password «ciel bleu»>
Mon mot de passe est : <password Loutre-19>
"""
# The three orders in one row would pass the check for a card number.
HARMLESS = """
My password is wrong, it says.
My password is wrong; please help.
My password is not working!
My password is case-sensitive, right?
My password is 12 characters long, but it says that it is too weak.
Why does it say that my password is 90 days old?
My password: 8 letters and a sign
The password rules: 8 letters
Password: required, it says in red.
It says "Password: at least 12 characters"
Forgot password: how do I set a new one?
Contraseña: ¿cómo la cambio?
Is the password reset link broken?
My password manager is 1Password and it does not fill in the form
I cannot reset my password, the page says: Error500123
My password reset link does not open: https://tallybrindle.example.com/help/kb-22
How do I change my password? It is too old.
I changed my password 3 times
I changed my password yesterday, on 30 December
I changed my password 2026-12-30, and now the export fails
I want to change my password to something new
I gave my password to 2 colleagues
I reset my password 2x today
I sent my password to tom.reyes82@example.com by mistake
My password works, and my ticket is T-1010
I still cannot reset my password (T-1010)
The link for my password [T-1010] is too old
I forgot my password for invoice INV-2026-0415
I forgot my password, and my browser is Firefox146
I forgot my password. My user name is tom1985x
I forgot my password, and the file is invoices_2026.csv
My password works but the order is 48213
Is my password linked to 48213?
Season pass: 120 euros. Which category do I use?
Is there a code 404?
It says error code 500123 on the export page.
The code 500123 comes up when I export
I never got the code, so I tried it once more with the phone number of my office, which is 482913
Postal code: 411001
My address has the PIN code 411001
The tax code 400100 is missing
My HSN code 998314 is missing on the invoice
Our sort code is 200000 and the bank rejects it
The promo code 202612 does not work
My PIN works, order number is 48213
The QR code on invoice 100234 does not work
There is no code on invoice 100234
Your code is wrong. My order is 48213 and I have 120000 invoices.
I pressed the pin next to my 3 invoices
The pin icon in 2026
My order is 48213 and the ticket is T-1010.
My orders are 45110 47250 48213
Call me: +49 170 1234567
Invoice 4242 4242 4242 4241 is missing
"""


@pytest.mark.parametrize("message", (CARDS + CODES + PASSWORDS).strip().replace("\n\n", "\n").splitlines())
def test_a_secret_is_taken_out(message):
    typed = re.sub(r"<\w+ (.+?)>", r"\1", message)
    assert without_secrets(typed) == re.sub(r"<(\w+) .+?>", lambda found: REMOVED[found[1]], message)


@pytest.mark.parametrize("message", (CARDS + CODES + PASSWORDS).strip().replace("\n\n", "\n").splitlines())
def test_a_secret_in_an_older_mail_is_found_just_as_well(message):
    """Mail programs put a ">" in front of each line of it, and break the lines anew."""
    typed = re.sub(r"<\w+ (.+?)>", r"\1", message)
    outside = [found.start() for found in re.finditer(" ", re.sub(r"<\w+ (.+?)>", lambda found: "x" * len(found[1]), message))]
    for signs in ("> ", ">> ", "> > "):
        for place in [None, *outside]:
            text = typed if place is None else f"{typed[:place]}\n{typed[place + 1 :]}"
            assert without_secrets(re.sub("^", signs, text, flags=re.M)) == re.sub("^", signs, without_secrets(text), flags=re.M)


def test_a_sign_in_the_middle_of_a_line_belongs_to_the_password():
    assert without_secrets("My password is Blue>Otter-19") == "My password is [password removed]"


@pytest.mark.parametrize("kind", ["security", "card", "verification", "confirmation", "authentication", "access", "login", "log-in", "sign-in", "one-time", "2FA"])
def test_every_kind_of_security_code_is_taken_out(kind):
    assert without_secrets(f"The {kind} code 4829") == f"The {kind} code [code removed]"


@pytest.mark.parametrize("message", HARMLESS.strip().splitlines())
def test_everything_else_stays(message):
    assert without_secrets(message) == message


@pytest.mark.parametrize("start", ["My password", "My password is", "I typed my password from", "My PIN", "My PIN is", "The code"])
@pytest.mark.parametrize("signs", [" ", "-", "@", "TAN‘", "TAN‘@"])
def test_no_message_keeps_us_busy(start, signs):
    """Meanwhile, nobody else would get an answer. My first patterns took seconds for a long gap."""
    text = f"{start}{signs * 3999}"[:3999] + "x"
    begin = process_time()
    without_secrets(text)
    assert process_time() - begin < 0.3


def test_a_secret_may_stand_on_its_own_line():
    text = "4242 4242 4242 4242\n04/29\n123\nPassword:\nsunshine\nThanks!"
    assert without_secrets(text) == "[card number removed]\n04/29\n[code removed]\nPassword:\n[password removed]\nThanks!"
