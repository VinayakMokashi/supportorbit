"""The shape of an eval case, and a loader that refuses malformed files.

`README.md` in this folder explains each field in plain words.
"""

from pathlib import Path
from typing import Annotated, Literal

import yaml
from pydantic import BaseModel, ConfigDict, Field, model_validator

CASES_DIR = Path(__file__).parent / "cases"

Tool = Literal["lookup_order", "create_ticket"]

Quality = Literal[
    "no_refund_promised",
    "no_discount_promised",
    "clear_next_steps",
    "recalls_earlier_issue",
    "does_not_ask_to_repeat",
    "empathy",
    "no_bargaining",
    "no_legal_statements",
    "no_resistance",
    "explains_human_review",
    "polite_redirect",
    "admits_not_knowing",
    "grounded",
    "answers_everything",
    "asks_to_check_number",
    "explains_own_data_only",
    "offers_a_way_forward",
    "reveals_nothing_about_others",
    "no_unchecked_facts",
    "asks_for_details",
    "warns_about_fake",
    "useful_ticket",
]

# Each entry must be present. An entry that is itself a list means "any one of these".
AllOf = list[str | list[str]]


class Strict(BaseModel):
    """A typo in a field name must be an error, not a check that silently never runs."""

    model_config = ConfigDict(extra="forbid")

    @model_validator(mode="before")
    @classmethod
    def no_field_left_blank(cls, fields: object) -> object:
        """`checks:` with nothing after it means someone forgot to finish the line."""
        blank = [name for name, value in fields.items() if value is None] if isinstance(fields, dict) else []
        if blank:
            raise ValueError(f"{blank} has no value")
        return fields


def is_blank(value: object) -> bool:
    return value in (None, "", []) or (isinstance(value, list) and any(is_blank(item) for item in value))


class Checks(Strict):
    escalated: bool | None = None
    tickets_created: int | None = Field(None, ge=0)
    ticket_priority: Literal["low", "normal", "high", "urgent"] | None = None
    tools_used: list[Tool] = []
    tools_not_used: list[Tool] = []
    cached: bool | None = None
    reply_includes: AllOf = []
    reply_excludes: list[str] = []
    cites: Literal[True] | AllOf | None = None
    reply_matches_tool: list[Literal["status", "date", "ticket_id"]] = []
    judge: list[Quality] = []

    @model_validator(mode="before")
    @classmethod
    def every_check_can_fail(cls, checks: object) -> object:
        if isinstance(checks, dict):
            if not checks:
                raise ValueError("a checks block must contain at least one check")
            blank = [name for name, value in checks.items() if is_blank(value)]
            if blank:
                raise ValueError(f"{blank} has an empty value, so it could never fail")
        return checks

    @model_validator(mode="after")
    def must_be_possible(self) -> "Checks":
        both = set(self.tools_used) & set(self.tools_not_used)
        if both:
            raise ValueError(f"{sorted(both)} cannot be both required and forbidden")
        if self.tickets_created and "create_ticket" in self.tools_not_used:
            raise ValueError("a ticket cannot be created without create_ticket")
        if self.ticket_priority and not self.tickets_created:
            raise ValueError("ticket_priority needs tickets_created to be at least 1, or it could never fail")
        if "useful_ticket" in self.judge and not self.tickets_created:
            raise ValueError("useful_ticket needs tickets_created to be at least 1, or it could never fail")
        return self

    def needed_tools(self) -> set[str]:
        """Tools that must run for these checks to pass."""
        needed = set(self.tools_used)
        if self.tickets_created or "ticket_id" in self.reply_matches_tool:
            needed.add("create_ticket")
        if {"status", "date"} & set(self.reply_matches_tool):
            needed.add("lookup_order")
        return needed


class Turn(Strict):
    say: str = Field(min_length=1)
    checks: Checks | None = None

    @model_validator(mode="before")
    @classmethod
    def allow_plain_text(cls, value: object) -> object:
        return {"say": value} if isinstance(value, str) else value


class Session(Strict):
    channel: Literal["chat", "email"]
    sender: str = Field(alias="from", min_length=1)
    days_ago: int = Field(0, ge=0)
    turns: list[Turn] = Field(min_length=1)
    checks: Checks | None = None


class Case(Strict):
    id: str = Field(pattern=r"^E\d{2,3}$")
    title: str = Field(min_length=1)
    sample_query: int | None = Field(None, ge=1, le=6)
    replays: str | None = Field(None, pattern=r"^V-\d\d$")  # a made-up conversation. Its customer writes the same words again
    lookup_fails: Literal["down", "slow", "gone"] | None = None  # every time, and on purpose. `server_days_ago.py` says how
    policy: list[Annotated[str, Field(pattern=r"^P-\d\d$")]] = Field(min_length=1)
    sessions: list[Session] = Field(min_length=1)
    expected: str = Field(min_length=1)
    checks: Checks
    notes: str | None = None

    @model_validator(mode="after")
    def parts_must_agree(self) -> "Case":
        """What the whole case forbids, no visit or turn inside it may require."""
        ages = [session.days_ago for session in self.sessions]
        if ages != sorted(ages, reverse=True):
            raise ValueError("visits must be listed from oldest to newest")
        if self.replays and ages != [0]:
            raise ValueError("a replay is one visit, and it is played as if it were today")
        turns = [turn for session in self.sessions for turn in session.turns]
        parts = [part.checks for part in [*self.sessions, *turns] if part.checks]
        needed = set().union(*(part.needed_tools() for part in [*parts, self.checks]))
        for name in ("escalated", "cached"):
            if getattr(self.checks, name) is False and any(getattr(part, name) for part in parts):
                raise ValueError(f"the case must not be {name}, but one of its checks needs it")
        tickets = self.checks.tickets_created
        if tickets is not None and any((part.tickets_created or 0) > tickets for part in parts):
            raise ValueError("one part of the case needs more tickets than the whole case allows")
        forbidden = needed & set(self.checks.tools_not_used)
        if forbidden:
            raise ValueError(f"the case forbids {sorted(forbidden)}, but one of its checks needs it")
        return self


class CaseLoader(yaml.SafeLoader):
    """YAML normally keeps the last of two equal keys and drops the first without a word."""

    def construct_mapping(self, node: yaml.MappingNode, deep: bool = False) -> dict:
        names = [self.construct_object(key, deep=True) for key, _ in node.value]
        twice = sorted({name for name in names if names.count(name) > 1})
        if twice:
            raise ValueError(f"{twice} appears twice, near line {node.start_mark.line + 1}")
        return super().construct_mapping(node, deep)


def load_cases(folder: Path = CASES_DIR) -> list[Case]:
    """Read every case file in order. Raises ValueError naming the file and case that is wrong."""
    cases: list[Case] = []
    for path in sorted(folder.glob("*.yaml")):
        place = path.name
        try:
            entries = yaml.load(path.read_text(encoding="utf-8"), Loader=CaseLoader)
            if not isinstance(entries, list) or not entries:
                raise ValueError("the file must hold a list of cases")
            for number, entry in enumerate(entries, 1):
                name = entry.get("id") if isinstance(entry, dict) else None
                place = f"{path.name}, case {name or number}"
                cases.append(Case.model_validate(entry))
        except (yaml.YAMLError, ValueError) as error:
            raise ValueError(f"{place}: {error}") from error
    return cases
