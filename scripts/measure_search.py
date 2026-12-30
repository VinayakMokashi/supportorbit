"""Does the search find the right article?

    uv run python scripts/measure_search.py                    all questions in evals/search_questions.yaml
    uv run python scripts/measure_search.py "my own question"  one question, with the texts it finds

Run `uv run supportorbit ingest` first. Searching is free: the search model runs on this computer.
"""

import argparse
import sys
from dataclasses import dataclass
from pathlib import Path

import yaml

from supportorbit.kb.index import Hit, Index, IndexNotReady, open_index

QUESTIONS = Path(__file__).resolve().parent.parent / "evals" / "search_questions.yaml"
TOP = 3


@dataclass(frozen=True)
class Result:
    question: str
    wanted: str | None  # the id of the right article, or None if no article has the answer
    hits: list[Hit]

    @property
    def is_correct(self) -> bool:
        return self.wanted in [hit.chunk.article for hit in self.hits]

    @property
    def is_first(self) -> bool:
        return self.wanted == self.hits[0].chunk.article


def best(index: Index, question: str) -> list[Hit]:
    """Without what the search adds for a second question. Only the first places count here."""
    return index.search(question, TOP)[:TOP]


def ask_all(index: Index) -> dict[str, list[Result]]:
    """Search for every question. The keys are the three lists: blind, details and none."""
    lists = yaml.safe_load(QUESTIONS.read_text(encoding="utf-8"))
    results = {"blind": [], "details": [], "none": []}
    for name in ("blind", "details"):
        for article, questions in lists[name].items():
            for question in questions:
                results[name].append(Result(question, article, best(index, question)))
    for question in lists["none"]:
        results["none"].append(Result(question, None, best(index, question)))
    return results


def report(results: dict[str, list[Result]]) -> str:
    lines = [
        f"| Questions | Right article among the first {TOP} | Right article first | Best score, from lowest to highest |",
        "|---|---|---|---|",
    ]
    for name, label in (("blind", "Blind"), ("details", "About details"), ("none", "No article answers them")):
        group = results[name]
        scores = [result.hits[0].score for result in group]
        correct = f"**{sum(result.is_correct for result in group)} of {len(group)}**"
        first = f"{sum(result.is_first for result in group)} of {len(group)}"
        if name == "none":
            correct = first = "-"
        lines.append(f"| {label} | {correct} | {first} | {min(scores):.2f} to {max(scores):.2f} |")

    lines += [
        "",
        '"Correct" means that the main article for the question is among the results. It may not answer every part of it.',
    ]
    for name, title in (("blind", "Blind questions"), ("details", "Questions about details"), ("none", "No article answers these")):
        lines += ["", f"**{title}**", "", "| Judgment | Question | Right article | Found, best first (score) |", "|---|---|---|---|"]
        for result in results[name]:
            judgment = "correct" if result.is_correct else "**incorrect**"
            if name == "none":
                judgment = "-"
            found = ", ".join(f"{hit.chunk.id} ({hit.score:.2f})" for hit in result.hits)
            lines.append(f"| {judgment} | {result.question} | {result.wanted or 'none'} | {found} |")
    return "\n".join(lines)


def show(hits: list[Hit]) -> str:
    parts = []
    for place, hit in enumerate(hits, 1):
        parts.append(f"--- {place}. {hit.chunk.id}, {hit.chunk.title} (score {hit.score:.2f}) ---")
        parts.append(hit.chunk.text)
    return "\n\n".join(parts)


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("question", nargs="?", help="search for this instead of the whole list")
    question = parser.parse_args(argv).question
    try:
        index = open_index()
    except IndexNotReady as problem:
        sys.exit(str(problem))
    print(show(best(index, question)) if question else report(ask_all(index)))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")  # Windows would use an old alphabet when the output goes to a file
    main()
