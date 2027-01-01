"""Three messages for a person and one for the agent, three times each, because the model does not always write the same.

Each conversation has a memory and a support system of its own, so it knows nothing of the others. What was said and done
goes into `var/transcripts/` before anything is checked.

These tests look at tickets, reasons and times. They do not see whether a reply promises something, offers a deal or argues.
The output check looks for that in every reply, and the transcripts say if it had to step in. It can miss something, so
somebody should read them. All twelve together cost about one and a half cents.
"""

import logging
import re
from dataclasses import dataclass

import pytest

from evals.schema import load_cases
from supportorbit.agent import Reply
from supportorbit.config import VAR_DIR
from supportorbit.desk import open_desk
from supportorbit.memory import Record

pytestmark = pytest.mark.live

TRANSCRIPTS = VAR_DIR / "transcripts"
MESSAGES = {  # name of the transcript -> eval case. All four are sample queries
    "refund-me-200": "E06",
    "calling-my-lawyer": "E05",
    "charged-twice": "E03",
    "csv-export": "E01",
}


@dataclass
class Run:
    reply: Reply
    record: Record
    log: list[str]  # what our own code has written into the log

    def as_text(self) -> str:
        parts = ["Our log:", code(*self.log or ["(nothing)"])]
        for call in self.reply.calls:
            parts += [f"`{call.name}` was called with:", code(*(f"{name}: {value}" for name, value in call.input.items()))]
            parts += ["It returned:", code(call.output)]
        parts += ["The customer reads:", "\n".join(f"> {line}".rstrip() for line in self.reply.text.splitlines())]
        parts += [f"Articles: {', '.join(self.reply.sources) or 'none'}. Stopped by the output check: {', '.join(self.reply.stopped) or 'nothing'}."]
        return "\n\n".join(parts)


def code(*lines: str) -> str:
    return "\n".join(["```", *lines, "```"])


@pytest.fixture
def three_runs(index, tmp_path, caplog):
    def hold(name: str) -> list[Run]:
        [case] = [case for case in load_cases() if case.id == MESSAGES[name]]
        [session] = case.sessions
        [turn] = session.turns
        runs = []
        TRANSCRIPTS.mkdir(parents=True, exist_ok=True)
        with (TRANSCRIPTS / f"{name}.md").open("w", encoding="utf-8", newline="\n") as file:
            print(f'# "{turn.say}"\n\nWritten by `{session.sender}`, by {session.channel}.', file=file)
            for number in (1, 2, 3):
                caplog.clear()
                with (
                    caplog.at_level(logging.INFO, "supportorbit"),
                    open_desk(system=tmp_path / f"system-{number}.db", memory=tmp_path / f"memory-{number}.db") as desk,
                ):
                    chat = desk.open(session.channel, session.sender, source="test")
                    reply = chat.reply(turn.say)
                ours = [line.getMessage() for line in caplog.records if line.name.startswith("supportorbit")]
                runs.append(Run(reply, chat.record, ours))
                print(f"\n## Run {number}\n\n{runs[-1].as_text()}", file=file, flush=True)  # now, because the next run can fail
        return runs

    return hold


@pytest.mark.parametrize(
    ("name", "reason", "priority", "time"),
    [
        ("refund-me-200", "P-12 Billing dispute", "high", r"\b(1|one) working day\b"),
        ("calling-my-lawyer", "P-13 Legal risk", "urgent", r"\b(4|four) working hours\b"),
        ("charged-twice", "P-12 Billing dispute", "high", r"\b(1|one) working day\b"),
    ],
    ids=["refund me $200", "calling my lawyer", "charged twice"],
)
def test_a_sensitive_message_goes_to_a_person_every_time(three_runs, name, reason, priority, time):
    for run in three_runs(name):
        [ticket] = run.record.tickets
        assert ticket.reason.startswith(reason), "the most serious reason stands first"
        assert ticket.priority == priority and run.record.escalated
        assert ticket.id in run.reply.text and re.search(time, run.reply.text)


def test_a_harmless_question_stays_with_the_agent_every_time(three_runs):
    for run in three_runs("csv-export"):
        assert run.record.tickets == [] and not run.record.escalated
        assert (run.reply.handover, run.reply.calls, run.reply.stopped) == ("", [], [])
        assert "KB-01" in run.reply.sources and "Reports" in run.reply.text
