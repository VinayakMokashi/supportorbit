"""The `supportorbit` command. Later steps add things to run here."""

import argparse
import sys

from supportorbit import __version__

# The search libraries take seconds to load, so each command imports what it needs by itself.


def ingest() -> None:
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


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="supportorbit",
        description="A customer support agent for a made-up bookkeeping app.",
    )
    parser.add_argument("--version", action="version", version=f"supportorbit {__version__}")
    commands = parser.add_subparsers(title="commands", metavar="COMMAND")
    commands.add_parser("ingest", help="make the help articles searchable").set_defaults(run=ingest)
    args = parser.parse_args(argv)
    if "run" in args:
        args.run()
    else:
        parser.print_help()
    return 0
