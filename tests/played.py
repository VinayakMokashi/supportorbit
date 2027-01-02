"""Small eval cases, and records of how they went, for the tests of the evals."""

from evals.schema import Case, Checks
from tests.fakes import ORDER, TICKET

ARTICLES = {"KB-01": "Export your data to CSV\nOpen Reports.", "KB-18": "Connect your bank\nOpen Settings."}
LOOKUP = {"kind": "tool call", "tool": "lookup_order", "input": {"order_id": "48213"}, "output": ORDER, "status": "ok"}
OPENED = {"kind": "tool call", "tool": "create_ticket", "input": {"summary": "...", "priority": "normal"}, "output": TICKET, "status": "ok"}
ESCALATED = {"kind": "escalation", "status": "ok"}
ASKED = {"kind": "model call", "status": "ok", "cost_usd": 0.001}
NEW = {"id": "T-1011", "priority": "normal", "opened": "2027-01-02", "summary": "The export is empty."}


def case(*sessions: dict, id: str = "E01", replays: str = "", lookup_fails: str = "", **checks) -> Case:
    """One message by Tom in the chat, unless there are other visits. The checks are for the whole case."""
    more = {name: value for name, value in {"replays": replays, "lookup_fails": lookup_fails}.items() if value}
    fields = {"id": id, "title": "A case", "policy": ["P-01"], "expected": "A good answer.", "checks": checks or {"escalated": False}}
    return Case.model_validate(fields | more | {"sessions": [*sessions] or [session("Hello")]})


def all_checks(case: Case) -> list[Checks]:
    """Those of the whole case, of each visit and of each message."""
    turns = [turn for session in case.sessions for turn in session.turns]
    return [part.checks for part in (case, *case.sessions, *turns) if part.checks]


def session(*messages: str | dict, **more) -> dict:
    return {"channel": "chat", "from": "tom", "turns": [*messages]} | more


def turn(reply: str = "Hello", *events: dict, **more) -> dict:
    return {"said": "Hello", "reply": reply, "seconds": 2.0, "cache": "", "stopped": [], "tickets": [], "events": [*events]} | more


def visit(*turns: dict, **more) -> dict:
    about = {"channel": "chat", "day": "2027-01-02", "customer": "Tom Reyes", "conversation": "V-101", "trace": 1, "briefing": "Tom is writing."}
    return about | {"turns": [*turns], "afterwards": [], "escalated": False} | more


def record(*visits: dict, **more) -> dict:
    return {"case": "E01", "time": 1, "error": "", "crash": "", "visits": [*visits] or [visit(turn())]} | more
