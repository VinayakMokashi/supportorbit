"""Stand-ins for the two models, so tests are free, fast and always the same."""

import copy
import hashlib
from math import hypot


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


def fake_embedding(text: str) -> list[float]:
    """Numbers that depend on the text and mean nothing. Like a real embedding, they have length 1."""
    numbers = hashlib.sha256(text.encode()).digest()
    return [number / hypot(*numbers) for number in numbers]


def words(number: int) -> str:
    return " ".join(["word"] * number)
