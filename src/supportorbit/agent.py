"""The agent: answers a customer, uses the tools when it needs them, and remembers what was said.

`Conversation.reply` shows the way of a message: first the input check, then the model with its tools, then the
output check. No reply gets out in any other way, not even one from the cache.
"""

import json
import logging
from collections.abc import Callable
from dataclasses import dataclass, field, replace
from datetime import date, datetime
from itertools import groupby
from threading import RLock
from typing import Any

from supportorbit.briefing import not_noted, subject, what_changed, write_briefing
from supportorbit.cache import Cache, Kind, same
from supportorbit.config import AGENT_EFFORT
from supportorbit.emails import new_part, readable
from supportorbit.faq import general_answer, is_general, made_with
from supportorbit.guardrails.handover import NO_TICKET, for_the_model, in_our_words, is_there_already, missing, opened_afterwards, priority_of, summary
from supportorbit.guardrails.input_check import RULE_FOR, Signs, by_pattern, decide, hangs_on_still_broken, is_unhappy, look_for_signs, newest_for, taken_care_of
from supportorbit.guardrails.output_check import Given, Verdict, check
from supportorbit.guardrails.rules import NO_ANSWER, STOPPED, Handover, Rule, together
from supportorbit.guardrails.which_ticket import OTHER, UNCLEAR, WAITS, ask_which_one, open_matters, which_ticket
from supportorbit.kb.answer import CHUNKS, article_text, cleaned, finished_text, named_in, titles, with_articles
from supportorbit.kb.index import Hit, Index
from supportorbit.llm import LLM, TracedLLM, Unfinished, text_of
from supportorbit.mcp_client import ToolBox, ToolCall
from supportorbit.memory import Channel, Memory, Message, Person, Record, Source, Ticket
from supportorbit.notes import update_note
from supportorbit.prompts import system_prompt
from supportorbit.secrets_out import without_secrets
from supportorbit.tools import REPLY_WITHIN
from supportorbit.tracing import Trace, Traces

log = logging.getLogger(__name__)

ROUNDS = 6  # how often we ask the model for one reply. If it wants more, it is going in circles
MORE_CHUNKS = 2  # from the search that includes the question before
EARLIER = 5  # how many earlier conversations the agent gets to know
LOOK_BACK = 20  # among how many we look for them. Some may be of no use, because our app failed and nobody answered
NOTHING_SAID = (
    "Your last turn was empty. The customer has not noticed that. They read only what you write, and not what a tool "
    "answers. Write what is still missing in your reply to them."
)
NOTHING_ARRIVED = (
    "Our app failed before your reply was ready. The customer has read nothing of it, only an error message. What your "
    "tool calls have done stays done."
)
NOT_SENT = (
    "Our app has not sent what you wrote beside your tool calls. Instead of all that, the customer has read only your next "
    "message."
)
LOOKUP_FAILED = (
    "From our app, not from the customer: the lookup did not work, so you know nothing about that order right now. Say that you "
    "are sorry and could not check it. Guess nothing: name no status and no day, and do not work one out from what an article "
    "calls usual."
)
PASS_IT_ON = "Offer to pass the question on to our team, and open a ticket only if the customer says yes."
IS_PASSED_ON = "Our team has this message already, so there is nothing to offer."
PROMISED = "The agent promised a reply from a person without a ticket"
NOTICED = "The agent found it urgent"  # why a person takes over if the model asks for one, and our check saw no reason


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
    calls: list[ToolCall]  # which tools ran since the reply before, and what they answered
    news: list[str]  # what our app told the model on top, such as a new day, a promised time that has passed, or a handover
    handover: str  # why a person takes over. Empty if the agent goes on alone
    ticket: str  # the one that was opened for this message, or empty
    already: str  # if a person is needed, but has all of it already: the older ticket for that. Otherwise empty
    stopped: list[str]  # what was wrong with the words of the model. Then the customer got ours
    cache: str  # "hit" or "miss" for a general question. Empty if the answer is only for this customer, so that we do not keep it


@dataclass
class Turn:
    """One message on its way to a reply."""

    question: str  # what the customer wrote, with everything that an email quotes
    topic: str  # the same without the quotes of what we wrote
    before: list[Message]  # what was said earlier in this conversation
    news: list[str]
    today: date  # it stays the same if midnight passes while we work on the reply
    made_with: str  # which entries of the cache count
    hits: list[Hit] = field(default_factory=list)
    messages: list[dict] = field(default_factory=list)  # what the model has seen and written, up to now
    cache: str = ""  # for a general question: "hit" if we had its answer already, otherwise "miss"
    for_all: str = ""  # that answer, as the model wrote it
    unhappy: bool = False  # the customer says so in this message
    beside: list[str] = field(default_factory=list)  # what the model wrote beside its tool calls
    last_words: list = field(default_factory=list)  # what it wrote at the end, with its thoughts
    refused: bool = False
    handover: str = ""
    ticket: dict | None = None  # opened for this message. There is never a second one (rule P-20)
    told: bool = False  # the model knows about it
    taken: dict | None = None  # the ticket with which a person has the same matter already
    knows_taken: bool = False  # the model wanted to open another one for it, and we have told it about this one
    already: str = ""  # the same, but only if the message needs a person, or if the agent has no answer to it
    asks_which: str = ""  # what the model is told if the message can be about several open tickets
    put_off: set[str] = field(default_factory=set)  # the signs of such a message. They count as soon as we know which ticket is meant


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
    cache: Cache
    traces: Traces
    clock: Callable[[], datetime]
    record: Record | None = None  # what the memory keeps of it
    trace: Trace | None = None  # everything that happens in it, for us to read
    earlier: list[Record] = field(default_factory=list)  # the conversations before this one, the newest first
    system: str = ""  # our instructions
    briefing: str = ""  # what the model gets to know before the first message
    begun: datetime | None = None  # when it got them. They stay as they were at that moment
    unread: list[str] = field(default_factory=list)  # what the customer wrote and the model does not know yet
    messages: list[dict] = field(default_factory=list)  # what the model has seen and written. We only ever add to it
    articles: dict[str, str] = field(default_factory=dict)  # those it was given so far: id -> title
    last_question: str = ""  # at first, what the conversation before this one was about
    looked_up: list[dict] = field(default_factory=list)  # every order it has seen. None of that may get into the note
    calls: list[ToolCall] = field(default_factory=list)  # the tools that ran since the last reply that arrived
    unhappy: bool = False  # the customer has said so before in this conversation (rule P-17)
    owed: Handover | None = None  # a person has to take over, but the ticket system did not answer
    put_off: set[str] = field(default_factory=set)  # the signs of the message before, if the agent has asked which ticket it was about
    lock: RLock = field(default_factory=RLock)  # the next message can come while we write the note

    def reply(self, text: str) -> Reply:
        """Answers the next message of the customer."""
        if self.channel == "email":
            text = readable(text)  # before we count the characters, because the older mails below it can be long
        text = without_secrets(cleaned(text))
        with self.lock:
            if self.record is None:
                self._begin(self._new(text))
            elif self.memory.has_ended(self.record, self.clock()):
                raise ConversationOver("This conversation is over. Please start a new one.")
            else:
                self._save("customer", self._new(text))  # before the answer, because that may never come
            self.trace.add("message in", customer=self.customer_id, channel=self.channel, text=self.record.messages[-1].text)
            self.unread.append(text)
            turn = self._read()
            handover = self._check_message(turn)
            self._add_articles(turn)
            if handover:
                self._hand_over_first(turn, handover)
            elif turn.asks_which:
                self._tell_model(turn, turn.asks_which)
            return self._check_answer(turn, self._draft(turn))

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
        self.record, self.trace = record, self.traces.begin(record.id, self.clock)
        self.llm = TracedLLM(self.llm, self.trace)

    def _new(self, text: str) -> str:
        """What the memory keeps of a message, and what we search for."""
        return new_part(text) if self.channel == "email" else text

    def _save(self, sender: str, text: str) -> None:
        self.record.messages.append(Message(sender, text, self.clock()))
        try:
            self.memory.save(self.record)
        except Exception:
            self.record.messages.pop()  # the customer gets to read an error, and will write again
            raise

    # --- from the message to what the model wants to say ---

    def _read(self) -> Turn:
        """What the customer wants now, and what our app has to tell the model: the briefing, or what has changed since then."""
        unread = [text for text, _ in groupby(self.unread)]  # after an error, many send the same again
        question, topic = "\n\n".join(unread), "\n\n".join(map(self._new, unread))
        now, news = self.clock(), []
        if not self.messages:
            # After the first answer, both have to stay as they are, with the date in them. If anything changes in
            # front of what the model has thought, the API refuses the whole conversation.
            self.system, self.begun = system_prompt(now.date()), now
            self.briefing = write_briefing(self.person, self.channel, self.earlier, now)
        else:  # each time. If we say it only once, the model soon goes back to the old date
            tickets = [ticket for talk in [*self.earlier, self.record] for ticket in talk.tickets]
            news = what_changed(self.begun, now, tickets)
        before = self.record.messages[: -len(self.unread)]
        return Turn(question, topic, before, news, now.date(), made_with(self.index, now.date()))

    def _check_message(self, turn: Turn) -> Handover | None:
        """The input check: why a person has to take over, if one has to. It also finds the questions that are the same for everybody."""
        now = self.clock()
        signs = look_for_signs(turn.topic, turn.before, self.record, self.earlier, now, self.llm, self.unhappy)
        signs = self._find_ticket(turn, signs, now)
        turn.unhappy = (is_unhappy(signs) or is_unhappy(Signs(self.put_off))) and not turn.put_off  # so that it counts once
        if ticket := taken_care_of(signs, self.record, self.earlier, now):
            turn.taken = {"ticket_id": ticket.id, "priority": ticket.priority, "reply_within": REPLY_WITHIN[ticket.priority]}
        decision = None if turn.asks_which else decide(signs, self.record, self.earlier, now, self.unhappy)
        turn.already = decision.id if isinstance(decision, Ticket) else ""
        handover = together(self.owed, None if turn.already else decision)
        if is_general(turn.question, turn.before, signs) and not (handover or turn.news or self.calls):
            turn.cache = "miss"  # until we find its answer there
        self.trace.add(
            "guardrail decision",
            check="input",
            decision="escalate" if handover else "already escalated" if turn.already else "ask which ticket" if turn.asks_which else "clear",
            reason=handover.reason if handover else "",
            ticket=turn.already,
            signs={**vars(signs), "found": sorted(signs.found), "new": sorted(signs.new)},
            patterns=sorted(by_pattern(turn.topic)),  # those of our code. The model has the last word about them
        )
        return handover

    def _find_ticket(self, turn: Turn, signs: Signs, now: datetime) -> Signs:
        """Somebody who waits for several answers can mean any of them. If nobody can tell which one, we ask, but never twice in a row.

        And before a person is called for a problem that is still there, we look whether the customer says that at all. If they only
        report it once more, the ticket that is there is enough (rule P-27)."""
        matters, needs_a_person = open_matters(self.record, self.earlier), signs.found & RULE_FOR.keys()
        fits_several = len(matters) > 1 and (self.put_off or signs.found & WAITS and not needs_a_person)
        if self.owed or not (fits_several or hangs_on_still_broken(signs, self.record, self.earlier, now, self.unhappy)):
            return signs
        try:
            about, once_more = which_ticket(turn.topic, turn.before, matters, self.llm)
        except RuntimeError as problem:
            log.warning("%s: nobody has looked which ticket is meant. %s", self._place(), problem)
            about, once_more = UNCLEAR if self.put_off else OTHER, False
        if about == OTHER and not (self.put_off and needs_a_person):
            return signs
        if about == UNCLEAR and fits_several and not self.put_off:
            log.info("%s: it is unclear which ticket is meant: %s.", self._place(), ", ".join(matters))
            turn.asks_which, turn.put_off = ask_which_one(matters), signs.found
            return replace(signs, ticket="")
        if once_more and about in matters and not self.put_off:
            log.info("%s: the problem of ticket %s is only reported once more.", self._place(), about)
            return replace(signs, found=signs.found - {"still_broken"}, ticket=about)
        newest = signs.ticket if signs.ticket in matters else [*matters][-1]
        return replace(signs, found=signs.found | self.put_off, ticket=about if about in matters else newest)

    def _add_articles(self, turn: Turn) -> None:
        """What the model gets for the message: the briefing or what has changed, the articles, and the message itself."""
        turn.hits = self._search(turn)
        first = turn.news if self.messages else [self.briefing]
        content = "\n\n".join([*first, with_articles(turn.question, turn.hits, self.index)])
        turn.messages = [*self.messages, {"role": "user", "content": content}]

    def _hand_over_first(self, turn: Turn, handover: Handover) -> None:
        """The ticket is open before the model says a word."""
        self._hand_over(turn, handover)
        if turn.ticket:
            self._tell_model(turn, for_the_model(handover, turn.ticket))
            turn.told = True
            self._keep_so_far(turn)

    def _tell_model(self, turn: Turn, line: str) -> None:
        turn.news.append(line)
        turn.messages.append({"role": "user", "content": line})

    def _draft(self, turn: Turn) -> str:
        """What the model wants to say. Nothing, if the customer has to get our own words."""
        if turn.handover and not turn.ticket:
            return ""  # nobody has been told yet, so there is nothing to say but that
        try:
            return (self._general_answer(turn) if turn.cache else "") or self._answer(turn)
        except RuntimeError as problem:
            if not turn.ticket and not isinstance(problem, Unfinished):
                raise  # no internet, say. The customer can send the message again
            log.warning("%s: the customer gets our own words. %s", self._place(), problem)
            self._give_up(turn, NO_ANSWER)
            return ""

    def _general_answer(self, turn: Turn) -> str:
        """The answer that everybody gets: the one that we have kept, or a new one. Empty if the model did not finish it."""
        kept = self._look_up(turn, "answer", same(turn.question))
        try:
            turn.for_all = kept or general_answer(turn.question, turn.hits, self.index, turn.today, self.llm)
        except Unfinished as problem:
            log.warning("%s: this question goes to the agent after all. %s", self._place(), problem)
            turn.cache = ""
            return ""
        turn.cache = "hit" if kept else "miss"
        turn.last_words = [{"type": "text", "text": turn.for_all}]
        return turn.for_all

    def _answer(self, turn: Turn) -> str:
        """Lets the model write, and runs the tools that it asks for."""
        effort = AGENT_EFFORT
        for number in range(1, ROUNDS + 1):
            answer = self.llm.create(
                purpose="answer",
                system=self.system,
                messages=turn.messages,
                tools=self.tools.descriptions,
                tool_choice={"type": "auto" if number < ROUNDS else "none"},
                effort=effort,
            )
            if answer.stop_reason == "tool_use":
                turn.beside.append(text_of(answer))
                self._use_tools(turn, answer.content)
                # Now, and not at the end: if the next call to the model fails, the ticket is open all the
                # same. When the customer tries again, the agent has to know that.
                self._keep_so_far(turn)
            elif answer.stop_reason == "max_tokens" and effort != "low":
                # It has thought until there was no room left for the reply. A long email full of older mails can do that.
                effort = "low"
            elif answer.stop_reason == "end_turn" and not text_of(answer):
                # Once in a while, the model ends without a word. The same request again could end in the same way.
                turn.messages.append({"role": "user", "content": NOTHING_SAID})
            else:
                break
        turn.refused = answer.stop_reason == "refusal"
        turn.last_words = answer.content if text_of(answer) else []
        # The model takes for granted that the customer has read what stands beside a tool call. It does not say it again.
        return finished_text(answer, turn.beside)

    def _end_after_refusal(self) -> None:
        """As long as the model gets to read certain words, it refuses whatever comes after them.

        So this conversation is over, and the next one begins without them. They stay in the memory.
        """
        self.record.noted = len(self.record.messages)
        self.memory.end(self.record, self.clock())
        for talk in filter(not_noted, self.earlier):  # we do not know which words it was, and it has read these, too
            self.memory.leave_out(talk)

    def _search(self, turn: Turn) -> list[Hit]:
        """A follow-up such as "Could she change things as well?" finds nothing by itself.

        So we also search for it together with the question before. A general question can do without.
        """
        hits = self._find(turn, turn.topic, CHUNKS)
        if self.last_question and not turn.cache:
            known = {hit.chunk.id for hit in hits}
            both = self._find(turn, f"{self.last_question}\n{turn.topic}", CHUNKS + MORE_CHUNKS)
            hits += [hit for hit in both if hit.chunk.id not in known][:MORE_CHUNKS]
        return hits

    def _find(self, turn: Turn, text: str, k: int) -> list[Hit]:
        """What the search finds. If somebody has asked the same today, we have that already."""
        found = self._look_up(turn, "search", same(text), k)
        if found is None:
            hits = self.index.search(text, k)
            self.cache.put(turn.made_with, "search", same(text), k, value=[(hit.chunk.id, hit.score) for hit in hits])
        else:
            chunks = {chunk.id: chunk for chunk in self.index.chunks}
            hits = [Hit(chunks[id], score) for id, score in found]
        self.trace.add("KB search", text=text, found=[{"chunk": hit.chunk.id, "score": round(hit.score, 4)} for hit in hits])
        return hits

    def _look_up(self, turn: Turn, kind: Kind, *question: str | int) -> Any | None:
        """What the cache has, or None. Every look into it leaves a line in the log and an event in the trace."""
        found = self.cache.get(turn.made_with, kind, *question)
        result = "miss" if found is None else "hit"
        log.info("%s: %s cache %s.", self._place(), kind, result)
        self.trace.add("cache lookup", cache=kind, result=result)
        return found

    def _use_tools(self, turn: Turn, content: list) -> None:
        """Run the tools that the model asked for, and add the results to the conversation. Our app may have something to say about them."""
        results, lines, knows_taken = [], [], turn.knows_taken  # what it asks for twice in one go, it has not read yet
        for block in content:
            if block.type == "tool_use":
                there = turn.ticket or (None if knows_taken else turn.taken)
                if block.name == "create_ticket" and there:
                    output, failed = json.dumps(there), False  # the model gets the one that is there already
                    self._trace_call(block.name, block.input, there, "not run")
                    if not turn.ticket:
                        turn.knows_taken = True
                        lines.append(is_there_already(newest_for(there["ticket_id"], self.record, self.earlier), self.clock()))
                else:
                    call = self._call(turn, block.name, block.input)
                    output, failed = call.output, call.failed
                    if call.name == "lookup_order" and json.loads(output).get("error") == "unavailable":
                        lines.append(f"{LOOKUP_FAILED} {IS_PASSED_ON if turn.ticket or turn.taken else PASS_IT_ON}")
                results.append({"type": "tool_result", "tool_use_id": block.id, "content": output, "is_error": failed})
        lines = [line for line in dict.fromkeys(lines) if line not in turn.news]  # a second try fails in the same way
        turn.news += lines
        results += [{"type": "text", "text": line} for line in lines]
        turn.messages += [{"role": "assistant", "content": content}, {"role": "user", "content": results}]
        turn.told = bool(turn.ticket)

    def _call(self, turn: Turn, name: str, input: dict) -> ToolCall:
        call = self.tools.call(name, input, self.customer_id, self.record.id)
        self.calls.append(call)
        output = json.loads(call.output)
        self._trace_call(call.name, call.input, output, "failed" if call.failed else "ok")
        result = {} if call.failed else output
        if "ticket_id" in result:
            older, turn.ticket, turn.taken = turn.taken, result, None  # the older one was not enough
            self.record.tickets.append(Ticket(result["ticket_id"], result["priority"], self.clock(), follows=older["ticket_id"] if older else ""))
            if result["priority"] in ("high", "urgent") and not turn.handover:  # nothing that stays with the agent gets one of these
                self._mark(turn, NOTICED)
        if "status" in result:
            self.looked_up.append(result)
        return call

    def _trace_call(self, name: str, input: dict, output: dict, status: str) -> None:
        self.trace.add("tool call", tool=name, customer=self.customer_id, input=input, output=output, status=status)

    # --- a person takes over ---

    def _hand_over(self, turn: Turn, handover: Handover) -> None:
        """A person takes over (rule P-11): a ticket, and a mark on the conversation. The reply tells the customer."""
        turn.handover = handover.reason
        turn.taken = None  # a ticket that they have already is not enough any more
        if not turn.ticket:
            self._open_ticket(turn, handover.reason, handover.priority, handover.follows, handover.see_also)
        if turn.ticket:
            self._mark(turn, handover.reason, handover.follows)
            self.owed = None
        else:
            self._owe(handover)

    def _owe(self, handover: Handover) -> None:
        """Nobody could be told. Our code tries it again with the next message."""
        self.owed = handover
        self.trace.add("escalation", status="failed", reason=handover.reason, priority=handover.priority, ticket="")

    def _give_up(self, turn: Turn, why: Rule) -> None:
        """The agent has no answer that we can send. So a person has to give one, unless somebody does that already."""
        if turn.taken:
            turn.already = turn.taken["ticket_id"]
        elif not turn.handover:
            self._hand_over(turn, Handover([why]))

    def _mark(self, turn: Turn, reason: str, follows: str = "") -> None:
        turn.handover = reason
        ticket = self.record.tickets[-1]
        ticket = self.record.tickets[-1] = replace(ticket, reason=reason, follows=follows or ticket.follows)
        self.record.escalated = True
        self.trace.add("escalation", status="ok", reason=reason, priority=ticket.priority, ticket=ticket.id)

    def _open_ticket(self, turn: Turn, reason: str, priority: str, follows: str = "", see_also: str = "") -> None:
        """Our code does this, and the model is not asked."""
        why = reason + f". Goes on from {follows}" * bool(follows) + f". See also {see_also}" * bool(see_also)
        text = summary(why, turn.topic, turn.before, self.person, self.record, self.earlier, self.looked_up, self.clock())
        self._call(turn, "create_ticket", {"summary": text, "priority": priority})
        if turn.ticket:
            log.info("%s: %s. Opened ticket %s (%s) by itself.", self._place(), reason, turn.ticket["ticket_id"], priority)
        else:
            log.error("%s: %s. But no ticket could be opened.", self._place(), reason)

    def _place(self) -> str:
        return f"{self.record.id}, message {len(self.record.messages)}"

    # --- from what the model wants to say to the reply ---

    def _check_answer(self, turn: Turn, draft: str) -> Reply:
        """The output check. Every reply is made here and nowhere else, so none of them can get past it."""
        if self.channel == "email":  # plain text, where stars do not make a word bold
            draft = draft.replace("**", "")
        verdict = self._judge(turn, draft) if draft else Verdict()
        if verdict.needs_ticket:
            turn.taken = None  # what somebody has already is something else
        if verdict.mistakes:
            log.warning("%s: stopped an answer that %s.", self._place(), " and ".join(verdict.mistakes))
            draft = ""
            self._give_up(turn, STOPPED)
        elif verdict.needs_ticket:
            priority = priority_of(draft)
            self._open_ticket(turn, PROMISED, priority)
            if not turn.ticket:
                draft = ""
                self._owe(Handover([Rule("", PROMISED, priority)]))
        if draft:
            added = missing(draft, turn.ticket) if turn.ticket else ""
            text = "\n\n".join(filter(None, [draft, added]))
            written = [*turn.last_words, *([{"type": "text", "text": added}] if added else [])]
        else:
            text = written = in_our_words(turn.ticket or turn.taken, self.record.tickets[-1].follows if turn.ticket else "")
            if any(turn.beside):
                turn.messages.append({"role": "user", "content": NOT_SENT})
        if written:  # the model has to go by what the customer has really read
            turn.messages.append({"role": "assistant", "content": written})
        if turn.ticket and not turn.told:
            turn.messages.append({"role": "user", "content": opened_afterwards(turn.ticket)})
        if turn.cache:
            self._keep_or_forget(turn, passed=bool(draft) and not turn.ticket)
        self.record.unanswered = self.record.unanswered or text == NO_TICKET
        self._save("agent", text)  # if this fails, the customer never reads it. So the model remembers it only after that
        self._remember(turn, turn.messages)
        if turn.refused:
            self._end_after_refusal()
        calls, self.calls = self.calls, []
        sources = named_in(text, self.articles)
        self.trace.add("message out", text=text, articles=[*titles(turn.hits)], sources=[*sources])
        return Reply(
            text=text,
            sources=sources,
            hits=turn.hits,
            calls=calls,
            news=turn.news,
            handover=turn.handover if turn.ticket else "",
            ticket=turn.ticket["ticket_id"] if turn.ticket else "",
            already="" if turn.handover or self.owed else turn.already,  # something new has come up after all
            stopped=verdict.mistakes,
            cache=turn.cache,
        )

    def _keep_or_forget(self, turn: Turn, passed: bool) -> None:
        """Only an answer that has passed the output check is kept, and only for as long as it passes."""
        if not passed:
            self.cache.forget("answer", same(turn.question))
            turn.cache = ""  # what the customer gets now is not for everybody
        elif turn.cache == "miss":
            self.cache.put(turn.made_with, "answer", same(turn.question), value=turn.for_all)

    def _judge(self, turn: Turn, draft: str) -> Verdict:
        """What nobody has checked does not get out."""
        try:
            verdict = check(draft, self._given(turn), self.llm)
        except RuntimeError as problem:
            if not turn.ticket and not isinstance(problem, Unfinished):
                raise  # no internet, say. The customer can send the message again
            verdict = Verdict([f"could not be checked: {problem}"])
        self.trace.add(
            "guardrail decision",
            check="output",
            decision="stop" if verdict.mistakes else "open a ticket" if verdict.needs_ticket else "clear",
            mistakes=verdict.mistakes,
            doubts=verdict.doubts,
            answer=draft,  # what the customer gets to read can be something else
        )
        return verdict

    def _given(self, turn: Turn) -> Given:
        tickets = [ticket for talk in (self.record, *self.earlier) for ticket in talk.tickets]
        return Given(
            articles={id: article_text(id, self.index) for id in self.articles | titles(turn.hits)},
            notes="\n\n".join([self.briefing, *turn.news]),
            said=[*turn.before, Message("customer", turn.question, self.clock())],
            outputs=[json.loads(call.output) for call in self.calls],
            tickets=tickets,
            ticket=turn.ticket["ticket_id"] if turn.ticket else "",
            taken=turn.taken["ticket_id"] if turn.taken else "",
            now=self.clock(),
        )

    def _keep_so_far(self, turn: Turn) -> None:
        self._remember(turn, [*turn.messages, {"role": "user", "content": NOTHING_ARRIVED}])
        self.memory.save(self.record)

    def _remember(self, turn: Turn, messages: list[dict]) -> None:
        self.messages, self.unread = [*messages], []
        self.articles |= titles(turn.hits)
        self.last_question = turn.topic
        self.unhappy = self.unhappy or turn.unhappy
        self.put_off = set() if turn.ticket else turn.put_off


def newest_answered(talks: list[Record], number: int) -> list[Record]:
    """The newest ones, until this many had an answer. If our app failed, the customer may have tried several times."""
    answered = [any(message.sender == "agent" for message in talk.messages) for talk in talks]
    return [talk for place, talk in enumerate(talks) if sum(answered[:place]) < number]
