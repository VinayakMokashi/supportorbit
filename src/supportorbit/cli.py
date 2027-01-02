"""The `supportorbit` command. Later steps add things to run here."""

import argparse
import json
import sqlite3
import sys

from supportorbit import __version__

NOBODY = "command.line@example.com"  # not on any account, so the agent gives general answers only

# The search libraries take seconds to load, so each command imports what it needs by itself.


def ingest(_) -> None:
    from supportorbit.config import INDEX_DIR, ROOT
    from supportorbit.kb.index import build_index

    try:
        built = build_index()
    except PermissionError as problem:  # Windows does not delete what another program has open
        sys.exit(f"Another program is using {problem.filename}. Close it, then run this again.")
    print(f"Articles read      {built.articles}")
    print(f"Chunks made        {built.chunks}")
    print(f"Embeddings stored  {built.embeddings}, made with {built.embedding_model}")
    print(f"KB version         {built.kb_version}")
    print(f"Saved in           {INDEX_DIR.relative_to(ROOT).as_posix()}")


def ask(args) -> None:
    from supportorbit.config import show_log
    from supportorbit.desk import open_desk
    from supportorbit.kb.answer import UnusableMessage
    from supportorbit.kb.index import IndexNotReady

    show_log()
    try:
        with open_desk() as desk:
            reply = desk.open("email", NOBODY, source="test").reply(args.question)
    except (UnusableMessage, IndexNotReady, RuntimeError) as problem:  # no question, index, API key, internet or budget
        sys.exit(str(problem))
    sys.stdout.reconfigure(errors="replace")  # some Windows consoles cannot show every character
    sources = [f"{id}  {title}" for id, title in reply.sources.items()]
    print(reply.text, "", "Sources:", *(sources or ["none"]), sep="\n")


def trace(args) -> None:
    from supportorbit.config import APP_DB, ROOT, TRACE_DIR
    from supportorbit.tracing import Traces

    traces = Traces(APP_DB)
    try:
        found = traces.find(args.conversation)
        if not found:
            sys.exit(f"There is no trace of {args.conversation}. Our log shows the number of each conversation.")
        if len(found) > 1:  # somebody has moved the memory away, and the numbers began again
            sys.exit(f"Several conversations had this number. Choose one of them: {', '.join(found)}")
        whole = traces.export(found[0])
        file = TRACE_DIR / f"{whole['trace']}.json"
        TRACE_DIR.mkdir(parents=True, exist_ok=True)
        file.write_text(json.dumps(whole, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    except sqlite3.Error as problem:
        sys.exit(f"{APP_DB.name} cannot be read. {problem}")
    except OSError as problem:  # another program has the file open, say
        sys.exit(f"The trace cannot be saved. {problem}")
    print(f"{len(whole['events'])} events, saved in {file.relative_to(ROOT).as_posix()}")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="supportorbit",
        description="A customer support agent for a made-up bookkeeping app.",
    )
    parser.add_argument("--version", action="version", version=f"supportorbit {__version__}")
    commands = parser.add_subparsers(title="commands", metavar="COMMAND")
    commands.add_parser("ingest", help="make the help articles searchable").set_defaults(run=ingest)
    asking = commands.add_parser("ask", help="ask the agent one general question")
    asking.add_argument("question")
    asking.set_defaults(run=ask)
    tracing = commands.add_parser("trace", help="save everything that happened in one conversation as JSON")
    tracing.add_argument("conversation", help="its number, such as V-12")
    tracing.set_defaults(run=trace)
    args = parser.parse_args(argv)
    if "run" in args:
        args.run(args)
    else:
        parser.print_help()
    return 0
