"""Things that must never be in this public repo."""

import subprocess
from pathlib import Path

import pytest

from scripts.scan_secrets import ROOT, problems_in, scan, values_in_env

pytestmark = pytest.mark.skipif(not (ROOT / ".git").exists(), reason="not a git clone")


def tracked_files() -> list[Path]:
    result = subprocess.run(["git", "ls-files"], cwd=ROOT, capture_output=True, text=True, check=True)
    return [Path(name) for name in result.stdout.splitlines()]


def test_the_course_spec_is_not_in_the_repo():
    for path in tracked_files():
        assert path.name not in {"requirements.md", "tasks.md"}, path
        assert not any(part.startswith("class-projects") for part in path.parts), path


def test_no_env_file_is_tracked():
    names = [path.name for path in tracked_files()]
    assert [name for name in names if name.startswith(".env")] == [".env.example"]


def test_the_example_env_file_holds_no_values():
    assert values_in_env(ROOT / ".env.example") == []


def test_files_and_history_hold_no_secret():
    assert scan() == []


# The fake keys are glued together here so that this file does not trip the scan itself.
@pytest.mark.parametrize(
    ("text", "problem"),
    [
        ("key = sk-" + "ant-api03-" + "a1B2" * 10, "Anthropic key"),
        ("hf" + "_" + "aB3d" * 9, "Hugging Face token"),
        ("gh" + "p_" + "a1B2" * 9, "GitHub token"),
        ("-----BEGIN RSA " + "PRIVATE KEY-----", "Private key"),
        ("write to someone" + "@" + "gmail.com", "Email address that is not on example.com"),
    ],
)
def test_the_scan_finds(text, problem):
    assert problems_in(text, []) == [problem]


def test_the_scan_finds_an_exact_copy_of_a_local_secret():
    assert problems_in("password: correct-horse-battery", ["correct-horse-battery"]) == ["A value from .env"]


@pytest.mark.parametrize("text", ["ANTHROPIC_API_KEY=", "tom.reyes@example.com", "keys start with sk-ant-", "+@pytest.mark.parametrize("])
def test_the_scan_leaves_harmless_text_alone(text):
    assert problems_in(text, []) == []
