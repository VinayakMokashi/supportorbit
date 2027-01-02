"""The only door between our code and a model.

Every call goes through `LLM.create`, so every call is checked against the budget, timed and
written to the spend log. A test makes sure no other file uses the Anthropic library.
"""

import json
import time
from dataclasses import asdict
from typing import Literal

import anthropic
from anthropic.types import Message

from supportorbit.config import AGENT_EFFORT, AGENT_MODEL, secret
from supportorbit.spend import SpendLog, Tokens, cost_of
from supportorbit.tracing import Trace

Effort = Literal["low", "medium", "high"]


class Unfinished(RuntimeError):
    """The model refused, or it came to no end. Asking again with the same words would probably end in the same way."""


class LLM:
    def __init__(self, client=None, spend: SpendLog | None = None):
        """Tests pass in a fake client. Without one, the real client is made on first use."""
        self._client = client
        self.spend = spend or SpendLog()

    def _connect(self):
        if self._client is None:
            key = secret("ANTHROPIC_API_KEY")
            if not key:
                raise RuntimeError("No API key. Copy .env.example to .env and fill in ANTHROPIC_API_KEY.")
            self._client = anthropic.Anthropic(api_key=key, timeout=90)  # the longest answer takes about 40 seconds
        return self._client

    def create(
        self,
        *,
        purpose: str,
        system: str,
        messages: list[dict],
        model: str = AGENT_MODEL,
        effort: Effort = AGENT_EFFORT,
        max_tokens: int = 8192,
        **options,
    ) -> Message:
        """Ask a model. `purpose` is a short label for the spend log, such as "answer".

        `max_tokens` also has to cover the model's thinking, so keep it well above the length
        of the reply. With 4,096, one answer in 5,708 was cut off. Only what is used costs money.
        Sampling settings such as temperature do not exist for these models.
        """
        if options.get("stream"):
            raise ValueError("A streamed answer comes without its token counts, so we could not count its cost.")
        self.spend.check(model)
        started = time.perf_counter()
        try:
            message = self._connect().messages.create(
                model=model,
                max_tokens=max_tokens,
                # The system prompt is the same in every call, so let the API reuse it at a tenth of the price.
                system=[{"type": "text", "text": system, "cache_control": {"type": "ephemeral"}}],
                messages=messages,
                output_config={"effort": effort, **options.pop("output_config", {})},
                **options,
            )
        except anthropic.APIError as problem:  # no internet, a wrong key, a busy server
            raise RuntimeError(f"The call to the model failed. {problem}") from problem
        self.spend.record(
            purpose=purpose,
            model=model,
            tokens=Tokens.from_usage(message.usage),
            milliseconds=round((time.perf_counter() - started) * 1000),
        )
        try:
            message.model_dump_json()
        except ValueError as problem:  # half an emoji, say. In a conversation, it would make every later call fail
            raise RuntimeError("The model wrote something that nobody can send or save.") from problem
        return message

    def fill_in(self, *, purpose: str, system: str, text: str, shape: dict, effort: str = "low") -> dict:
        """A small question whose answer has a fixed form. `shape` is its JSON schema."""
        answer = self.create(
            purpose=purpose,
            system=system,
            messages=[{"role": "user", "content": text}],
            effort=effort,
            max_tokens=4096,
            output_config={"format": {"type": "json_schema", "schema": shape}},
        )
        try:
            return json.loads(text_of(answer) if answer.stop_reason == "end_turn" else "")
        except ValueError as problem:
            raise Unfinished(f"The model did not fill in the form (stop reason: {answer.stop_reason}).") from problem


class TracedLLM(LLM):
    """For one conversation. It hands each call on to the `LLM` that all of them share, and writes it into the trace."""

    def __init__(self, llm: LLM, trace: Trace):
        super().__init__(spend=llm.spend)
        self._llm, self._trace = llm, trace

    def create(self, *, purpose: str, model: str = AGENT_MODEL, effort: Effort = AGENT_EFFORT, **request) -> Message:
        call = {"purpose": purpose, "model": model, "effort": effort, "status": "failed"}
        started = time.perf_counter()
        try:
            message = self._llm.create(purpose=purpose, model=model, effort=effort, **request)
            tokens = Tokens.from_usage(message.usage)
            cost = round(cost_of(model, tokens), 9)  # without the tiny error that computers make with such numbers
            call |= {"status": "ok", "stop_reason": message.stop_reason, "tokens": asdict(tokens), "cost_usd": cost}
            return message
        except Exception as problem:
            call["error"] = str(problem)
            raise
        finally:
            self._trace.add("model call", **call, milliseconds=round((time.perf_counter() - started) * 1000))


def text_of(message: Message) -> str:
    """The words the model wrote. A reply can also hold thinking and tool calls, which this skips."""
    return "\n\n".join(block.text for block in message.content if block.type == "text").strip()
