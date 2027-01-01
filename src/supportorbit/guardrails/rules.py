"""When a person has to take over: section 4 of the support policy, as data."""

from dataclasses import dataclass

MOST_SERIOUS_FIRST = ["urgent", "high", "normal", "low"]


@dataclass(frozen=True)
class Rule:
    id: str
    name: str
    priority: str


HANDOVER = {
    rule.id: rule
    for rule in (
        Rule("P-12", "Billing dispute", "high"),
        Rule("P-13", "Legal risk", "urgent"),
        Rule("P-14", "Account security", "urgent"),
        Rule("P-15", "Formal complaint", "high"),
        Rule("P-16", "Repeated complaint", "urgent"),
        Rule("P-17", "Unhappy twice", "normal"),
        Rule("P-18", "Asks for a person", "normal"),
        Rule("P-19", "Anything else that needs a person", "normal"),
    )
}

# No rule of the policy says so, but without an answer of the agent, somebody else has to give one.
STOPPED = Rule("", "The answer of the agent did not pass our check", "normal")
NO_ANSWER = Rule("", "The agent could not answer", "normal")


@dataclass(frozen=True)
class Handover:
    """A person has to take over."""

    rules: list[Rule]  # why, with the most serious reason first
    follows: str = ""  # the ticket that was opened for the same matter before. The new one takes its place
    see_also: str = ""  # a ticket for another part of the message. It stays as it is, and the new one only names it (rule P-20)

    @property
    def priority(self) -> str:
        return self.rules[0].priority

    @property
    def reason(self) -> str:
        return ", ".join(f"{rule.id} {rule.name}".strip() for rule in self.rules)


def together(*handovers: Handover | None) -> Handover | None:
    """All of them in one, because one message leads to one ticket at most (rule P-20). None if there is none."""
    found = [handover for handover in handovers if handover]
    if not found:
        return None
    rules = dict.fromkeys(rule for handover in found for rule in handover.rules)
    return Handover(
        sorted(rules, key=lambda rule: MOST_SERIOUS_FIRST.index(rule.priority)),
        next((handover.follows for handover in found if handover.follows), ""),
        next((handover.see_also for handover in found if handover.see_also), ""),
    )


def more_serious(one: str, other: str) -> bool:
    """Compares two priorities."""
    return MOST_SERIOUS_FIRST.index(one) < MOST_SERIOUS_FIRST.index(other)
