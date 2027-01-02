"""The error analysis: is every play that failed in it, and does each root cause point to something that was really saved?"""

import json
import re
from collections import Counter

from supportorbit.config import ROOT

FIRST = ROOT / "docs" / "evidence" / "26-baseline" / "baseline"
HERE = ROOT / "docs" / "evidence" / "27-error-analysis"
TEXT = (HERE / "error-analysis.md").read_text(encoding="utf-8")
ROWS, CORRECTED = (json.loads((folder / "rows.json").read_text(encoding="utf-8"))["rows"] for folder in (FIRST, HERE / "baseline-corrected"))


def table(head: str) -> list[list[str]]:
    """The cells of the table that begins with this heading, line by line."""
    lines = TEXT.split(f"\n| {head} |")[1].split("\n\n")[0].splitlines()[2:]
    return [[cell.strip() for cell in line.strip().strip("|").split("|")] for line in lines]


LINES = table("Play | What went wrong")


def names(line: list[str]) -> str:
    """The play that a line is about, such as E33-1. Its link has to say the same as its words."""
    case, time, file = re.fullmatch(r"\[(E\d+), time (\d)\]\(\.\./26-baseline/baseline/plays/(.+)\.json\)", line[0]).groups()
    assert file == f"{case}-{time}"
    return file


def everything_in(part) -> list[str]:
    """Every text in a saved play, also the names of its fields."""
    if isinstance(part, dict):
        return [*part, *(text for value in part.values() for text in everything_in(value))]
    return [text for value in part for text in everything_in(value)] if isinstance(part, list) else [str(part)]


def test_every_play_that_failed_is_in_the_table_and_no_other():
    first, now = ({f"{one['case']}-{one['time']}" for one in rows if one["result"] == "failed"} for rows in (ROWS, CORRECTED))
    assert first < now == {names(line) for line in LINES}


def test_only_the_checks_were_corrected_and_not_the_plays():
    for old, new in zip(ROWS, CORRECTED, strict=True):
        assert all(old[part] == new[part] for part in ("case", "time", "said", "replies", "seconds", "stopped", "error", "agent_usd"))
        assert old == new or old["case"] in {"E04", "E57", "E62"}, old["case"]
    passed = sum(one["result"] == "passed" for one in CORRECTED)
    assert f"**{passed} of {len(CORRECTED)} ({100 * passed / len(CORRECTED):.1f}%)**" in TEXT


def test_each_line_has_a_kind_a_root_cause_a_proof_and_a_fix():
    kinds = {line[0] for line in table("Kind | Lines in the table")}
    repairs = {line[0].strip("*"): line[2] for line in table("Priority | Fix")}
    for line in LINES:
        assert len(line) == 6 and all(line), line[0]
        assert line[2] in kinds and names(line)[:3] in repairs[line[5]], line[0]


def test_what_the_proof_quotes_stands_in_the_saved_play():
    for line in LINES:
        saved = "\n".join(everything_in(json.loads((FIRST / "plays" / f"{names(line)}.json").read_text(encoding="utf-8"))))
        quoted = re.findall(r'"([^"]+)"|`([^`]+)`|\b(T-\d+)', line[4])
        assert quoted and [text for text in map("".join, quoted) if text not in saved] == [], line[0]


def test_the_kinds_are_counted():
    found = Counter(line[2] for line in LINES)
    for kind, lines, _ in table("Kind | Lines in the table"):
        assert int(lines) == found[kind], kind


def test_each_kind_that_was_found_has_a_new_case():
    new = {line[0]: line[1] for line in table("Case | Kind")}
    assert set(new.values()) == {line[2] for line in LINES}
    assert [*new] == re.findall(r"^- id: (E\d+)", (ROOT / "evals" / "cases" / "27-error-analysis.yaml").read_text(encoding="utf-8"), re.M)


def test_the_measurement_is_what_the_answers_say():
    answers = json.loads((HERE / "input-check-again.json").read_text(encoding="utf-8"))
    failed = {names(line) for line in LINES}
    wrong = {"E23": lambda one: "request" in one["signs"], "E32": lambda one: "late" in one["signs"], "E38": lambda one: not one["again"]}
    for line in table("Message | Low effort, text of the failed play"):
        for cell, (effort, of_failed) in zip(line[1:], (("low", True), ("low", False), ("medium", True)), strict=True):
            these = [one for one in answers if one["play"][:3] == line[0][:3] and one["effort"] == effort and (one["play"] in failed) == of_failed]
            assert cell == f"{sum(map(wrong[line[0][:3]], these))} of {len(these)} wrong", line[0]
    quick, careful = ([wrong[one["play"][:3]](one) for one in answers if (one["tokens_out"] > 100) == thought] for thought in (False, True))
    assert sum(careful) == 0 and f"it was right all {len(careful)} times. Without, it was wrong {sum(quick)} times of {len(quick)}." in TEXT
