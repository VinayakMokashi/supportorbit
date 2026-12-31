"""Hold a conversation with the agent and show everything it does.

    uv run python scripts/talk.py tom "What's the status of my order #48213?" "Thanks! My clients get every invoice twice."

The first word is the login of one of the made-up customers. Everything after it is what they write,
one message after the other. Calls the real model, so an answer costs about a tenth of a cent.
"""

import argparse
import sys

from supportorbit.agent import Conversation, Reply
from supportorbit.kb.answer import UnusableMessage
from supportorbit.kb.index import IndexNotReady, open_index
from supportorbit.llm import LLM
from supportorbit.mcp_client import open_tools
from supportorbit.support_system import today
from supportorbit.synthetic import load


def as_text(reply: Reply) -> str:
    """What happened, in the same order: the tools first, then the answer."""
    lines = [f"  tool    {call.name} {call.input}\n  answer  {call.output}\n" for call in reply.calls]
    lines += [reply.text, f"\nSources: {', '.join(reply.sources) or 'none'}"]
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> None:
    logins = {customer.login: customer for customer in load(today()).customers}
    parser = argparse.ArgumentParser(description="Hold a conversation with the agent and show everything it does.")
    parser.add_argument("customer", choices=logins, help="who is writing")
    parser.add_argument("messages", nargs="+", help="what they write")
    args = parser.parse_args(argv)
    sys.stdout.reconfigure(encoding="utf-8")
    customer = logins[args.customer]
    try:
        with open_tools() as tools:
            chat = Conversation(customer.id, open_index(), LLM(), tools, today())
            for message in args.messages:
                print(f"{customer.name}: {message}\n")
                print(f"{as_text(chat.reply(message))}\n\n---\n")
    except (IndexNotReady, UnusableMessage, RuntimeError) as problem:
        sys.exit(str(problem))


if __name__ == "__main__":
    main()
