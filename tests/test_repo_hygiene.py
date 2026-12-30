"""Things that must never be in this public repo."""

import os
import re
import subprocess

import pytest

from evals.schema import load_cases
from scripts.scan_secrets import ROOT, decode, git, names_in_history, problems_in, scan, values_in_env

pytestmark = pytest.mark.skipif(not (ROOT / ".git").exists(), reason="not a git clone")

SPEC = ROOT.parent / "class-projects-june-26" / "SupportOrbit"

# Fake keys, glued together here so that this file does not set off the scan itself.
FAKE_KEY = "sk-" + "ant-api03-" + "a1B2" * 10
FAKE_ADDRESS = "someone" + "@" + "gmail.com"


# --- this repo ---------------------------------------------------------------


def test_no_key_or_private_address_in_files_or_history():
    assert scan() == []


def test_the_course_spec_was_never_committed():
    names = git(ROOT, "ls-files").decode().splitlines() + list(names_in_history(ROOT).values())
    for name in names:
        folders, _, file = name.lower().rpartition("/")
        assert file not in {"requirements.md", "tasks.md"}, name
        assert "class-projects" not in folders, name


@pytest.mark.skipif(not SPEC.exists(), reason="the spec is only on the author's computer")
def test_our_files_do_not_copy_the_spec():
    """Seven words in a row is a copied phrase. The customer messages that it tells us to try are the agreed exception."""

    def plain(text):
        return " ".join(re.findall(r"[a-z0-9$#'_]+", text.lower()))

    def runs(text):
        words = text.split()
        return {" ".join(words[i : i + 7]) for i in range(len(words) - 6)}

    spec = set().union(*(runs(plain(path.read_text(encoding="utf-8"))) for path in SPEC.glob("*.md")))
    quotes = [turn.say for case in load_cases() if case.sample_query for s in case.sessions for turn in s.turns]
    quotes.append("how do I export data to CSV")  # for the search in Step 7
    for name in git(ROOT, "ls-files").decode().splitlines():
        if name.endswith((".md", ".yaml", ".py", ".txt")) and (ROOT / name).exists():
            text, _ = decode((ROOT / name).read_bytes())
            pieces = [plain(text)]
            for quote in quotes:
                pieces = [part for piece in pieces for part in piece.split(plain(quote))]
            assert set().union(*map(runs, pieces)) & spec == set(), name


def test_no_env_file_is_tracked():
    names = [name.rpartition("/")[2] for name in git(ROOT, "ls-files").decode().splitlines()]
    assert [name for name in names if name.startswith(".env")] == [".env.example"]


def test_the_example_env_file_holds_no_values():
    assert values_in_env(ROOT / ".env.example") == []


# --- does the scan really find things? ---------------------------------------


@pytest.fixture
def repo(tmp_path):
    """A throwaway git repo. Call it to commit files: repo("message", {"name": b"content"})."""

    # Ignore the reader's own git settings, such as signing every commit.
    env = os.environ | {"GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1"}

    def run(*args):
        subprocess.run(["git", *args], cwd=tmp_path, check=True, capture_output=True, env=env)

    def commit(message, files):
        for name, content in files.items():
            (tmp_path / name).write_bytes(content)
        run("add", "-A")
        run("commit", "--allow-empty", "-m", message)

    run("init")
    run("config", "user.name", "Test")
    run("config", "user.email", "test@example.com")
    commit.root = tmp_path
    return commit


def test_a_clean_repo_passes(repo):
    repo("first", {"a.txt": b"hello tom.reyes@example.com"})
    assert scan(repo.root) == []


def test_scan_finds_a_key_in_a_file(repo):
    repo("first", {"notes.txt": f"hello\nkey = {FAKE_KEY}".encode()})
    assert "notes.txt: line 2: Anthropic key" in scan(repo.root)


def test_scan_finds_a_key_in_a_file_that_was_deleted_again(repo):
    repo("first", {"notes.txt": FAKE_KEY.encode()})
    (repo.root / "notes.txt").unlink()
    repo("remove it", {})
    [problem] = scan(repo.root)
    assert problem.startswith("history: notes.txt") and problem.endswith("Anthropic key")


def test_scan_reads_every_line_of_a_commit_message(repo):
    repo(f"subject\n\nbody\n\nCo-Authored-By: A Friend <{FAKE_ADDRESS}>\n{FAKE_KEY}", {"a.txt": b"hello"})
    kinds = {problem.rsplit(": ", 1)[1] for problem in scan(repo.root)}
    assert kinds == {"Anthropic key", "an email address that is not on example.com"}


def test_scan_reads_logs_written_by_powershell(repo):
    utf16 = f"key {FAKE_KEY} from {FAKE_ADDRESS}\n".encode("utf-16")
    repo("first", {"log.txt": utf16, "mixed.txt": b"started as utf-8\n" + utf16})
    problems = scan(repo.root)
    for place in ("log.txt: line 1", "mixed.txt: line 2"):
        assert f"{place}: Anthropic key" in problems
        assert f"{place}: an email address that is not on example.com" in problems


def test_a_picture_only_counts_if_it_holds_a_key(repo):
    noise = b"\x89PNG\0\0" + FAKE_ADDRESS.encode() + b"\0"
    repo("first", {"quiet.png": noise, "loud.png": noise + FAKE_KEY.encode()})
    assert {problem.split(":")[0] for problem in scan(repo.root)} == {"loud.png", "history"}
    assert not any("quiet.png" in problem for problem in scan(repo.root))


def test_scan_finds_an_exact_copy_of_a_local_secret(repo):
    (repo.root / ".env").write_text("APP_PASSWORD=correct-horse\nMODEL=claude-haiku\n", encoding="utf-8")
    (repo.root / ".gitignore").write_text(".env", encoding="utf-8")
    repo("first", {"a.txt": b"we use claude-haiku", "b.txt": b"log in with correct-horse"})
    assert "b.txt: line 1: a value from .env" in scan(repo.root)
    assert not any("a.txt" in problem for problem in scan(repo.root))


@pytest.mark.parametrize(
    ("text", "problem"),
    [
        (FAKE_KEY, "Anthropic key"),
        ("sk-" + "proj-" + "aB3_-" * 10, "OpenAI key"),
        ("\\nhf" + "_" + "aB3d" * 9, "Hugging Face token"),
        ("gh" + "p_" + "a1B2" * 9, "GitHub token"),
        ("AKIA" + "ABCD1234" * 2, "AWS key"),
        ("-----BEGIN RSA " + "PRIVATE KEY-----", "Private key"),
        (FAKE_ADDRESS, "an email address that is not on example.com"),
    ],
)
def test_each_kind_of_problem_is_recognised(text, problem):
    assert problems_in(text.encode(), []) == [f"line 1: {problem}"]


@pytest.mark.parametrize(
    "text",
    [
        "ANTHROPIC_API_KEY=",
        "keys start with sk-ant-",
        "task-list-with-a-very-long-name-that-goes-on-and-on-2",
        "+@pytest.mark.parametrize(",
        "git clone git" + "@github.com:VinayakMokashi/supportorbit.git",
        "Tom.Reyes@mail.example.com",
    ],
)
def test_harmless_text_is_left_alone(text):
    assert problems_in(text.encode(), []) == []
