"""Frozen versions of the eval set.

Two runs can only be compared if they had the same cases with the same checks. So before we measure, we freeze the set:
`versions.yaml` holds a mark for each case. The mark changes with the customer's messages and with the checks that the case asks
for. It does not change with the words for people: the title, the rules of the policy, what we expect, and the notes. How we score
and what the customers wrote before is not in it either. README.md says how to compare two runs all the same.

    uv run python -m evals.versions        the mark of every case, as it is now
"""

from pathlib import Path

import yaml

from evals.schema import Case, CaseLoader, load_cases
from supportorbit.cache import fingerprint

FILE = Path(__file__).with_name("versions.yaml")


def mark(case: Case) -> str:
    """What a case does not use is left out, so a new kind of check only changes the cases that ask for it."""
    return fingerprint(case.model_dump_json(include={"replays", "lookup_fails", "sessions", "checks"}, exclude_defaults=True))[:12]


def versions() -> dict[int, dict[str, str]]:
    """The cases of each version, with the mark that they had when it was frozen."""
    return yaml.load(FILE.read_text(encoding="utf-8"), Loader=CaseLoader)


def changed_since(number: int) -> list[str]:
    """The cases of this version that are not as they were when it was frozen."""
    now = {case.id: mark(case) for case in load_cases()}
    return [id for id, frozen in versions()[number].items() if now.get(id) != frozen]


def version_of(cases: list[Case]) -> int | None:
    """Which version these cases are, if they are exactly one of them."""
    marks = {case.id: mark(case) for case in cases}
    return next((number for number, frozen in versions().items() if frozen == marks), None)


def main() -> None:
    for case in load_cases():
        print(f'  {case.id}: "{mark(case)}"')  # without the quotation marks, YAML takes some of them for numbers


if __name__ == "__main__":
    main()
