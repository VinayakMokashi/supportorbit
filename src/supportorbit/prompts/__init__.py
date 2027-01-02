"""The words we give the model. They live in text files so that they are easy to read and change."""

from datetime import date
from importlib.resources import files


def system_prompt(today: date) -> str:
    return read("system_prompt.md").replace("{today}", in_words(today))


def case_note_prompt() -> str:
    return read("case_note.md")


def input_check_prompt() -> str:
    return read("input_check.md")


def which_ticket_prompt() -> str:
    return read("which_ticket.md")


def output_check_prompt() -> str:
    return read("output_check.md")


def in_words(day: date) -> str:
    return f"{day:%A}, {day.day} {day:%B %Y}"


def said_by(sender: str, text: str) -> str:
    """What somebody wrote, for a model to read. A customer can type anything, even an answer or a note of ours.

    So each line says who wrote it. We tried tags around the text, and JSON. When a customer typed the same signs,
    the model took them for ours.
    """
    return "\n".join(f"{sender}: {line}" for line in text.splitlines() if line.strip())


def part(name: str, text: str) -> str:
    """Text between tags. Without a real "<", nothing in it can look like the end of it."""
    return f"<{name}>\n{text.replace('<', '&lt;')}\n</{name}>"


def read(name: str) -> str:
    return (files(__package__) / name).read_text(encoding="utf-8")
