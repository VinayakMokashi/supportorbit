"""Sends the six sample queries to the agent, and writes down what happens.

    uv run python -m scripts.run_sample_queries var/sample_queries.md

Each message goes the same way as one from the chat page: `Desk.open` finds out who is writing, and `Conversation.reply`
answers. The words and the senders stand in the eval cases E01 to E06. Every query has a memory, a ticket system and a
cache of its own, so none of them knows about the others.

The fourth query is an email about a chat from yesterday. So this chat takes place first, while the clock of our app is
a day behind. Tom's words in it come from the made-up data.

The file has all that a reader needs to judge an answer: what the agent knew, every tool call, what our app told it on top,
what the customer reads, and what our checks decided. Our instructions, the text of the articles and the thoughts of the
model are not in there.

Calls the real model. All of it costs less than two cents and takes about a minute and a half.
"""

import argparse
import sys
import tempfile
from collections.abc import Iterator
from dataclasses import replace
from datetime import date, timedelta
from pathlib import Path

from evals.schema import Case, load_cases
from supportorbit.agent import Reply
from supportorbit.config import AGENT_MODEL, show_log
from supportorbit.desk import Desk, open_desk
from supportorbit.history import made_up_past
from supportorbit.kb.answer import titles
from supportorbit.kb.index import IndexNotReady
from supportorbit.memory import Channel
from supportorbit.prompts import in_words
from supportorbit.spend import SpendLog
from supportorbit.support_system import today
from supportorbit.synthetic import load

CHAT = "V-10"  # the chat of yesterday, in the made-up data


def play(case: Case, desk: Desk) -> Iterator[str]:
    """One query from the beginning to the end, piece by piece."""
    [session] = case.sessions
    [turn] = session.turns
    company = load(desk.clock().date())
    [customer] = [customer for customer in company.customers if customer.login == session.sender]
    yield f'## {case.sample_query}. "{turn.say}"'
    if session.channel == "email":
        [chat] = [talk for talk in company.conversations if talk.id == CHAT]
        desk = without_chat(desk)
        yield from visit(a_day_behind(desk), "chat", customer.login, [message.text for message in chat.messages if message.sender == "customer"])
    yield from visit(desk, session.channel, customer.login if session.channel == "chat" else customer.email, [turn.say])


def without_chat(desk: Desk) -> Desk:
    """The made-up past has that chat already, with a note that we wrote by hand. Here, the agent has to remember it by itself."""

    def move_past(day: date) -> None:
        company = load(day)
        desk.memory.set_history([talk for talk in made_up_past(company) if talk.id != CHAT], len(company.conversations))

    return replace(desk, move_past=move_past)


def a_day_behind(desk: Desk) -> Desk:
    """Only the ticket system does not go along. It is a program of its own, and nothing that we show here has its date."""
    return replace(desk, clock=lambda: desk.clock() - timedelta(days=1))


def visit(desk: Desk, channel: Channel, address: str, messages: list[str]) -> Iterator[str]:
    """One conversation, with the note at the end that the next one gets to read."""
    talk = desk.open(channel, address)
    for message in messages:
        begins = talk.record is None
        reply = talk.reply(message)
        if begins:
            _, _, notes = talk.briefing.partition("\n\n")  # before them stands who is writing, and how to read the notes
            yield f"### {talk.person.name} writes {'in the chat' if channel == 'chat' else 'an email'} on {in_words(talk.begun.date())}"
            yield f"What the agent knows from before:\n\n{code(notes or 'Nothing.')}"
        yield f"The customer writes:\n\n{quoted(message)}"
        yield from what_happened(reply)
    talk.end()


def what_happened(reply: Reply) -> Iterator[str]:
    for call in reply.calls:
        yield f"`{call.name}` was called with:\n\n{code(*(f'{name}: {value}' for name, value in call.input.items()))}"
        yield f"It {'failed' if call.failed else 'returned'}:\n\n{code(call.output)}"
    if reply.news:
        yield f"Our app told the agent:\n\n{code(*reply.news)}"
    yield f"The customer reads:\n\n{quoted(reply.text)}"
    facts = {
        "Articles that the agent was given": ", ".join(titles(reply.hits)) or "none",
        "Articles that the answer names": ", ".join(reply.sources) or "none",
        "The same answer for everybody who asks this": {"miss": "yes, and it is new", "hit": "yes, out of the cache", "": "no"}[reply.cache],
        "A person takes over": reply.handover or "no",
        "Ticket": reply.ticket or "none",
        "Stopped by the output check": ", ".join(reply.stopped) or "nothing",
    }
    yield "\n".join(f"- {name}: {fact}" for name, fact in facts.items())


def code(*lines: str) -> str:
    return "\n".join(["```", *lines, "```"])


def quoted(text: str) -> str:
    return "\n".join(f"> {line}".rstrip() for line in text.splitlines())


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("file", type=Path, help="where to write it down. Every run gets a file of its own")
    file = parser.parse_args(argv).file
    if file.exists():
        parser.error(f"{file} is there already, and a new run must not write over an old one.")
    show_log()
    spend = SpendLog()
    before = spend.total()
    file.parent.mkdir(parents=True, exist_ok=True)

    def write(part: str) -> None:  # right away, because the next query can fail
        print(f"\n{part}")
        with file.open("a", encoding="utf-8", newline="\n") as opened:
            print(f"\n{part}", file=opened)

    file.write_text("# The six sample queries\n", encoding="utf-8", newline="\n")
    write(f"Sent on {in_words(today())} (UTC) by `scripts/run_sample_queries.py`, to the real model (`{AGENT_MODEL}`). Everybody in here is made up.")
    try:
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder:
            for case in load_cases():
                if case.sample_query:
                    with open_desk(None, *(Path(folder) / f"{case.id}-{name}.db" for name in ("system", "memory", "cache"))) as desk:
                        for part in play(case, desk):
                            write(part)
    except (IndexNotReady, RuntimeError) as problem:
        sys.exit(str(problem))
    print(f"\nEverything is in {file}. Cost: ${spend.total() - before:.3f}")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
