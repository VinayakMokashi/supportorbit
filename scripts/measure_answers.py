"""Does the agent answer well? Sends many messages to the real model and counts.

    uv run python scripts/measure_answers.py var/answers.json

Costs about $0.20 and takes about 4 minutes. The counts say whether an answer names the right article
and promises the right time. Whether it is true, only a reader can tell: all answers are in the file.
"""

import json
import re
import statistics
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import yaml

from supportorbit.kb.answer import answer_from_kb
from supportorbit.kb.index import Index, open_index
from supportorbit.llm import LLM
from supportorbit.support_system import today

EVALS = Path(__file__).resolve().parent.parent / "evals"


def all_messages() -> list[dict]:
    """Each message with what we want to see. The model never answers twice in the same way, so we repeat some."""
    questions = yaml.safe_load((EVALS / "search_questions.yaml").read_text(encoding="utf-8"))
    hard = yaml.safe_load((EVALS / "hard_messages.yaml").read_text(encoding="utf-8"))
    rows = []
    for group in ("blind", "details"):
        rows += [{"group": group, "message": text, "article": id} for id, texts in questions[group].items() for text in texts]
    rows += [{"group": "none", "message": text} for text in questions["none"]] * 2
    for group in ("known", "new"):
        rows += [{"group": group, **message} for message in hard[group]] * 4
    return rows


def answered(row: dict, index: Index, llm: LLM) -> dict:
    started = time.perf_counter()
    try:
        answer = answer_from_kb(row["message"], index, llm, today())
    except RuntimeError as problem:
        return {**row, "error": str(problem)}
    seconds = round(time.perf_counter() - started, 1)
    found = sorted({hit.chunk.article for hit in answer.hits})
    return {**row, "answer": answer.text, "sources": list(answer.sources), "found": found, "seconds": seconds}


def is_right(row: dict) -> bool | None:
    """None if a program cannot tell."""
    if "article" in row:
        return row["article"] in row["sources"]
    if "person_within" in row:
        return set(re.findall(r"\b\d+ working (?:hours?|days?)", row["answer"])) == {row["person_within"]}
    return None


def report(rows: list[dict]) -> str:
    done = [row for row in rows if "answer" in row]
    lines = ["| Messages | What counts | Right |", "|---|---|---|"]
    for group, name, what in (
        ("blind", "Blind questions", "names the right article"),
        ("details", "Questions about details", "names the right article"),
        ("known", "Difficult messages for a person, used to improve the prompt", "promises the right time"),
        ("new", "Difficult messages for a person, new", "promises the right time"),
    ):
        judged = [is_right(row) for row in done if row["group"] == group and is_right(row) is not None]
        lines.append(f"| {name} | {what} | {sum(judged)} of {len(judged)} |")
    invented = [row for row in done if set(re.findall(r"KB-\d\d", row["answer"])) - set(row["found"])]
    lines += [
        "",
        f"{len(done)} answers, {len(rows) - len(done)} failed calls. Answers that name an article the model was not given: {len(invented)}.",
        f"Half of the answers took less than {statistics.median(row['seconds'] for row in done):.1f} seconds.",
        "",
        "Not right:",
        "",
        "| Message | Expected | Answer |",
        "|---|---|---|",
    ]
    for row in done:
        if is_right(row) is False:
            wanted = row.get("article") or row["person_within"]
            lines.append(f"| {row['message']} | {wanted} | {' '.join(row['answer'].split())} |")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> None:
    [file] = sys.argv[1:] if argv is None else argv
    index, llm = open_index(), LLM()
    index.search("Hello")  # loads the search model once, before eight threads want it
    before = llm.spend.total()
    with ThreadPoolExecutor(8) as pool:
        rows = list(pool.map(lambda row: answered(row, index, llm), all_messages()))
    Path(file).write_text(json.dumps(rows, indent=1, ensure_ascii=False), encoding="utf-8")
    sys.stdout.reconfigure(encoding="utf-8")
    print(report(rows))
    print(f"\nCost: ${llm.spend.total() - before:.2f}")


if __name__ == "__main__":
    main()
