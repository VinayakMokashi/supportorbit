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


@dataclass(frozen=True)
class Result:
    question: str
    wanted: str  # an article id, or "none" if no article has the answer
    hits: list[Hit]

    @property
    def is_correct(self) -> bool:
        return self.wanted in [hit.chunk.article for hit in self.hits]

    @property
    def is_first(self) -> bool:
        return self.wanted == self.hits[0].chunk.article


def ask_all(index: Index) -> list[Result]:
    """Three chunks for every question in the list."""
    questions = yaml.safe_load(QUESTIONS.read_text(encoding="utf-8"))
    return [Result(text, wanted, index.search(text)) for wanted, texts in questions.items() for text in texts]


def report(results: list[Result]) -> str:
    answered = [result for result in results if result.wanted != "none"]
    others = [result for result in results if result.wanted == "none"]

    def found(result: Result) -> str:
        return ", ".join(f"{hit.chunk.id} ({hit.score:.2f})" for hit in result.hits)

    def share(number: int) -> str:
        return f"{number} of {len(answered)} ({number / len(answered):.0%})"

    def best_scores(group: list[Result]) -> str:
        scores = [result.hits[0].score for result in group]
        return f"{min(scores):.2f} to {max(scores):.2f}"

    return "\n".join(
        [
            f"- Right article among the first three: **{share(sum(result.is_correct for result in answered))}**",
            f"- Right article in first place: {share(sum(result.is_first for result in answered))}",
            f"- Best score of a question that an article answers: {best_scores(answered)}",
            f"- Best score of a question that no article answers: {best_scores(others)}",
            "",
            "| Judgment | Question | Right article | Found, best first (score) |",
            "|---|---|---|---|",
            *(
                f"| {'correct' if result.is_correct else '**incorrect**'} | {result.question} | {result.wanted} | {found(result)} |"
                for result in answered
            ),
            "",
            "No article answers these questions. The search finds something all the same:",
            "",
            "| Question | Found, best first (score) |",
            "|---|---|",
            *(f"| {result.question} | {found(result)} |" for result in others),
        ]
    )


def show(hits: list[Hit]) -> str:
    return "\n\n".join(
        f"--- {place}. {hit.chunk.id}, {hit.chunk.title} (score {hit.score:.2f}) ---\n\n{hit.chunk.text}"
        for place, hit in enumerate(hits, 1)
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("question", nargs="?", help="search for this instead of the whole list")
    question = parser.parse_args().question
    sys.stdout.reconfigure(encoding="utf-8")
    try:
        index = open_index()
    except IndexNotReady as problem:
        sys.exit(str(problem))
    print(show(index.search(question)) if question else report(ask_all(index)))
