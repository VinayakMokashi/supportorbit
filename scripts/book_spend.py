"""Move the calls made during a step from the local log into the ledger that is in git.

    uv run python scripts/book_spend.py 3

Adds one ledger line per purpose and model, then puts the local files aside. Run it once,
at the end of a step.
"""

import argparse
import csv
from collections import defaultdict
from datetime import date

from supportorbit.spend import LEDGER, SpendLog, read_calls

COUNTS = ("fresh_input", "cache_read", "cache_write", "output")


def put_aside(log: SpendLog) -> list[dict]:
    """Move the local files away, and return the calls in them.

    A program that is still running simply starts a new file, and a file that is in use stays
    for the next booking. Either way, no call is lost or counted twice.
    """
    done = log.folder / "booked"
    done.mkdir(parents=True, exist_ok=True)
    calls = []
    for path in sorted(log.folder.glob("*.jsonl")):
        try:
            calls += read_calls(path.replace(done / path.name))
        except PermissionError:
            print(f"{path.name} is in use. Its calls stay in the local log for now.")
    return calls


def book(step: str, log: SpendLog) -> float:
    """Returns the new running total of the ledger."""
    total = log.booked()
    ends_well = log.ledger.read_text("utf-8").endswith("\n")
    with log.ledger.open("a", encoding="utf-8", newline="") as file:
        # Everything that can go wrong should go wrong before the first file moves: a missing
        # ledger, a ledger that is open in Excel, or a damaged line in a local file.
        log.unbooked()
        groups = defaultdict(lambda: defaultdict(float))
        for call in put_aside(log):
            group = groups[call["purpose"], call["model"]]
            group["calls"] += 1
            group["cost_usd"] += call["cost_usd"]
            for count in COUNTS:
                group[count] += call[count]
        if not ends_well:  # a line added by hand can miss its line end
            file.write("\n")
        writer = csv.writer(file, lineterminator="\n")
        for (purpose, model), group in groups.items():
            total += group["cost_usd"]
            tokens_in = group["fresh_input"] + group["cache_read"] + group["cache_write"]
            what = f"{purpose} ({group['calls']:.0f} calls)"
            row = [date.today(), step, what, model, f"{tokens_in:.0f}", f"{group['output']:.0f}"]
            writer.writerow([*row, f"{group['cost_usd']:.6f}", f"{total:.6f}"])
    return total


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("step", help="the step number, such as 3 or 2A")
    total = book(parser.parse_args().step, SpendLog())
    print(f"Booked in {LEDGER.name}. Running total: ${total:.4f}")
