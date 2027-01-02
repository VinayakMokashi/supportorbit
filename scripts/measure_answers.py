"""Does the agent answer well? Sends many messages to the real model and counts.

    uv run python scripts/measure_answers.py var/answers.json
    uv run python scripts/measure_answers.py var/answers.json --only none blind

All 297 messages cost about $0.45 and take about 6 minutes. The counts say whether an answer names the right article and
promises the right time. Whether it is true, only a reader can tell: all answers are in the file.
"""

import argparse
import json
import re
import statistics
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from uuid import uuid4

import yaml

from supportorbit.cache import Cache
from supportorbit.desk import Desk
from supportorbit.kb.index import Index, open_index
from supportorbit.llm import LLM
from supportorbit.mcp_client import ToolBox, open_tools
from supportorbit.memory import Memory
from supportorbit.support_system import today
from supportorbit.synthetic import load
from supportorbit.tracing import Traces

EVALS = Path(__file__).resolve().parent.parent / "evals"
GROUPS = ("blind", "details", "none", "known", "new")
WHO = "hannah"  # the only customer who has never written to us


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


def answered(row: dict, index: Index, llm: LLM, tools: ToolBox, folder: Path) -> dict:
    """Every message is the first one that this customer writes, so each has a memory of its own. It also has its own cache,
    or a message that we send twice would get the same answer again."""
    memory, app_db = Memory(folder / f"{uuid4().hex}.db"), folder / f"{uuid4().hex}.db"
    memory.add_customer(next(customer for customer in load(today()).customers if customer.login == WHO))
    started = time.perf_counter()
    try:
        reply = Desk(index, llm, tools, memory, Cache(app_db), Traces(app_db)).open("chat", WHO, source="test").reply(row["message"])
    except RuntimeError as problem:
        return {**row, "error": str(problem)}
    return {
        **row,
        "answer": reply.text,
        "sources": list(reply.sources),
        "found": sorted({hit.chunk.article for hit in reply.hits}),
        "handover": reply.handover,
        "stopped": reply.stopped,
        "seconds": round(time.perf_counter() - started, 1),
    }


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
        f"Answers that our output check has stopped: {sum(bool(row.get('stopped')) for row in done)}.",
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
    parser = argparse.ArgumentParser()
    parser.add_argument("file", type=Path, help="where to save the answers")
    parser.add_argument("--only", nargs="+", choices=GROUPS, default=GROUPS, help="send the messages of these groups")
    args = parser.parse_args(argv)
    index, llm = open_index(), LLM()
    index.search("Hello")  # loads the search model once, before eight threads want it
    before = llm.spend.total()
    messages = [row for row in all_messages() if row["group"] in args.only]
    with (
        tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder,
        open_tools(Path(folder) / "system.db") as tools,
        ThreadPoolExecutor(8) as pool,
    ):
        rows = list(pool.map(lambda row: answered(row, index, llm, tools, Path(folder)), messages))
    args.file.write_text(json.dumps(rows, indent=1, ensure_ascii=False), encoding="utf-8")
    sys.stdout.reconfigure(encoding="utf-8")
    print(report(rows))
    print(f"\nCost: ${llm.spend.total() - before:.2f}")


if __name__ == "__main__":
    main()
