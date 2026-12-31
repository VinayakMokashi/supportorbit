"""Passwords, card numbers and security codes never get past the door."""

import pytest

from supportorbit.secrets_out import without_secrets

# The card numbers are the public test numbers of the card companies.


@pytest.mark.parametrize(
    ("message", "left"),
    [
        ("Charge 4242 4242 4242 4242 instead", "Charge [card number removed] instead"),
        ("4242424242424242", "[card number removed]"),
        ("It is 3782-822463-10005.", "It is [card number removed]."),
        ("4242.4242.4242.4242", "[card number removed]"),
        ("4242\u00a04242\u00a04242\u00a04242", "[card number removed]"),
        ("4242 - 4242 - 4242 - 4242", "[card number removed]"),
        ("card 5555555555554444, cvc 123", "card [card number removed], cvc [code removed]"),
        ("The security code is 9876", "The security code is [code removed]"),
        ("My PIN: 0000", "My PIN: [code removed]"),
        ("I got the verification code 493021 twice", "I got the verification code [code removed] twice"),
        ("CVV2 = 123", "CVV2 = [code removed]"),
        ("The passcode 483920 does not work", "The passcode [code removed] does not work"),
        ("The code you sent me is 482913. Why?", "The code you sent me is [code removed]. Why?"),
        ("I typed the code 482913 twice", "I typed the code [code removed] twice"),
        ("4111 1111 1111 1111, expires 04/29, code 123", "[card number removed], expires 04/29, code [code removed]"),
        ("His password was Herbst2025! but it fails", "His password was [password removed] but it fails"),
        ("password: sunshine", "password: [password removed]"),
        ("My password is hunter2 and it fails", "My password is [password removed] and it fails"),
        ('the Password was "blue sky"', "the Password was [password removed]"),
        ("password=abc!def", "password=[password removed]"),
        ("password is p@ss, help", "password is [password removed] help"),
        ("My password Blue-Otter-19 does not work", "My password [password removed] does not work"),
        ("user tom, pw: otter", "user tom, pw: [password removed]"),
        ("user: tom pass: otter", "user: tom pass: [password removed]"),
        ("My password 123456 does not work", "My password [password removed] does not work"),
        ("I changed my password to Blue-Otter-19 today", "I changed my password to [password removed] today"),
        ("I changed my password to 12345678 today", "I changed my password to [password removed] today"),
        ("My password, which I changed, is Blue-Otter-19", "My password, which I changed, is [password removed]"),
        ("Mein Passwort ist Otter19", "Mein Passwort ist [password removed]"),
        ("Mi contraseña es Otter-19 y no funciona", "Mi contraseña es [password removed] y no funciona"),
        ("Mon mot de passe est «ciel bleu»", "Mon mot de passe est [password removed]"),
    ],
)
def test_a_secret_is_taken_out(message, left):
    assert without_secrets(message) == left


@pytest.mark.parametrize(
    "message",
    [
        "My password is wrong, it says.",
        "My password is not working!",
        "Is the password reset link broken?",
        "I changed my password 3 times",
        "I changed my password yesterday, on 30 December",
        "The password rules: 8 letters",
        "Is there a code 404?",
        "It says error code 500123 on the export page.",
        "Your code is wrong. My order is 48213 and I have 120000 invoices.",
        "How do I change my password? It is too old.",
        "My order is 48213 and the ticket is T-1010.",
        "Call me: +49 170 1234567",
        "Invoice 4242 4242 4242 4241 is missing",
        "I pressed the pin next to my 3 invoices",
        "The pin icon in 2026",
        "My orders are 45110 47250 48213",  # together, they pass the check for a card number
        "Forgot password: how do I set a new one?",
        "I sent my password to tom.reyes82@example.com by mistake",
        "I gave my password to 2 colleagues",
        "I reset my password 2x today",
        "My password works, and my ticket is T-1010",
        "My password works but the order is 48213",
        "My password works but the invoice is 2026-0415",
        "I want to change my password to something new",
    ],
)
def test_everything_else_stays(message):
    assert without_secrets(message) == message
