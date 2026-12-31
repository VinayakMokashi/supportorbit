"""The agent: answers a customer, uses the tools when it needs them, and remembers what was said."""

import json
import re
from collections.abc import Callable
from contextlib import suppress
from dataclasses import dataclass, field, replace
from datetime import datetime
from itertools import groupby
from threading import RLock

from supportorbit.briefing import not_noted, subject, what_changed, write_briefing
from supportorbit.kb.answer import CHUNKS, LONGEST, cleaned, finished_text, named_in, titles, with_articles
from supportorbit.kb.index import Hit, Index
from supportorbit.llm import LLM, text_of
from supportorbit.mcp_client import ToolBox, ToolCall
from supportorbit.memory import Channel, Memory, Message, OutOfDate, Person, Record, Source, Ticket
from supportorbit.notes import update_note
from supportorbit.prompts import system_prompt
from supportorbit.secrets_out import without_secrets

ROUNDS = 6  # how often we ask the model for one reply. If it wants more, it is going in circles
MORE_CHUNKS = 2  # from the search that includes the question before
EARLIER = 5  # how many earlier conversations the agent gets to know
LOOK_BACK = 20  # among how many we look for them. Some may be of no use, because our app failed and nobody answered
OUR_ADDRESS = "support@tallybrindle.example.com"  # as in help article KB-24
NOTHING_SAID = (
    "Your last turn was empty. The customer has not noticed that. They read only what you write, and not what a tool "
    "answers. Write what is still missing in your reply to them."
)
NOTHING_ARRIVED = (
    "Our app failed before your reply was ready. The customer has read nothing of it, only an error message. What your "
    "tool calls have done stays done."
)


class ConversationOver(Exception):
    """The customer has started another one or was silent for a day, or the model refused to go on. Open a new
    conversation for this message.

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
    earlier: list[Record] = field(default_factory=list)  # the conversations before this one, the newest first
    system: str = ""  # our instructions
    briefing: str = ""  # what the model gets to know before the first message
    begun: datetime | None = None  # when it got them. They stay as they were at that moment
    unread: list[str] = field(default_factory=list)  # what the customer wrote and the model does not know yet
    messages: list[dict] = field(default_factory=list)  # what the model has seen and written. We only ever add to it
    articles: dict[str, str] = field(default_factory=dict)  # those it was given so far: id -> title
    last_question: str = ""  # at first, what the conversation before this one was about
    looked_up: list[dict] = field(default_factory=list)  # every order it has seen. None of that may get into the note
    lock: RLock = field(default_factory=RLock)  # the next message can come while we write the note

    def reply(self, text: str) -> Reply:
        """Answers the next message of the customer."""
        if self.channel == "email":
            text = new_part(text)  # before we count the characters, because the older mails below it can be long
        text = without_secrets(cleaned(text))
        with self.lock:
            if self.record is None:
                self._begin(text)
            elif self.memory.has_ended(self.record, self.clock()):
                raise ConversationOver("This conversation is over. Please start a new one.")
            else:
                self._save("customer", text)  # before the answer, because that may never come
            self.unread.append(text)
            return self._answer("\n\n".join(text for text, _ in groupby(self.unread)))  # after an error, many send the same again

    def write_note(self) -> None:
        """What the next conversation has to know. This takes a second or two, so show the reply first."""
        with self.lock:
            if self.record and self.record.noted < len(self.record.messages):
                record = replace(self.record)  # a copy. If we cannot save the note, we have to write it again
                update_note(record, self.looked_up, self.llm)
                self.memory.save(record)
                self.record = record

    def end(self) -> None:
        with self.lock:
            try:
                self.write_note()  # first, because the customer may start the next conversation right away
            finally:
                if self.record:
                    self.memory.end(self.record, self.clock())

    def _begin(self, text: str) -> None:
        """Saves the first message, which ends the conversation before, and finds out what we know already."""
        record = self.memory.start(self.customer_id, self.channel, self.source, text, self.clock())
        if self.person:  # nobody has checked who wrote from an unknown address the last time (P-28)
            newest = self.memory.conversations(self.customer_id, self.source, 1 + LOOK_BACK)
            before = [talk for talk in newest if talk.ended and talk.id != record.id]
            self.earlier = newest_answered(before, EARLIER)
            self.last_question = "\n".join(subject(talk) for talk in newest_answered(before, 1)).strip()
        self.record = record

    def _save(self, sender: str, text: str) -> None:
        self.record.messages.append(Message(sender, text, self.clock()))
        try:
            self.memory.save(self.record)
        except Exception:
            self.record.messages.pop()  # the customer gets to read an error, and will write again
            raise

    def _answer(self, question: str) -> Reply:
        now, hits = self.clock(), self._search(question)
        if not self.messages:
            # After the first answer, both have to stay as they are, with the date in them. If anything changes in
            # front of what the model has thought, the API refuses the whole conversation.
            self.system, self.begun = system_prompt(now.date()), now
            self.briefing = write_briefing(self.person, self.channel, self.earlier, now)
            first = [self.briefing]
        else:  # each time. If we say it only once, the model soon goes back to the old date
            tickets = [ticket for talk in [*self.earlier, self.record] for ticket in talk.tickets]
            first = what_changed(self.begun, now, tickets)
        content = "\n\n".join([*first, with_articles(question, hits, self.index)])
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
        if answer.stop_reason == "refusal":
            self._end_after_refusal()
        # The model takes for granted that the customer has read what stands beside a tool call. It does not say it again.
        text = finished_text(answer, beside)
        if self.channel == "email":  # plain text, where stars do not make a word bold
            text = text.replace("**", "")
        if text_of(answer):
            messages.append({"role": "assistant", "content": answer.content})
        self._save("agent", text)  # if this fails, the customer never reads it. So the model remembers it only after that
        self._remember(question, hits, messages)
        return Reply(text, named_in(text, self.articles), hits, calls)

    def _end_after_refusal(self) -> None:
        """As long as the model gets to read certain words, it refuses whatever comes after them.

        So this conversation is over, and the next one begins without them. They stay in the memory.
        """
        self.record.noted = len(self.record.messages)
        self.memory.end(self.record, self.clock())
        for talk in filter(not_noted, self.earlier):  # we do not know which words it was, and it has read these, too
            talk.noted = len(talk.messages)
            with suppress(OutOfDate):  # then its note has been written since we read it
                self.memory.save(talk)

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
        self.messages, self.unread = [*messages], []
        self.articles |= titles(hits)
        self.last_question = question


def newest_answered(talks: list[Record], number: int) -> list[Record]:
    """The newest ones, until this many had an answer. If our app failed, the customer may have tried several times."""
    answered = [any(message.sender == "agent" for message in talk.messages) for talk in talks]
    return [talk for place, talk in enumerate(talks) if sum(answered[:place]) < number]


def new_part(mail: str) -> str:
    """Most email programs repeat the older mails below the new text. We know those already.

    Many put a ">" in front of each line. Outlook does not. There, an older mail looks just like one that the customer
    wants to show us, and article KB-22 asks for suspicious emails. So those go only if the whole is too long to read.
    """
    if "forwarded message" in mail.lower():
        return mail
    new = re.sub(r"^(?:>.*|On .+ wrote:\r?)$\n?", "", mail, flags=re.M).strip() or mail
    if len(new) > LONGEST:
        from_us = rf"^(?:[-_]{{5}}.*\n\s*)?\*?(?:From|Von|De) ?:.*{re.escape(OUR_ADDRESS)}"
        new = re.sub(rf"{from_us}[\s\S]*", "", new, flags=re.M | re.I).strip() or new
    return new
