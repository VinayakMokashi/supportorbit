"""The agent: answers a customer, uses the tools when it needs them, and remembers what was said."""

import json
import re
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import date, datetime
from threading import RLock

from supportorbit.briefing import subject, write_briefing
from supportorbit.kb.answer import CHUNKS, cleaned, finished_text, named_in, titles, with_articles
from supportorbit.kb.index import Hit, Index
from supportorbit.llm import LLM, text_of
from supportorbit.mcp_client import ToolBox, ToolCall
from supportorbit.memory import Channel, Memory, Message, Person, Record, Source, Ticket
from supportorbit.notes import update_note
from supportorbit.prompts import in_words, system_prompt
from supportorbit.secrets_out import without_secrets

ROUNDS = 6  # how often we ask the model for one reply. If it wants more, it is going in circles
MORE_CHUNKS = 2  # from the search that includes the question before
EARLIER = 5  # how many earlier conversations the agent gets to know
NOTHING_SAID = (
    "Your last turn was empty. The customer has not noticed that. They read only what you write, and not what a tool "
    "answers. Write what is still missing in your reply to them."
)
NOTHING_ARRIVED = (
    "Our app failed before your reply was ready. The customer has read nothing of it, only an error message. What your "
    "tool calls have done stays done."
)


class ConversationOver(Exception):
    """The customer has started another one, or was silent for a day. Open a new conversation for this message.

    The text of the error is written for the customer.
    """


@dataclass(frozen=True)
class Reply:
    text: str
    sources: dict[str, str]  # the help articles it names: id -> title
    hits: list[Hit]  # what the search found
    calls: list[ToolCall]  # which tools ran, and what they answered


@dataclass
class Conversation:
    """One conversation with one customer. `Desk.open` makes it, and the first message begins it."""

    customer_id: str
    person: Person | None  # None if they write from an address that we do not know
    channel: Channel
    source: Source
    index: Index
    llm: LLM
    tools: ToolBox
    memory: Memory
    clock: Callable[[], datetime]
    record: Record | None = None  # what the memory keeps of it
    briefing: str = ""  # what the model gets to know before the first message
    system: str = ""  # our instructions
    day: date | None = None  # the date in them
    messages: list[dict] = field(default_factory=list)  # what the model has seen and written. We only ever add to it
    articles: dict[str, str] = field(default_factory=dict)  # those it was given so far: id -> title
    last_question: str = ""  # at first, what the conversation before this one was about
    looked_up: list[dict] = field(default_factory=list)  # every order it has seen. None of that may get into the note
    noted: int = 0  # how many messages the note covers
    lock: RLock = field(default_factory=RLock)  # the next message can come while we write the note

    def reply(self, text: str) -> Reply:
        """Answers the next message of the customer."""
        text = without_secrets(cleaned(text))
        if self.channel == "email":
            text = new_part(text)
        with self.lock:
            if self.record is None:
                self._begin(text)
            elif self.memory.has_ended(self.record, self.clock()):
                raise ConversationOver("This conversation is over. Please start a new one.")
            else:
                self._save("customer", text)  # before the answer, because that may never come
            return self._answer(text)

    def write_note(self) -> None:
        """What the next conversation has to know. This takes a second or two, so show the reply first."""
        with self.lock:
            if self.record and self.noted < len(self.record.messages):
                update_note(self.record, self.looked_up, self.llm)
                self.memory.save(self.record)
                self.noted = len(self.record.messages)

    def end(self) -> None:
        with self.lock:
            try:
                self.write_note()  # first, because the customer may start the next conversation right away
            finally:
                if self.record:
                    self.memory.end(self.record, self.clock())

    def _begin(self, text: str) -> None:
        """Saves the first message, which ends the conversation before, and finds out what we know already."""
        now = self.clock()
        record = self.memory.start(self.customer_id, self.channel, self.source, text, now)
        earlier = []
        if self.person:  # nobody has checked who wrote from an unknown address the last time (P-28)
            newest = self.memory.conversations(self.customer_id, self.source, 1 + EARLIER)
            earlier = [talk for talk in newest if talk.ended and talk.id != record.id]
        self.briefing = write_briefing(self.person, self.channel, earlier, now)
        self.last_question = subject(earlier[0]) if earlier else ""
        self.record = record

    def _save(self, sender: str, text: str) -> None:
        self.record.messages.append(Message(sender, text, self.clock()))
        try:
            self.memory.save(self.record)
        except Exception:
            self.record.messages.pop()  # the customer gets to read an error, and will write again
            raise

    def _answer(self, question: str) -> Reply:
        today, hits = self.clock().date(), self._search(question)
        content = with_articles(question, hits, self.index)
        if not self.messages:
            # After the first answer, the instructions have to stay as they are, with the date in them. If anything
            # changes in front of what the model has thought, the API refuses the whole conversation.
            self.system, self.day = system_prompt(today), today
            content = f"{self.briefing}\n\n{content}"
        elif today != self.day:  # each time. If we say it only once, the model soon goes back to the old date
            content = f"Today is {in_words(today)}.\n\n{content}"
        messages = [*self.messages, {"role": "user", "content": content}]
        calls, beside = [], []  # `beside`: what the model wrote beside its tool calls
        for number in range(1, ROUNDS + 1):
            answer = self.llm.create(
                purpose="answer",
                system=self.system,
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
                self.memory.save(self.record)
            elif answer.stop_reason == "end_turn" and not text_of(answer):
                # Once in a while, the model ends without a word. The same request again could end in the same way.
                messages.append({"role": "user", "content": NOTHING_SAID})
            else:
                break
        # The model takes for granted that the customer has read what stands beside a tool call. It does not say it again.
        text = finished_text(answer, beside)
        if self.channel == "email":  # plain text, where stars do not make a word bold
            text = text.replace("**", "")
        if text_of(answer):
            messages.append({"role": "assistant", "content": answer.content})
        self._save("agent", text)  # if this fails, the customer never reads it. So the model remembers it only after that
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
                call = self.tools.call(block.name, block.input, self.customer_id, self.record.id)
                calls.append(call)
                self._keep(call)
                results.append(
                    {"type": "tool_result", "tool_use_id": block.id, "content": call.output, "is_error": call.failed}
                )
        return [{"role": "assistant", "content": content}, {"role": "user", "content": results}]

    def _keep(self, call: ToolCall) -> None:
        result = {} if call.failed else json.loads(call.output)
        if "ticket_id" in result:
            self.record.tickets.append(Ticket(result["ticket_id"], result["priority"], self.clock()))
        if "status" in result:
            self.looked_up.append(result)

    def _remember(self, question: str, hits: list[Hit], messages: list[dict]) -> None:
        self.messages = [*messages]
        self.articles |= titles(hits)
        self.last_question = question


def new_part(mail: str) -> str:
    """Most email programs repeat the older mails below the new text. We know those already."""
    return re.sub(r"^(?:>.*|On .+ wrote:)$\n?", "", mail, flags=re.M).strip() or mail
