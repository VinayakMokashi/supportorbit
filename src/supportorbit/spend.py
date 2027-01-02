"""What model calls cost, and whether we can afford another one.

Finished steps are booked in `docs/spend-ledger.csv`, which is in git. Calls made since then
sit in `var/spend/`, one file per running program, so two programs never write to the same
file. The total is both together.
"""

import csv
import json
import threading
import warnings
from dataclasses import asdict, dataclass
from datetime import UTC, datetime
from pathlib import Path
from uuid import uuid4

from supportorbit.config import ROOT, SPEND_DIR, STOP_AT, WARN_AT

LEDGER = ROOT / "docs" / "spend-ledger.csv"


@dataclass(frozen=True)
class Price:
    """US dollars per million tokens."""

    fresh_input: float
    output: float
    cache_read: float
    cache_write: float  # entries that live for five minutes, the only kind we use


# https://platform.claude.com/docs/en/about-claude/pricing, read on 2026-12-30.
# Haiku costs more when the whole prompt, cached parts included, is over 100,000 tokens.
LONG_PROMPT = 100_000
PRICES = {
    "claude-haiku-5-5": (Price(0.10, 0.50, 0.01, 0.125), Price(0.50, 2.50, 0.05, 0.625)),
    "claude-sonnet-5-6": (Price(2.00, 10.00, 0.10, 2.50), Price(2.00, 10.00, 0.10, 2.50)),
}


@dataclass(frozen=True)
class Tokens:
    fresh_input: int = 0
    output: int = 0
    cache_read: int = 0
    cache_write: int = 0

    @classmethod
    def from_usage(cls, usage) -> "Tokens":
        """Take the counts from the API's own answer. We never estimate."""
        return cls(
            fresh_input=usage.input_tokens,
            output=usage.output_tokens,
            cache_read=usage.cache_read_input_tokens or 0,
            cache_write=usage.cache_creation_input_tokens or 0,
        )


def prices_of(model: str) -> tuple[Price, Price]:
    """The normal price, and the price for a long prompt."""
    if model not in PRICES:
        raise ValueError(f"No price is known for {model}. Add it to PRICES before using it.")
    return PRICES[model]


def cost_of(model: str, tokens: Tokens, in_batch: bool = False) -> float:
    """Whoever hands in many calls at once (`LLM.hand_in`) pays half."""
    prompt = tokens.fresh_input + tokens.cache_read + tokens.cache_write
    price = prices_of(model)[prompt > LONG_PROMPT]
    counts, dollars = asdict(tokens), asdict(price)
    return sum(counts[kind] * dollars[kind] for kind in counts) / (2_000_000 if in_batch else 1_000_000)


class BudgetExceeded(RuntimeError):
    """The project has spent what it may spend. Ask Vinayak before going on."""


def read_calls(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text("utf-8").splitlines()]


class SpendLog:
    def __init__(self, folder: Path | None = None, ledger: Path = LEDGER):
        """Only tests name a folder."""
        self.folder = folder or SPEND_DIR
        self.ledger = ledger
        self._file = self.folder / f"{datetime.now(UTC):%Y%m%dT%H%M%S}-{uuid4().hex[:8]}.jsonl"
        self._lock = threading.Lock()

    def unbooked(self) -> list[dict]:
        """Every call made since the ledger was last updated."""
        return [call for path in sorted(self.folder.glob("*.jsonl")) for call in read_calls(path)]

    def booked(self) -> float:
        with self.ledger.open(encoding="utf-8", newline="") as file:
            return sum(float(row["cost_usd"]) for row in csv.DictReader(file))

    def total(self) -> float:
        return self.booked() + sum(call["cost_usd"] for call in self.unbooked())

    def check(self, model: str, expected: float = 0.0) -> None:
        """Call this before spending. Stops a call that we could not count or cannot afford.

        `expected` is only for many calls at once. One alone costs less than what is left between the limit and the $11.50.
        """
        prices_of(model)
        total = self.total()
        if total + expected >= STOP_AT:
            more = f", this would cost about ${expected:.2f} more" if expected else ""
            raise BudgetExceeded(f"${total:.2f} spent{more}, and the limit is ${STOP_AT:.2f}. No more model calls.")
        if total >= WARN_AT:
            warnings.warn(f"${total:.2f} of the ${STOP_AT:.2f} budget is spent.", stacklevel=2)

    def record(self, *, purpose: str, model: str, tokens: Tokens, milliseconds: int, in_batch: bool = False) -> float:
        """Write one call to the log and return what it cost."""
        cost = cost_of(model, tokens, in_batch)
        line = {
            "time": datetime.now(UTC).isoformat(timespec="seconds"),
            "purpose": purpose,
            "model": model,
            **asdict(tokens),
            "milliseconds": milliseconds,
            "cost_usd": cost,
        }
        with self._lock:
            self.folder.mkdir(parents=True, exist_ok=True)
            with self._file.open("a", encoding="utf-8") as file:
                file.write(json.dumps(line) + "\n")
        return cost
