"""Plays eval cases with the real app, and records everything that happens.

A message goes the same way as one from the chat page: `Desk.open` finds out who is writing, and `Conversation.reply` answers.
Each play has a memory, a cache and traces of its own, so it knows nothing of the others. The ticket system is the same for
all plays of a run, because each one is a program of its own and takes seconds to start. That does no harm: the agent can open
tickets, but it can never read one.

Some cases begin days ago. Then the clock of our app and the day of the tools are that far back. The oldest visits of all
cases go first, so that a later ticket always has a higher number.

Other cases replay a conversation of the made-up past. They are played as if that conversation were from today.

In some cases, the order lookup fails on purpose. They get a program with the tools of their own.
"""

import time
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from contextlib import ExitStack, closing, suppress
from datetime import UTC, date, datetime, timedelta
from pathlib import Path

from evals.schema import Case, Session
from supportorbit.cache import Cache
from supportorbit.desk import Desk
from supportorbit.history import made_up_past
from supportorbit.kb.index import Index
from supportorbit.llm import LLM, CallFailed, Message, Unfinished
from supportorbit.mcp_client import ToolBox, open_tools
from supportorbit.memory import Memory, Record
from supportorbit.spend import BudgetExceeded
from supportorbit.support_system import connect, today
from supportorbit.synthetic import load
from supportorbit.tools import UNAVAILABLE
from supportorbit.tracing import Traces

SERVER = ["-P", str(Path(__file__).with_name("server_days_ago.py"))]  # -P: our own folder must not hide a library from it


class Watched(LLM):
    """Hands every call on, and remembers if the model could not be reached.

    Our app gets along without it, so the customer may have a reply all the same. But it is not the one that the agent would have given.
    """

    def __init__(self, llm: LLM):
        super().__init__(spend=llm.spend)
        self.llm, self.outage = llm, None

    def create(self, **request) -> Message:
        try:
            return self.llm.create(**request)
        except (CallFailed, BudgetExceeded) as problem:
            self.outage = problem
            raise


def play_all(
    plays: list[tuple[Case, int]],  # each case as often as it is played, with the number of the time
    index: Index,
    llm: Callable[[Case], LLM],
    folder: Path,  # for the databases. Nobody needs them afterwards
    save: Callable[[dict], None],  # gets the record of each play as soon as it is over
    at_once: int = 4,
) -> None:
    system = folder / "system.db"
    records = [{"case": case.id, "time": number, "error": "", "crash": "", "visits": []} for case, number in plays]
    models = [Watched(llm(case)) for case, _ in plays]
    days = sorted({session.days_ago for case, _ in plays for session in case.sessions}, reverse=True)
    for days_ago in days:
        with ExitStack() as programs, ThreadPoolExecutor(at_once) as pool:
            ways = {case.lookup_fails for case, _ in plays if any(session.days_ago == days_ago for session in case.sessions)}
            tools = {way: programs.enter_context(open_tools(system, [*SERVER, str(days_ago), way or "works"])) for way in ways}

            def go_on(place: int) -> None:
                case, record = plays[place][0], records[place]
                if any(session.days_ago == days_ago for session in case.sessions):
                    # Every play has a hundred numbers for its conversations. By them, we know whose ticket it is.
                    desk = open_desk_on(days_ago, case.replays, index, models[place], tools[case.lookup_fails], folder / str(place), 100 * (place + 1))
                    play_one_day(case, record, days_ago, desk, system)
                if days_ago == days[-1]:
                    save(record)

            list(pool.map(go_on, range(len(plays))))  # the list makes sure that an error gets here


def open_desk_on(days_ago: int, replays: str | None, index: Index, llm: Watched, tools: ToolBox, folder: Path, last_number: int) -> Desk:
    """Our desk as it is on that day. What it remembers is in the folder, so it goes on where the visits before have ended."""
    memory = Memory(folder / "memory.db")
    for customer in load(today()).customers:
        memory.add_customer(customer)

    def move_past(day: date) -> None:
        memory.set_history(past_on(day, replays), last_number)

    def clock() -> datetime:
        return datetime.now(UTC) - timedelta(days=days_ago)

    app_db = folder / "app.db"
    return Desk(index, llm, tools, memory, Cache(app_db), Traces(app_db), clock, move_past)


def past_on(day: date, replays: str | None) -> list[Record]:
    """What our customers have written to us before that day.

    If one of these conversations is played again, only what happened before it. Otherwise, a first complaint would look like a
    repeated one. It is from today then, so everything before it comes closer by as many days, and "yesterday" is still the day before.
    """
    if not replays:
        return made_up_past(load(day))
    began = next(talk.started for talk in load(day).conversations if talk.id == replays)
    closer = day - began.date()
    return [one for one in made_up_past(load(day + closer)) if one.started < began + closer]


def play_one_day(case: Case, record: dict, days_ago: int, desk: Desk, system: Path) -> None:
    """All visits of this case on this day. If something goes wrong, the play is over, and the others go on.

    An `error` says nothing about the agent: the model or the tools could not be reached. A `crash` is a mistake in our own code.
    """
    for session in case.sessions:
        if session.days_ago == days_ago and not (record["error"] or record["crash"]):
            visit = {"channel": session.channel, "day": desk.clock().date().isoformat(), "turns": [], "afterwards": []}
            record["visits"].append(visit)
            try:
                hold(session, desk, visit, system, goes_on=session is not case.sessions[-1])
            except Exception as problem:
                record["crash"] = f"{type(problem).__name__}: {problem}"
            if isinstance(desk.llm.outage, BudgetExceeded):
                raise desk.llm.outage  # no other play would get any further
            calls = [event for turn in visit["turns"] for event in turn["events"] if event["kind"] == "tool call"]
            if case.lookup_fails:
                calls = [call for call in calls if call["tool"] != "lookup_order"]  # this is what the case is about
            if broken := [call["tool"] for call in calls if call["output"].get("crashed")]:
                record["crash"] = f"{broken[0]} broke down"
            elif problem := desk.llm.outage or without_tools(calls):
                record["error"], record["crash"] = str(problem), ""


def hold(session: Session, desk: Desk, visit: dict, system: Path, goes_on: bool) -> None:
    """One visit: every message gets its reply. Writes into `visit` what happens, so that it is there even if we do not get to the end."""
    person = desk.memory.who_is("chat", session.sender)
    visit["customer"] = person.name if person else session.sender
    talk = desk.open(session.channel, address_of(session), source="test")

    def new_events() -> list[dict]:
        seen = sum(len(turn["events"]) for turn in visit["turns"])
        return desk.traces.export(talk.trace.id)["events"][seen:] if talk.trace else []

    for message in session.turns:
        turn = {"said": message.say, "reply": "", "seconds": 0.0, "cache": "", "stopped": [], "tickets": [], "events": []}
        visit["turns"].append(turn)
        started = time.perf_counter()
        try:
            reply = talk.reply(message.say)
            turn |= {"reply": reply.text, "cache": reply.cache, "stopped": reply.stopped}
        finally:
            turn |= {"seconds": round(time.perf_counter() - started, 1), "events": new_events()}
        known = sum(len(earlier["tickets"]) for earlier in visit["turns"])
        turn["tickets"] = tickets_of(talk.record.id, system)[known:]
    visit |= {"conversation": talk.record.id, "trace": talk.trace.id, "briefing": talk.briefing}
    saved = next(one for one in desk.memory.conversations(talk.customer_id, "test") if one.id == talk.record.id)
    visit["escalated"] = saved.escalated
    if goes_on:  # the note at the end costs a little, and after the last visit nobody reads it
        try:
            with suppress(Unfinished):  # the chat page does without the note as well, if the model does not finish it
                talk.end()
        finally:
            visit["afterwards"] = new_events()


def address_of(session: Session) -> str:
    """The cases name everybody by their login. Somebody we do not know writes from the address that stands there."""
    emails = {customer.login: customer.email for customer in load(today()).customers}
    return emails.get(session.sender, session.sender) if session.channel == "email" else session.sender


def tickets_of(conversation: str, system: Path) -> list[dict]:
    """What the ticket system really holds, whatever the agent says about it."""
    with closing(connect(system)) as db:
        rows = db.execute("SELECT * FROM tickets WHERE conversation = ? ORDER BY number", (conversation,)).fetchall()
    return [{"id": f"T-{row['number']}", **row} for row in rows]


def without_tools(calls: list[dict]) -> str:
    """Says so if the program with the tools did not answer. The agent can only be sorry about it then. Otherwise empty."""
    return next((f"{call['tool']}: {call['output']['message']}" for call in calls if call["output"] == UNAVAILABLE), "")
