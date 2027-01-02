"""Puts two runs of the same cases side by side: is the agent better now, or could that be chance?

    uv run python -m evals.compare BEFORE AFTER                                      the folders of two runs
    uv run python -m evals.compare BEFORE AFTER --to FILE.md                         writes the report into a file
    uv run python -m evals.compare BEFORE AFTER --without E04:clear_next_steps       does not let this check decide

It costs nothing. If the two runs cannot be compared, it says why and writes nothing.

The same agent does not get the same result every time. If a change has done nothing, all plays of a case come from the same
agent, and it is only chance which of them we call "before". So `chance` goes through all ways to share them out, and says how
often a gain of at least this size comes up. Below 5 in 100, we call the agent measurably better.

`--without` is for checks that somebody added after reading the replies of the first run. Such a check finds the words of the
first run more easily than those of the second. So the result without them decides, and the one with all checks stands below it.
"""

import argparse
import json
import subprocess
import sys
from collections import Counter
from dataclasses import dataclass
from fractions import Fraction
from math import comb
from pathlib import Path
from typing import get_args

from evals.report import summary
from evals.schema import Checks, Quality
from supportorbit.config import ROOT

RARE = Fraction(5, 100)
WAY_TO_PLAY = ("data/synthetic", "evals/play.py", "evals/server_days_ago.py")  # and the past that the agent knows
Late = set[tuple[str, str]]  # a case and a check, such as ("E04", "clear_next_steps")


@dataclass(frozen=True)
class Change:
    """How often each case has passed in the two runs."""

    before: dict[str, int]
    after: dict[str, int]
    times: int

    @property
    def gain(self) -> int:
        return sum(self.after.values()) - sum(self.before.values())

    def chance(self) -> float:
        """In how many of all ways to share out the plays the gain is at least as large."""
        likely = {0: Fraction(1)}  # each gain so far, and its share
        for id, before in self.before.items():
            passed, step = before + self.after[id], {}
            for after in range(max(0, passed - self.times), min(passed, self.times) + 1):
                share = Fraction(comb(passed, after) * comb(2 * self.times - passed, self.times - after), comb(2 * self.times, self.times))
                for gain, so_far in likely.items():
                    gain += 2 * after - passed
                    step[gain] = step.get(gain, 0) + so_far * share
            likely = step
        return float(sum(share for gain, share in likely.items() if gain >= self.gain))

    def is_measurable(self) -> bool:
        return self.gain > 0 and self.chance() < RARE


def change_of(before: list[dict], after: list[dict]) -> Change:
    def passed(rows: list[dict]) -> dict[str, int]:
        return {id: sum(one["result"] == "passed" for one in rows if one["case"] == id) for id in dict.fromkeys(one["case"] for one in rows)}

    return Change(passed(before), passed(after), max(one["time"] for one in before))


def without(rows: list[dict], late: Late) -> list[dict]:
    """The same plays, as if these checks had never been there."""
    rows = [one | {"problems": [problem for problem in one["problems"] if (one["case"], problem["check"]) not in late]} for one in rows]
    return [one | {"result": "failed" if one["problems"] else "passed"} for one in rows]


def what_became_of(before: int, after: int, times: int) -> str:
    if before == after:
        return "unchanged"
    if after > before:
        return "fixed" if after == times else "better"
    return "broken" if before == times else "worse"


# --- can they be compared? ----------------------------------------------------


def why_not(before: dict, after: dict) -> list[str]:
    """Why these two runs cannot be compared. Empty if they can."""
    runs, reasons = (before["run"], after["run"]), []
    wanted = [{f"{id}-{time}" for id in run["cases"] for time in range(1, run["times"] + 1)} for run in runs]
    if wanted[0] != wanted[1]:
        reasons.append("They had other cases, or not the same number of plays for each.")
    for name, run, plays in zip(("before", "after"), (before, after), wanted, strict=True):
        if missing := plays - {f"{one['case']}-{one['time']}" for one in run["rows"] if one["result"] != "error"}:
            reasons.append(f"In the run {name}, these plays have no result: {', '.join(sorted(missing))}. Start it again with its --folder.")
    played, scored = [run["commit"] for run in runs], [run.get("scoring_commit", run["commit"]) for run in runs]
    if scored[0] != scored[1]:
        reasons.append(f"They were scored by other code: {scored[0]} and {scored[1]}. Start both again, each with its --folder.")
    if unknown := [one for one in dict.fromkeys([*played, *scored]) if "not committed" in one]:
        reasons.append(f"Nobody can see any more which code that was: {', '.join(unknown)}.")
    elif changed := changed_files(*played):
        reasons.append(f"They were not played in the same way, or with another past: {changed}.")
    return reasons


def changed_files(one: str, other: str) -> str:
    """What git says about the way to play and about the made-up data, from one commit to the other. Empty if nothing has changed."""
    seen = subprocess.run(["git", "diff", "--name-only", one, other, "--", *WAY_TO_PLAY], cwd=ROOT, capture_output=True, text=True)
    return ", ".join(seen.stdout.split()) or seen.stderr.strip()


# --- the report ---------------------------------------------------------------


def compare(before: dict, after: dict, late: Late = frozenset()) -> str:
    """The report. Without the late checks, if there are any, the result decides."""
    rows = before["rows"], after["rows"]
    everything, decides = change_of(*rows), change_of(*(without(some, late) for some in rows))
    names = [f"`{check}` in {id}" for id, check in sorted(late)]
    lines = [line(f"Without {in_a_row(names)}. **This one decides**", decides)] if late else []
    parts = [
        f"# Before and after: commit {before['run']['commit']} and commit {after['run']['commit']}",
        "\n".join(["| | Before | After | Change |", "|---|---|---|---|", *lines, line("All checks", everything)]),
        "**Measurably better.**" if decides.is_measurable() else "**Not measurably better.**",
        *about_chance(decides, [without(some, late) for some in rows]),
        *each_case(rows, everything, late),
        *time_and_money(rows),
    ]
    return "\n\n".join(parts) + "\n"


def line(name: str, change: Change) -> str:
    whole = change.times * len(change.before)
    cells = [f"{passed} of {whole} ({passed / whole:.1%})" for passed in (sum(change.before.values()), sum(change.after.values()))]
    return f"| {name} | {' | '.join(cells)} | {change.gain:+d} {'play' if abs(change.gain) == 1 else 'plays'}, {100 * change.gain / whole:+.1f} points |"


def about_chance(change: Change, rows: list[list[dict]]) -> list[str]:
    mixed = [sum(0 < passed < change.times for passed in run.values()) for run in (change.before, change.after)]
    rounds = [[sum(one["result"] == "passed" for one in run if one["time"] == time) for time in range(1, change.times + 1)] for run in rows]
    chance, cases = change.chance(), len(change.before)
    return [
        "## Could it be chance?",
        "The same agent does not get the same result every time, so a part of every difference is chance. How large is that part here?",
        f"- Within a run, the agent was always the same. Still, {mixed[0]} of the {cases} cases passed once and failed once in the run before, and {mixed[1]} in the run after. "
        f"The rounds of the run before had {in_a_row(rounds[0])} plays that passed, and those of the run after {in_a_row(rounds[1])}.\n"
        f"- If the change had done nothing, it would be chance which plays of a case we call \"before\". Of all ways to share them out, {percent(chance)} bring a gain of at least this size. "
        f"The agent counts as measurably better if that is below {percent(float(RARE))}.",
    ]


def each_case(rows: tuple[list[dict], list[dict]], change: Change, late: Late) -> list[str]:
    def wrong(id: str, run: list[dict]) -> str:
        checks = dict.fromkeys(problem["check"] for one in run if one["case"] == id for problem in one["problems"])
        return ", ".join(f"`{check}`{'*' if (id, check) in late else ''}" for check in checks)

    titles = {one["case"]: one["title"] for one in rows[0]}
    words = {id: what_became_of(before, change.after[id], change.times) for id, before in change.before.items()}
    perfect = [id for id in words if change.before[id] == change.after[id] == change.times]
    table = ["| Case | What it is about | Before | After | | Wrong before | Wrong now |", "|---|---|---|---|---|---|---|"]
    for id in words:
        if id not in perfect:
            counts = [f"{run[id]} of {change.times}" for run in (change.before, change.after)]
            table.append(f"| {id} | {titles[id]} | {' | '.join(counts)} | {words[id]} | {wrong(id, rows[0])} | {wrong(id, rows[1])} |")
    found = Counter(words.values())
    counted = [f"{found[word]} {'is' if found[word] == 1 else 'are'} {word}" for word in ("fixed", "better", "broken", "worse", "unchanged") if found[word]]
    return [
        "## Each case",
        f"All checks count here. Of the {len(words)} cases, {in_a_row(counted)}. A case is fixed if it passes every time now, and did not before. "
        "It is broken if it passed every time before, and does not now.",
        *(["\n".join(table)] if len(table) > 2 else []),
        *(["\\* This check came late, so it does not decide."] if late else []),
        *([f"These passed every time in both runs: {', '.join(perfect)}."] if perfect else []),
    ]


def time_and_money(rows: tuple[list[dict], list[dict]]) -> list[str]:
    before, after = (summary(run) for run in rows)
    lines = [
        ("Half of the replies took at most", "{median_seconds:.1f} s"),
        ("The slowest reply took", "{longest_seconds:.1f} s"),
        ("Plays in which our own check stopped an answer", "{stopped}"),
        ("What the agent cost, with its checks and notes", "${agent_usd:.4f}"),
    ]
    return ["## Time and money", "\n".join(["| | Before | After |", "|---|---|---|", *(f"| {name} | {how.format(**before)} | {how.format(**after)} |" for name, how in lines)])]


def in_a_row(parts: list) -> str:
    """Such as "2 are fixed, 1 is broken and 2 are unchanged"."""
    *first, last = map(str, parts)
    return f"{', '.join(first)} and {last}" if first else last


def percent(share: float) -> str:
    return "less than 0.1%" if 0 < share < 0.001 else f"{share:.1%}"


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("before", type=Path)
    parser.add_argument("after", type=Path)
    parser.add_argument("--without", nargs="+", default=[], help="checks that do not decide, each with its case: E04:clear_next_steps")
    parser.add_argument("--to", type=Path, help="the file for the report. Normally, it only comes on the screen")
    args = parser.parse_args(argv)
    sys.stdout.reconfigure(encoding="utf-8")
    before, after = (json.loads((folder / "rows.json").read_text(encoding="utf-8")) for folder in (args.before, args.after))
    late = {tuple(words.split(":", 1)) for words in args.without}
    checks = {*Checks.model_fields, *get_args(Quality)}
    for words in args.without:
        if words.count(":") != 1 or words.split(":")[0] not in before["run"]["cases"] or words.split(":")[1] not in checks:
            parser.error(f"There is no such case with such a check: {words}")
    if reasons := why_not(before, after):
        sys.exit("These two runs cannot be compared.\n" + "\n".join(reasons))
    text = compare(before, after, late)
    if args.to:
        args.to.write_text(text, encoding="utf-8", newline="\n")
    print(text)


if __name__ == "__main__":
    main()
