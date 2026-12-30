"""Move the calls made during a step from the local log into the ledger that is in git.

    uv run python scripts/book_spend.py 3

Adds one ledger line per purpose and model, then puts the local files aside. Run it once,
at the end of a step.
"""

import argparse
import csv
from collections import defaultdict
from datetime import date

from supportorbit.config import var_dir
from supportorbit.spend import LEDGER, SpendLog

COUNTS = ("fresh_input", "cache_read", "cache_write", "output")


def book(step: str, log: SpendLog) -> float:
    """Returns the new running total."""
    groups = defaultdict(lambda: defaultdict(float))
    for call in log.unbooked():
        group = groups[call["purpose"], call["model"]]
        group["calls"] += 1
        group["cost_usd"] += call["cost_usd"]
        for count in COUNTS:
            group[count] += call[count]
    total = log.total() - sum(group["cost_usd"] for group in groups.values())
    with log.ledger.open("a", encoding="utf-8", newline="") as file:
        writer = csv.writer(file, lineterminator="\n")
        for (purpose, model), group in groups.items():
            total += group["cost_usd"]
            tokens_in = group["fresh_input"] + group["cache_read"] + group["cache_write"]
            what = f"{purpose} ({group['calls']:.0f} calls)"
            row = [date.today(), step, what, model, f"{tokens_in:.0f}", f"{group['output']:.0f}"]
            writer.writerow([*row, f"{group['cost_usd']:.6f}", f"{total:.6f}"])
    done = log.folder / "booked"
    done.mkdir(parents=True, exist_ok=True)
    for path in log.folder.glob("*.jsonl"):
        path.replace(done / path.name)
    return total


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("step", help='the step number, such as 3 or 2A')
    total = book(parser.parse_args().step, SpendLog(var_dir() / "spend"))
    print(f"Booked in {LEDGER.name}. Running total: ${total:.4f}")
