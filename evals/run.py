"""Plays the eval cases with the real agent, scores them, and writes a report.

    uv run python -m evals.run                              every case, twice
    uv run python -m evals.run --version 1                  the cases of a frozen version, twice
    uv run python -m evals.run E01 E05 --times 1            only these two, once
    uv run python -m evals.run --folder var/evals/NAME      goes on with a run

Each run has a folder of its own. In there are a record of each play with everything that happened, the verdicts of the grader,
and the report. What is there already is not done again. So a run that was stopped can go on, more plays can be added, and old
plays can be scored again after a change in a check. That costs nothing, unless the grader has something new to read.
"""

import argparse
import json
import subprocess
import sys
import tempfile
from datetime import UTC, datetime
from pathlib import Path

from evals.grader import EFFORT, articles_now, grade, questions
from evals.play import play_all
from evals.report import report, row, summary
from evals.schema import Case, load_cases
from evals.versions import changed_since, version_of, versions
from supportorbit.cache import fingerprint
from supportorbit.config import AGENT_EFFORT, AGENT_MODEL, GRADER_MODEL, ROOT, VAR_DIR
from supportorbit.faq import CODE
from supportorbit.kb.index import Index, IndexNotReady, open_index
from supportorbit.llm import LLM

FOLDER = VAR_DIR / "evals"
TIMES = 2  # more would be better, but our money has to last until the last step


def run(folder: Path, cases: list[Case], times: int, index: Index, llm: LLM, now: bool = False, at_once: int = 4) -> list[dict]:
    """Plays what is missing in the folder, scores everything in there, and returns a row for each play."""
    about = read(folder / "run.json") or begin(folder, index)
    about["cases"] = sorted({*about["cases"], *(case.id for case in cases)}, key=number_of)
    about["times"] = max(about["times"], times)
    by_id = {case.id: case for case in load_cases()} | {case.id: case for case in cases}
    about["version"], about["scoring_commit"] = version_of([by_id[id] for id in about["cases"]]), commit()
    write(folder / "run.json", about)
    wanted = [(by_id[id], time) for time in range(1, about["times"] + 1) for id in about["cases"]]

    def file_of(id: str, time: int) -> Path:
        return folder / "plays" / f"{id}-{time}.json"

    def save(record: dict) -> None:
        write(file_of(record["case"], record["time"]), record | {"story": story_of(by_id[record["case"]])})
        print(f"  {record['case']}, time {record['time']}: {record['error'] or record['crash'] or 'played'}", flush=True)

    missing = [(case, time) for case, time in wanted if not is_done(read(file_of(case.id, time)), case)]
    if missing and about["made_of"] != made_of(index):
        print(f"Missing plays: {len(missing)}. They stay out, because the agent is not the same any more as when this run began.")
    elif missing:
        print(f"Plays to go: {len(missing)}, {at_once} at once.", flush=True)
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as databases:
            play_all(missing, index, lambda case: llm, Path(databases), save, at_once)

    articles = read(folder / "articles.json")
    plays = [(case, record) for case, time in wanted if (record := read(file_of(case.id, time))) and record["story"] == story_of(case)]
    asked = [question for case, record in plays if not (record["error"] or record["crash"]) for question in questions(case, record, articles)]
    verdicts = grade(asked, folder, llm, now)
    rows = [row(case, record, articles, verdicts) for case, record in plays]
    write(folder / "rows.json", {"run": about, "summary": summary(rows), "rows": rows})
    (folder / "report.md").write_text(report(about, rows, load_cases()), encoding="utf-8", newline="\n")
    return rows


def begin(folder: Path, index: Index) -> dict:
    """The help articles are kept as they are now, because the grader has to read the same ones as the agent."""
    write(folder / "articles.json", articles_now())
    return {
        "started": datetime.now(UTC).isoformat(timespec="seconds"),
        "agent": f"{AGENT_MODEL} with {AGENT_EFFORT} effort",
        "grader": f"{GRADER_MODEL} with {EFFORT} effort",
        "commit": commit(),
        "made_of": made_of(index),
        "cases": [],
        "times": 0,
    }


def made_of(index: Index) -> str:
    """Changes with everything that decides what the agent says: our code, its instructions, the help articles and the made-up data."""
    data = [file.read_text(encoding="utf-8") for file in sorted((ROOT / "data" / "synthetic").glob("*.json"))]
    return fingerprint(CODE, index.version, *data)


def commit() -> str:
    def git(*words: str) -> str:
        return subprocess.run(["git", *words], cwd=ROOT, capture_output=True, text=True).stdout.strip()

    changed = " with changes that are not committed" if git("status", "--porcelain", "--", "src", "data", "evals") else ""
    return (git("rev-parse", "--short", "HEAD") or "unknown") + changed


def story_of(case: Case) -> str:
    """Changes with all that happens around the agent: every word of the customer, the past that we know, and a lookup that fails. It does not
    change with the checks. So an old play can be scored with new ones."""
    visits = [str(part) for session in case.sessions for part in (session.channel, session.sender, session.days_ago, *(turn.say for turn in session.turns))]
    return fingerprint(*visits, *filter(None, [case.replays, case.lookup_fails]))


def is_done(record: dict | None, case: Case) -> bool:
    return bool(record) and not record["error"] and record["story"] == story_of(case)


def number_of(id: str) -> int:
    return int(id[1:])


def read(file: Path) -> dict | None:
    try:
        return json.loads(file.read_text(encoding="utf-8")) if file.exists() else None
    except ValueError as problem:
        raise RuntimeError(f"Something is missing in {file}. Perhaps the computer went down while it was written. Delete it and start again.") from problem


def write(file: Path, content: dict) -> None:
    file.parent.mkdir(parents=True, exist_ok=True)
    file.write_text(json.dumps(content, ensure_ascii=False, indent=1), encoding="utf-8", newline="\n")


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("cases", nargs="*", help="such as E01 E05. Without any, all of them, or those of the run that goes on")
    parser.add_argument("--version", type=int, choices=[*versions()], help="all cases of this frozen version of the eval set")
    parser.add_argument("--times", type=int, help=f"how often each case is played. Normally {TIMES}, or as often as in the run that goes on")
    parser.add_argument("--folder", type=Path, help="the folder of a run that goes on. For a new run with a name of your own, also name the cases")
    parser.add_argument("--now", action="store_true", help="ask the grader one question after the other, which is faster and costs at least twice as much")
    parser.add_argument("--at-once", type=int, default=4, help="how many plays at the same time. Normally 4")
    args = parser.parse_args(argv)
    sys.stdout.reconfigure(encoding="utf-8")
    everything = {case.id: case for case in load_cases()}
    if unknown := set(args.cases) - everything.keys():
        parser.error(f"There is no case {', '.join(sorted(unknown))}.")
    if args.version:
        if changed := changed_since(args.version):  # before it costs anything
            parser.error(f"Not as they were in version {args.version}: {', '.join(changed)}. evals/README.md says what to do.")
        args.cases += versions()[args.version]
    folder = args.folder or FOLDER / f"{datetime.now(UTC):%Y-%m-%d-%H%M%S}"
    llm = LLM()
    spent = llm.spend.total()
    try:
        before = read(folder / "run.json")
        if args.folder and not (before or args.cases):  # perhaps a typo, and every case twice is not cheap
            parser.error(f"There is no run in {folder} that could go on. For a new one, name its cases.")
        before = before or {"cases": [*everything], "times": TIMES}
        index = open_index()
        index.search("The search model loads now, and not in four plays at once.")
        cases = [everything[id] for id in args.cases or before["cases"]]
        rows = run(folder, cases, args.times or before["times"], index, llm, args.now, args.at_once)
    except (IndexNotReady, RuntimeError) as problem:
        go_on = f'\nWhat is done stays. To go on: uv run python -m evals.run --folder "{folder}"' if (folder / "run.json").exists() else ""
        sys.exit(f"{problem}{go_on}")
    numbers = summary(rows)
    print(f"{numbers['passed']} of {numbers['scored']} plays passed ({numbers['score']:.1%}), {numbers['errors']} errors.")
    print(f"This start cost ${llm.spend.total() - spent:.4f}. The report is in {folder / 'report.md'}")


if __name__ == "__main__":
    main()
