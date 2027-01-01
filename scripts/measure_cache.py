"""How much faster is an answer out of the cache? And how often is there one?

    uv run python scripts/measure_cache.py var/cache_times          asks the real model: about three cents and three minutes
    uv run python scripts/measure_cache.py var/cache_times --page   only writes the page again, which is free

It writes three files into that folder: runs.csv and replay.csv with every single result, and results.md, a page about them.
Every number on the page comes from the two CSV files.
"""

import argparse
import csv
import sys
import tempfile
import time
from collections import Counter
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from dataclasses import dataclass, field, replace
from datetime import UTC, datetime
from pathlib import Path
from statistics import median
from unittest.mock import patch

from supportorbit.agent import Conversation, Reply
from supportorbit.cache import Cache, same
from supportorbit.desk import Desk, open_desk
from supportorbit.history import made_up_past
from supportorbit.kb import index as searching
from supportorbit.llm import LLM
from supportorbit.memory import Memory
from supportorbit.synthetic import load

QUESTIONS = (
    "How do I export my data to CSV?",
    "What is your refund policy?",
    "Is the yearly plan cheaper?",
    "Can I use the app with two companies?",
    "When do the payment reminders go out?",
    "Does the receipt scanner work with every plan?",
    "What's the difference between Plus and Team?",
    "How many invoices can I send with the Starter plan?",
    "hi! how do i connect my bank? thx",
    "Wie kann ich meine Daten als CSV exportieren?",
)
ASKED_BEFORE = ("V-02", "V-07", "V-08", "V-09")  # the old conversations with nothing but general questions, and a thank-you at the end

PARTS = {  # what happens on the way to an answer, and how the page calls it
    "input_check": "Input check, by the model",
    "embedding": "Turning the question into numbers (embedding)",
    "search": "Comparing them with the articles (search)",
    "answer": "Writing the answer, by the model",
    "output_check": "Output check, by the model",
    "cache": "Reading and writing the cache",
    "other": "Everything else",
    "total": "**All of it**",
}
CALLS = {"input check": "input_check", "general answer": "answer", "answer": "answer", "output check": "output_check"}


@dataclass
class Watch:
    seconds: Counter = field(default_factory=Counter)  # how long each part has taken
    searches: list[bool] = field(default_factory=list)  # for each search, whether the cache had it


@contextmanager
def watching() -> Iterator[Watch]:
    """Looks at our app from the outside while it works, so that the app itself does not need a clock."""
    watch, look_up = Watch(), Cache.get

    def timed(function: Callable, part: str = "") -> Callable:
        def with_clock(*args, **options):
            started = time.perf_counter()
            try:
                return function(*args, **options)
            finally:
                watch.seconds[part or CALLS[options["purpose"]]] += time.perf_counter() - started

        return with_clock

    def get(cache: Cache, made_with: str, kind: str, *question: str | int):
        found = look_up(cache, made_with, kind, *question)
        if kind == "search":
            watch.searches.append(found is not None)
        return found

    with (
        patch.object(LLM, "create", timed(LLM.create)),
        patch.object(searching, "embed", timed(searching.embed, "embedding")),
        patch.object(searching.Index, "search", timed(searching.Index.search, "search")),
        patch.object(Cache, "_run", timed(Cache._run, "cache")),
        patch.object(Cache, "get", get),
    ):
        yield watch


def timed_reply(talk: Conversation, question: str) -> tuple[Reply, dict[str, float], list[bool]]:
    """The reply, the milliseconds of each part, and which searches the cache could save."""
    with watching() as watch:
        started = time.perf_counter()
        reply = talk.reply(question)
        total = time.perf_counter() - started
    seconds = watch.seconds
    seconds["search"] -= seconds["embedding"]  # a search begins with the embedding
    seconds["other"] = total - seconds.total()
    seconds["total"] = total
    return reply, {f"{part}_ms": round(1000 * seconds[part], 1) for part in PARTS}, watch.searches


def measure(desk: Desk, folder: Path, rounds: int) -> Iterator[dict]:
    """Asks each question twice, and somebody else asks each time. Every round begins with an empty cache."""
    number = 0
    for turn in range(1, rounds + 1):
        fresh = replace(desk, cache=Cache(folder / f"round{turn}.db"))
        for question in QUESTIONS:
            for asked in ("first", "again"):
                number += 1
                talk = fresh.open("email", f"reader{number}@example.com", source="test")
                started = datetime.now(UTC)
                reply, times, _ = timed_reply(talk, question)
                yield {"started": f"{started:%Y-%m-%d %H:%M:%S}", "round": turn, "question": question, "asked": asked, "cache": reply.cache or "none", **times}


def ask_again(desk: Desk, folder: Path) -> Iterator[dict]:
    """Our made-up customers ask their old general questions again, all on one day. Nobody has a past that came later."""
    now = desk.clock()
    company, cache = load(now.date()), Cache(folder / "replay.db")
    for old in company.conversations:
        if old.id not in ASKED_BEFORE:
            continue
        memory = Memory(folder / f"{old.id}.db")
        for customer in company.customers:
            memory.add_customer(customer)
        memory.set_history([record for record in made_up_past(company) if record.started < old.started], last_number=len(company.conversations))
        login = next(customer.login for customer in company.customers if customer.id == old.customer)
        talk = replace(desk, memory=memory, cache=cache, move_past=lambda today: None).open("chat", login, source="test")
        *questions, _ = [message.text for message in old.messages if message.sender == "customer"]
        for question in questions:
            reply, _, searches = timed_reply(talk, question)
            yield {
                "conversation": old.id,
                "days_ago": (now.date() - old.started.date()).days,
                "question": question,
                "answer": reply.cache or "none",
                "searches": len(searches),
                "searches_saved": sum(searches),
            }


def shown(milliseconds: float) -> str:
    return f"{milliseconds / 1000:.1f} s" if milliseconds >= 100 else f"{milliseconds:.{0 if milliseconds >= 10 else 1}f} ms"


def times(runs: list[dict], part: str = "total") -> list[float]:
    return [float(run[f"{part}_ms"]) for run in runs]


def spread(milliseconds: list[float]) -> str:
    """The median, the fastest and the slowest."""
    return f"{shown(median(milliseconds))} ({shown(min(milliseconds))} to {shown(max(milliseconds))})" if any(milliseconds) else "-"


def page(runs: list[dict], replayed: list[dict]) -> str:
    cold, warm = ([run for run in runs if run["cache"] == found] for found in ("miss", "hit"))
    headline = "**There is nothing to compare, because no answer came out of the cache.**"
    if cold and warm:
        before, after = median(times(cold)), median(times(warm))
        headline = f"**Without the cache, an answer takes {shown(before)}. With the cache, it takes {shown(after)}. That is {shown(before - after)} less, or {1 - after / before:.0%}.** (All numbers are rounded only after the last calculation.)"
    again = [run for run in runs if run["asked"] == "again"]
    hits = [row for row in replayed if row["answer"] == "hit"]
    came = [(same(row["question"]), row["days_ago"], row["answer"] != "none") for row in replayed]
    on_the_same_day = [row for place, row in enumerate(replayed) if row in hits and came[place] in came[:place]]
    lines = [
        "# Step 21: how much faster is the cache?",
        "",
        f"Measured on {runs[0]['started'][:10]} (UTC) with the real model, on a laptop, one question after the other. Every number on this page comes from "
        "[runs.csv](runs.csv) or [replay.csv](replay.csv), where every single result stands. `scripts/measure_cache.py` has written all three files.",
        "",
        "## Without and with the cache",
        "",
        f"The script asks {len({run['question'] for run in runs})} general questions, each of them twice. The first time, the cache does not know the question yet. "
        f"Right after that, somebody else asks the same, and the answer is there. Rounds: {len({run['round'] for run in runs})}. Each one begins with an empty cache.",
        "",
        headline,
        "",
        f"| Part of the way | Without the cache ({len(cold)} runs) | With the cache ({len(warm)} runs) |",
        "|---|---|---|",
        *(f"| {name} | {spread(times(cold, part))} | {spread(times(warm, part))} |" for part, name in PARTS.items()),
        "",
        "The first number is the median: half of the runs were faster, and half were slower. In brackets stand the fastest and the slowest run. 1,000 ms are one second. "
        "The medians of the parts do not add up exactly to the one of the whole, because each row has its own middle.",
        "",
        f"Of the {len(again)} questions that were asked again, {sum(run['cache'] == 'hit' for run in again)} got the answer out of the cache.",
    ]
    if others := len(runs) - len(cold) - len(warm):
        lines += ["", f"{others} of the {len(runs)} runs are not in the table: the input check did not take the question for a general one, so the agent answered it."]
    lines += ["", "| Question | Without the cache | With the cache |", "|---|---|---|"]
    for question in dict.fromkeys(run["question"] for run in runs):
        both = (", ".join(shown(time) for time in times([run for run in group if run["question"] == question])) or "-" for group in (cold, warm))
        lines.append(f"| {question} | {' | '.join(both)} |")
    lines += [
        "",
        "## How often is there a hit?",
        "",
        "Some of our made-up customers have asked general questions before. Here, they ask them again, one after the other, and all on the same day.",
        "",
        "| First asked | Question | Answer | Searches that the cache saved |",
        "|---|---|---|---|",
    ]
    words = {"hit": "**out of the cache**", "miss": "new, and kept", "none": "new, only for this customer"}
    for row in replayed:
        lines.append(f"| {row['conversation']}, {row['days_ago']} days ago | {row['question']} | {words[row['answer']]} | {row['searches_saved']} of {row['searches']} |")
    lines += [
        "",
        f"So {len(hits)} of {len(replayed)} answers came out of the cache, and {sum(int(row['searches_saved']) for row in replayed)} of {sum(int(row['searches']) for row in replayed)} searches.",
        "",
        f"In the made-up past, they did not all ask on the same day. The cache begins anew every day, so with the real days it would have been {len(on_the_same_day)} of {len(replayed)} answers.",
        "",
        f"{len(replayed)} questions are far too few to say how often there is a hit in real life. That depends on how many customers ask the same, in the same words and on the same day.",
    ]
    return "\n".join(lines) + "\n"


def save(rows: list[dict], file: Path) -> None:
    with file.open("w", encoding="utf-8", newline="") as opened:
        writer = csv.DictWriter(opened, list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def read(file: Path) -> list[dict]:
    with file.open(encoding="utf-8", newline="") as opened:
        return list(csv.DictReader(opened))


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("folder", type=Path, help="where to save the results")
    parser.add_argument("--rounds", type=int, default=2, help="how often to do all of it, each time with an empty cache")
    parser.add_argument("--page", action="store_true", help="ask nothing, and only write the page again")
    args = parser.parse_args(argv)
    runs_file, replay_file = args.folder / "runs.csv", args.folder / "replay.csv"
    if not args.page:
        args.folder.mkdir(parents=True, exist_ok=True)
        with (
            tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as name,
            open_desk(None, *(Path(name) / f"{what}.db" for what in ("system", "memory", "cache"))) as desk,
        ):
            desk.index.search("Hello")  # loads the search model, which takes seconds and happens only once
            before = desk.llm.spend.total()
            # The old questions come first. After them, the line to the model is open, which takes a moment as well.
            for file, results in ((replay_file, ask_again(desk, Path(name))), (runs_file, measure(desk, Path(name), args.rounds))):
                rows = []
                for row in results:
                    rows.append(row)
                    save(rows, file)  # after each one, because they cost money
                    print(" ".join(str(value) for value in row.values()), flush=True)
            print(f"Cost: ${desk.llm.spend.total() - before:.3f}")
    (args.folder / "results.md").write_text(page(read(runs_file), read(replay_file)), encoding="utf-8", newline="\n")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
