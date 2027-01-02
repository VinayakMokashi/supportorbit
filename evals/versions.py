"""Frozen versions of the eval set.

Two runs can only be compared if they had the same cases with the same checks. So before we measure, we freeze the set:
`versions.yaml` holds a mark for each case. The mark changes with everything that is played and checked. It does not change with
the words for people: the title, the rules of the policy, what we expect, and the notes.

    uv run python -m evals.versions        the mark of every case, as it is now
"""

from pathlib import Path

import yaml

from evals.schema import Case, CaseLoader, load_cases
from supportorbit.cache import fingerprint

FILE = Path(__file__).with_name("versions.yaml")


def mark(case: Case) -> str:
    return fingerprint(case.model_dump_json(include={"replays", "sessions", "checks"}))[:12]


def versions() -> dict[int, dict[str, str]]:
    """The cases of each version, with the mark that they had when it was frozen."""
    return yaml.load(FILE.read_text(encoding="utf-8"), Loader=CaseLoader)


def version_of(cases: list[Case]) -> int | None:
    """Which version these cases are, if they are exactly one of them."""
    marks = {case.id: mark(case) for case in cases}
    return next((number for number, frozen in versions().items() if frozen == marks), None)


def main() -> None:
    for case in load_cases():
        print(f'  {case.id}: "{mark(case)}"')  # without the quotation marks, YAML takes some of them for numbers


if __name__ == "__main__":
    main()
