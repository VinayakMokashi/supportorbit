"""The words we give the model. They live in text files so that they are easy to read and change."""

from datetime import date
from importlib.resources import files


def system_prompt(today: date) -> str:
    text = (files(__package__) / "system_prompt.md").read_text(encoding="utf-8")
    return text.replace("{today}", f"{today:%A}, {today.day} {today:%B %Y}")
