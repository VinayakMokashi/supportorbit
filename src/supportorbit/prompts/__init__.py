"""The words we give the model. They live in text files so that they are easy to read and change."""

from datetime import date
from importlib.resources import files


def system_prompt(today: date) -> str:
    return read("system_prompt.md").replace("{today}", in_words(today))


def case_note_prompt() -> str:
    return read("case_note.md")


def in_words(day: date) -> str:
    return f"{day:%A}, {day.day} {day:%B %Y}"


def read(name: str) -> str:
    return (files(__package__) / name).read_text(encoding="utf-8")
