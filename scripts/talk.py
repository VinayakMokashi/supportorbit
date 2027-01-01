"""Hold a conversation with the agent and show everything it does.

    uv run python scripts/talk.py tom "What's the status of my order #48213?" "Thanks! My clients get every invoice twice."
    uv run python scripts/talk.py tom.reyes@example.com "Any news about the invoices?"

The first word says who is writing: the login of one of the made-up customers for a chat, or any
email address for an email. Everything after it is what they write, one message after the other.
The agent remembers the conversation, so the next command can go on from there. Calls the real
model, so an answer costs about a tenth of a cent.
"""

import argparse
import sqlite3
import sys

from supportorbit.agent import ConversationOver, Reply
from supportorbit.config import show_log
from supportorbit.desk import BadAddress, open_desk
from supportorbit.kb.answer import UnusableMessage
from supportorbit.kb.index import IndexNotReady


def as_text(reply: Reply) -> str:
    """First every tool call with its result, then the whole reply."""
    lines = [f"  tool    {call.name} {call.input}\n  answer  {call.output}\n" for call in reply.calls]
    lines += [reply.text, f"\nSources: {', '.join(reply.sources) or 'none'}"]
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="Hold a conversation with the agent and show everything it does.")
    parser.add_argument("sender", help="a login such as tom for a chat, or an email address")
    parser.add_argument("messages", nargs="+", help="what they write")
    args = parser.parse_args(argv)
    sys.stdout.reconfigure(encoding="utf-8")
    show_log()
    channel = "email" if "@" in args.sender else "chat"
    try:
        with open_desk() as desk:
            talk = desk.open(channel, args.sender)
            for message in args.messages:
                print(f"--- {args.sender}, by {channel}:\n\n{message}\n")
                begins = talk.record is None
                reply = talk.reply(message)
                if begins:
                    print(f"--- What the agent knows at the beginning of {talk.record.id}:\n\n{talk.briefing}\n")
                print(f"--- The agent:\n\n{as_text(reply)}\n")
            talk.end()
            note = talk.record
            print(f"--- The note for the next time:\n\nissue: {note.issue}\ntried: {note.tried}\nsummary: {note.summary}")
    except (BadAddress, ConversationOver, IndexNotReady, UnusableMessage, RuntimeError, sqlite3.Error) as problem:
        sys.exit(str(problem))


if __name__ == "__main__":
    main()
