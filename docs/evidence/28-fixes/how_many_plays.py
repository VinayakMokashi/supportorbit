"""Two questions about the three rounds of Step 28. It costs nothing and takes about half a minute.

    uv run python docs/evidence/28-fixes/how_many_plays.py

1. What if we put all three rounds into one pot? For each case, there are eight plays then, two from before and six from after the
   repairs. Of all ways to choose the two that we call "before", how many leave at most as many passes there as in real life?

2. How many plays per case does it take to notice a gain as small as ours? We imagine two agents: one that passes each case as
   often as ours did before the repairs, and one that passes it as often as ours did after them. Each gets a new, imaginary run, and
   the comparison of this step judges the two. We do that 1,000 times and count how often it says "measurably better". Two plays
   are too few to know how often a case really passes. So each case gets one more play, with the average result of its agent.
"""

import json
import random
import sys
from fractions import Fraction
from math import comb
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2]))  # the folder of the project

from evals.compare import Change, change_of, without  # noqa: E402

LATE = {("E04", "clear_next_steps"), ("E57", "reply_excludes"), ("E62", "reply_excludes")}  # these checks do not decide
TRIES = 1000


def passed(name: str) -> dict[str, int]:
    """How often each case has passed in this run."""
    rows = without(json.loads((HERE / name / "rows.json").read_text(encoding="utf-8"))["rows"], LATE)
    return change_of(rows, rows).before


def in_one_pot(before: dict[str, int], rounds: list[dict[str, int]]) -> float:
    plays = 2 + 2 * len(rounds)
    likely = {0: Fraction(1)}  # how many passes are called "before" so far, and its share
    for id, few in before.items():
        all_passed, step = few + sum(run[id] for run in rounds), {}
        for here in range(max(0, all_passed - plays + 2), min(all_passed, 2) + 1):
            share = Fraction(comb(all_passed, here) * comb(plays - all_passed, 2 - here), comb(plays, 2))
            for so_far, part in likely.items():
                step[so_far + here] = step.get(so_far + here, 0) + part * share
        likely = step
    return float(sum(share for number, share in likely.items() if number <= sum(before.values())))


def chances(runs: list[dict[str, int]]) -> dict[str, float]:
    """How likely this agent passes each case."""
    plays = 2 * len(runs)
    average = sum(sum(run.values()) for run in runs) / (plays * len(runs[0]))
    return {id: (sum(run[id] for run in runs) + average) / (plays + 1) for id in runs[0]}


def imagine(chance: dict[str, float], times: int) -> dict[str, int]:
    return {id: sum(random.random() < likely for _ in range(times)) for id, likely in chance.items()}


if __name__ == "__main__":
    random.seed(28)
    before, rounds = passed("before"), [passed(f"round-{number}") for number in (1, 2, 3)]
    print(f"All three rounds in one pot: {sum(before.values())} of 124 plays before, {sum(sum(run.values()) for run in rounds)} of 372 after.")
    print(f"By chance alone: {in_one_pot(before, rounds):.1%}")
    old, new = chances([before]), chances(rounds)
    print(f"If the agent really went from {sum(old.values()) / len(old):.1%} to {sum(new.values()) / len(new):.1%}, a comparison would notice it")
    for times in (2, 3, 4, 5, 6):
        noticed = sum(Change(imagine(old, times), imagine(new, times), times).is_measurable() for _ in range(TRIES))
        print(f"  with {times} plays per case in {noticed / TRIES:.0%} of the tries")
