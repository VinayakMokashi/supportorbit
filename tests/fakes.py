"""Stand-ins for the two models, so tests are free, fast and always the same."""

import copy
import hashlib
import json
from datetime import UTC, datetime
from itertools import pairwise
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


class FakeBatches:
    """Stand-in for the many calls that go in at once (`client.messages.batches`). `answers` says for each of them, by its name,
    what comes back: an answer, or what went wrong, such as "expired". They are not ready when somebody asks for the first time."""

    def __init__(self, answers):
        self.answers = answers  # name -> Message | str. Or a function that gets a request and returns one of these
        self.handed_in: dict[str, list[dict]] = {}
        self.asked = 0

    def create(self, requests):
        from types import SimpleNamespace

        id = f"batch_{len(self.handed_in) + 1}"
        self.handed_in[id] = copy.deepcopy(requests)
        return SimpleNamespace(id=id)

    def retrieve(self, id):
        from types import SimpleNamespace

        self.asked += 1
        return SimpleNamespace(id=id, processing_status="in_progress" if self.asked == 1 else "ended")

    def results(self, id):
        from anthropic.types.messages import MessageBatchIndividualResponse

        for request in reversed(self.handed_in[id]):  # the real ones come in any order, too
            answer = self.answers(request) if callable(self.answers) else self.answers[request["custom_id"]]
            result = {"type": answer} if isinstance(answer, str) else {"type": "succeeded", "message": answer.model_dump()}
            if answer == "errored":
                result["error"] = {"type": "error", "error": {"type": "api_error", "message": "busy"}, "request_id": None}
            yield MessageBatchIndividualResponse.model_validate({"custom_id": request["custom_id"], "result": result})


NO_SIGNS = {"signs": [], "ticket": "", "earlier": False, "again": False, "new": [], "general": False}


def verdict(met: bool, why="Because."):
    """The grader has judged."""
    return reply(json.dumps({"why": why, "met": met}), fresh=1_000, output=100)


class FakeClient:
    """Plays back prepared answers in order and remembers every request it got.

    The checks get their answers from elsewhere. The input check finds nothing, unless `signs` holds something else for
    the next message. If it looks at the same message again, it finds the same, unless `more_looks` holds something else.
    The output check finds nothing, unless `mistakes` holds something else for the next reply.
    """

    def __init__(self, *answers):
        self.answers = list(answers)
        self.requests: list[dict] = []
        self.signs: list[dict | Exception] = []
        self.more_looks: list[dict | Exception] = []
        self.last_look: tuple[list, dict] = ([], {})  # what the input check has read, and what it found
        self.mistakes: list[list | Exception] = []
        self.which: list[str | Exception] = []  # the ticket that is meant, such as "T-1011", or "T-1011 once more" if it is only reported again
        self.checks: list[dict] = []  # the requests of both checks, and the question which ticket is meant
        self.messages = self

    def create(self, **request):
        form = request.get("output_config", {}).get("format", {}).get("schema", {}).get("properties", {})
        if "signs" in form:
            self.checks.append(copy.deepcopy(request))
            read, found = self.last_look
            if read == request["messages"]:
                answer = self.more_looks.pop(0) if self.more_looks else found
            else:
                answer = self.signs.pop(0) if self.signs else {}
            self.last_look = (copy.deepcopy(request["messages"]), answer)
            answer = reply(json.dumps(NO_SIGNS | answer)) if isinstance(answer, dict) else answer
        elif "about" in form:
            self.checks.append(copy.deepcopy(request))
            answer = self.which.pop(0) if self.which else "other"
            if isinstance(answer, str):
                about, again, _ = answer.partition(" once more")
                answer = reply(json.dumps({"about": about, "once_more": bool(again)}))
        elif "mistakes" in form:
            self.checks.append(copy.deepcopy(request))
            answer = self.mistakes.pop(0) if self.mistakes else []
            answer = reply(json.dumps({"mistakes": answer})) if isinstance(answer, list) else answer
        else:
            check_the_order(request["messages"])
            self.requests.append(copy.deepcopy(request))
            answer = self.answers.pop(0)
        if isinstance(answer, Exception):
            raise answer
        return answer


def check_the_order(messages: list[dict]) -> None:
    """The real API refuses a conversation in the wrong order, so the fake one does, too."""
    roles = [message["role"] for message in messages]
    assert roles[0] == roles[-1] == "user" and set(roles) <= {"user", "assistant"}, roles
    for asked, answered in pairwise(messages):
        if asked["role"] == "assistant":
            wanted = [block["id"] for block in map(dict, blocks(asked)) if block["type"] == "tool_use"]
            got = [block["tool_use_id"] for block in map(dict, blocks(answered)) if block["type"] == "tool_result"]
            assert wanted == got, "every tool call needs its result, and right after it"


def blocks(message: dict) -> list:
    return [] if isinstance(message["content"], str) else message["content"]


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
