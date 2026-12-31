"""Stand-ins for the two models, so tests are free, fast and always the same."""

import copy
import hashlib
import json
from datetime import UTC, datetime
from math import hypot

START = datetime(2026, 12, 31, 9, 30, tzinfo=UTC)
TICKET = {"ticket_id": "T-1011", "priority": "normal", "reply_within": "2 working days"}
ORDER = {"order_id": "48213", "item": "Plus plan", "status": "active", "date": "2027-01-12", "date_meaning": "next renewal"}
NOTE = {
    "issue": "The export has only the header row.",
    "tried": "Cleared the filters.",
    "summary": "A person looks into it.",
    "unanswered": False,
    "solved": False,
}


def reply(text: str = "Hello", *, content=None, stop_reason="end_turn", fresh=100, output=20, read=0, write=0):
    """Build an answer with the library's own type, so it looks exactly like a real one."""
    from anthropic.types import Message  # not at the top: it takes seconds to load, and many tests do without

    return Message.model_validate(
        {
            "id": "msg_fake",
            "type": "message",
            "role": "assistant",
            "model": "fake",
            "content": content or [{"type": "text", "text": text}],
            "stop_reason": stop_reason,
            "stop_sequence": None,
            "usage": {
                "input_tokens": fresh,
                "output_tokens": output,
                "cache_read_input_tokens": read,
                "cache_creation_input_tokens": write,
            },
        }
    )


class FakeClient:
    """Plays back prepared answers in order and remembers every request it got."""

    def __init__(self, *answers):
        self.answers = list(answers)
        self.requests: list[dict] = []
        self.messages = self

    def create(self, **request):
        self.requests.append(copy.deepcopy(request))
        answer = self.answers.pop(0)
        if isinstance(answer, Exception):
            raise answer
        return answer


def wants(tool: str, **input):
    """The model asks for a tool."""
    return reply(content=[{"type": "tool_use", "id": "1", "name": tool, "input": input}], stop_reason="tool_use")


def note(**changes):
    """The model writes a case note."""
    return reply(json.dumps(NOTE | changes))


class Clock:
    """Shows the time that we set."""

    def __init__(self, now: datetime):
        self.now = now

    def __call__(self) -> datetime:
        return self.now


class FakeTools:
    """Stand-in for the MCP server. Change `answers` to let a tool say something else."""

    descriptions = []

    def __init__(self):
        self.answers = {"create_ticket": TICKET, "lookup_order": ORDER}
        self.calls = []

    def call(self, name, input, customer_id, conversation_id):
        from supportorbit.mcp_client import ToolCall

        self.calls.append((name, customer_id, conversation_id))
        return ToolCall(name, input, json.dumps(self.answers[name]), failed="error" in self.answers[name])


def fake_embedding(text: str) -> list[float]:
    """Numbers that depend on the text and mean nothing. Like a real embedding, they have length 1."""
    numbers = hashlib.sha256(text.encode()).digest()
    return [number / hypot(*numbers) for number in numbers]


def words(number: int) -> str:
    return " ".join(["word"] * number)
