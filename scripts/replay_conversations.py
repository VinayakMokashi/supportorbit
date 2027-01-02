"""Our made-up customers write their old messages once more, and the agent answers them anew. Then the tab "Support lead" has real runs to show.

    uv run python -m scripts.replay_conversations

All conversations of data/synthetic/conversations.json go the same way as those from the chat page: `Desk.open` finds out who is
writing, and `Conversation.reply` answers. They end up in the same files as well, marked as `replay`. So they do not mix with the
live ones: the agent never gets to see a replay in another conversation, and no replay ends a live conversation.

An old conversation is played as if it were from today, and the agent knows only what had happened before it. Otherwise, a first
complaint would look like a repeated one.

Each run adds all of them once more. Start only one at a time: two of them would end each other's conversations. And if a run breaks
off, because the internet is gone for example, what it has played so far stays there, and a conversation that was cut off counts as
open.

Calls the real model. All of it costs about three cents and takes about a minute.
"""

import sqlite3
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from copy import copy
from dataclasses import replace
from itertools import groupby
from pathlib import Path

from evals.play import past_on
from supportorbit.agent import ConversationOver
from supportorbit.config import show_log
from supportorbit.desk import Desk, open_desk
from supportorbit.kb.index import IndexNotReady
from supportorbit.memory import Memory
from supportorbit.spend import SpendLog
from supportorbit.synthetic import Conversation, load

AT_ONCE = 4  # customers who write at the same time


def replay_all(desk: Desk, folder: Path) -> dict[str, str]:
    """Plays every conversation. Returns the new number of each one. `folder` is for what nobody needs afterwards."""
    talks = sorted(load(desk.clock().date()).conversations, key=lambda talk: (talk.customer, talk.started))
    by_customer = [list(theirs) for _, theirs in groupby(talks, key=lambda talk: talk.customer)]

    def one_after_the_other(theirs: list[Conversation]) -> list[tuple[str, str]]:
        """A new conversation ends the one that the same customer had before."""
        return [(talk.id, replay(talk, desk, folder)) for talk in theirs]

    with ThreadPoolExecutor(AT_ONCE) as pool:
        return dict(sorted(pair for pairs in pool.map(one_after_the_other, by_customer) for pair in pairs))


def replay(old: Conversation, desk: Desk, folder: Path) -> str:
    """One conversation, with the same words of the customer. Returns its new number."""
    [customer] = [customer for customer in load(desk.clock().date()).customers if customer.id == old.customer]
    talk = with_its_past(old, desk, folder).open(old.channel, customer.login if old.channel == "chat" else customer.email, source="replay")
    for message in old.messages:
        if message.sender == "customer":
            talk.reply(message.text)
    talk.end()
    return talk.record.id


def with_its_past(old: Conversation, desk: Desk, folder: Path) -> Desk:
    """The same desk, which saves everything in the same files. But whoever asks what was before gets to hear of nothing that came later."""
    past = Memory(folder / f"{old.id}.db")
    past.set_history(past_on(desk.clock().date(), old.id), last_number=0)
    memory = copy(desk.memory)
    memory.conversations = past.conversations
    return replace(desk, memory=memory)


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    show_log()
    spend = SpendLog()
    before = spend.total()
    try:
        with open_desk() as desk, tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder:
            numbers = replay_all(desk, Path(folder))
            outcomes = {talk.id: talk for talk in desk.memory.outcomes("replay", desk.clock())}
    except (ConversationOver, IndexNotReady, RuntimeError, sqlite3.Error) as problem:
        sys.exit(str(problem))
    for old, new in numbers.items():
        tickets = [f"{ticket.id} ({ticket.reason or 'the agent stays in charge'})" for ticket in outcomes[new].tickets]
        print(f"{old} once more, as {new}: {outcomes[new].result}. Tickets: {', '.join(tickets) or 'none'}")
    print(f'\nCost: ${spend.total() - before:.3f}. Now start the app, open "Support lead" and choose "Replays".')


if __name__ == "__main__":
    main()
