"""The `supportorbit` command. Later steps add things to run here."""

import argparse

from supportorbit import __version__


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="supportorbit",
        description="A customer support agent for a made-up bookkeeping app.",
    )
    parser.add_argument("--version", action="version", version=f"supportorbit {__version__}")
    parser.parse_args(argv)
    parser.print_help()
    return 0
