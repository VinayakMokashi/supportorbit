"""The agent: answers a customer, and uses the tools when it needs them."""

from dataclasses import dataclass, field
from datetime import date

from supportorbit.kb.answer import CHUNKS, cleaned, finished_text, named_in, titles, with_articles
from supportorbit.kb.index import Hit, Index
from supportorbit.llm import LLM, text_of
from supportorbit.mcp_client import ToolBox, ToolCall
from supportorbit.prompts import system_prompt

ROUNDS = 6  # how often we ask the model for one reply. If it wants more, it is going in circles
MORE_CHUNKS = 2  # from the search that includes the question before
NOTHING_SAID = (
    "Your last turn was empty. The customer has not noticed that. They read only what you write, and not what a tool "
    "answers. Write what is still missing in your reply to them."
)
NOTHING_ARRIVED = (
    "Our app failed before your reply was ready. The customer has read nothing of it, only an error message. What your "
    "tool calls have done stays done."
)


@dataclass(frozen=True)
class Reply:
    text: str
    sources: dict[str, str]  # the help articles it names: id -> title
    hits: list[Hit]  # what the search found
    calls: list[ToolCall]  # which tools ran, and what they answered


@dataclass
class Conversation:
    """One conversation with one customer."""

    customer_id: str
    index: Index
    llm: LLM
    tools: ToolBox
    today: date
    messages: list[dict] = field(default_factory=list)  # what the model has seen and written. We only ever add to it
    articles: dict[str, str] = field(default_factory=dict)  # those it was given so far: id -> title
    last_question: str = ""

    def reply(self, question: str) -> Reply:
        question = cleaned(question)
        hits = self._search(question)
        messages = [*self.messages, {"role": "user", "content": with_articles(question, hits, self.index)}]
        calls, beside = [], []  # `beside`: what the model wrote beside its tool calls
        for number in range(1, ROUNDS + 1):
            answer = self.llm.create(
                purpose="answer",
                system=system_prompt(self.today),
                messages=messages,
                tools=self.tools.descriptions,
                tool_choice={"type": "auto" if number < ROUNDS else "none"},
            )
            if answer.stop_reason == "tool_use":
                beside.append(text_of(answer))
                messages += self._use_tools(answer.content, calls)
                # Now, and not at the end: if the next call to the model fails, the ticket is open all the
                # same. When the customer tries again, the agent has to know that.
                self._remember(question, hits, [*messages, {"role": "user", "content": NOTHING_ARRIVED}])
            elif answer.stop_reason == "end_turn" and not text_of(answer):
                # Once in a while, the model ends without a word. The same request again could end in the same way.
                messages.append({"role": "user", "content": NOTHING_SAID})
            else:
                break
        # The model takes for granted that the customer has read what stands beside a tool call. It does not say it again.
        text = finished_text(answer, beside)
        if text_of(answer):
            messages.append({"role": "assistant", "content": answer.content})
        self._remember(question, hits, messages)
        return Reply(text, named_in(text, self.articles), hits, calls)

    def _search(self, question: str) -> list[Hit]:
        """A follow-up such as "Could she change things as well?" finds nothing by itself.

        So we also search for it together with the question before.
        """
        hits = self.index.search(question, CHUNKS)
        if self.last_question:
            known = {hit.chunk.id for hit in hits}
            both = self.index.search(f"{self.last_question}\n{question}", CHUNKS + MORE_CHUNKS)
            hits += [hit for hit in both if hit.chunk.id not in known][:MORE_CHUNKS]
        return hits

    def _use_tools(self, content: list, calls: list[ToolCall]) -> list[dict]:
        """Run the tools that the model asked for. Returns the two messages that this adds to the conversation."""
        results = []
        for block in content:
            if block.type == "tool_use":
                call = self.tools.call(block.name, block.input, self.customer_id)
                calls.append(call)
                results.append(
                    {"type": "tool_result", "tool_use_id": block.id, "content": call.output, "is_error": call.failed}
                )
        return [{"role": "assistant", "content": content}, {"role": "user", "content": results}]

    def _remember(self, question: str, hits: list[Hit], messages: list[dict]) -> None:
        self.messages = [*messages]
        self.articles |= titles(hits)
        self.last_question = question
