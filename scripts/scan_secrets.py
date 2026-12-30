"""Look for keys and private email addresses before anything is pushed.

    uv run python scripts/scan_secrets.py

Reads the files git tracks, plus everything git has ever stored: each version
of each file, and each commit with its author and full message. A key that was
committed and later deleted is still public. Prints where a problem is, never
the secret itself. Exit code 1 means "do not push".
"""

import re
import subprocess
import sys
from collections.abc import Iterator
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

KEYS = {
    "Anthropic key": re.compile(r"sk-ant-[A-Za-z0-9_\-]{20,}"),
    "OpenAI key": re.compile(r"(?<![A-Za-z0-9])sk-(?!ant-)(?=[A-Za-z_\-]*\d)[A-Za-z0-9_\-]{32,}"),
    "Hugging Face token": re.compile(r"hf_[A-Za-z0-9]{30,}"),
    "GitHub token": re.compile(r"gh[pousr]_[A-Za-z0-9]{36,}|github_pat_[A-Za-z0-9_]{40,}"),
    "AWS key": re.compile(r"AKIA[0-9A-Z]{16}"),
    "Private key": re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
}
# The name must start with a letter or digit, or a Python decorator in a diff would match.
# The length limit keeps the search fast on very long lines.
EMAIL = re.compile(r"[A-Za-z0-9][A-Za-z0-9._%+\-]{0,63}@[A-Za-z0-9.\-]{1,253}\.[A-Za-z]{2,}")
# Made-up people use example.com. The others belong to git and GitHub, not to a person.
ALLOWED_EMAIL = re.compile(
    r"@(?:[a-z0-9\-]+\.)*example\.(?:com|org|net)$|@users\.noreply\.github\.com$"
    r"|^noreply@(?:anthropic|github)\.com$|^git@github\.com$",
    re.IGNORECASE,
)
SECRET_NAME = re.compile(r"KEY|TOKEN|SECRET|PASSWORD", re.IGNORECASE)


def values_in_env(path: Path) -> list[str]:
    """The real secrets on this machine, so an exact copy is caught whatever it looks like."""
    if not path.exists():
        return []
    values = []
    for line in path.read_text(encoding="utf-8-sig").splitlines():
        name, separator, value = line.partition("=")
        value = value.strip().strip("\"'")
        if separator and SECRET_NAME.search(name) and not name.strip().startswith("#") and len(value) >= 8:
            values.append(value)
    return values


def decode(data: bytes) -> tuple[str, bool]:
    """Turn bytes into text, and say whether they are really a picture or other binary file."""
    if data.startswith((b"\xff\xfe", b"\xfe\xff")):  # UTF-16, which PowerShell's ">" can write
        return data.decode("utf-16", errors="ignore"), False
    return data.decode("utf-8", errors="ignore"), b"\0" in data


def problems_in(data: bytes, known_secrets: list[str]) -> list[str]:
    """Name each kind of problem in a file or commit, without repeating the secret."""
    text, binary = decode(data)
    found = [name for name, pattern in KEYS.items() if pattern.search(text)]
    if any(secret in text for secret in known_secrets):
        found.append("a value from .env")
    # Random bytes in a picture often look like an address, so skip that rule there.
    if not binary and any(not ALLOWED_EMAIL.search(email) for email in EMAIL.findall(text)):
        found.append("an email address that is not on example.com")
    return found


def git(root: Path, *args: str, send: bytes = b"") -> bytes:
    return subprocess.run(["git", *args], cwd=root, input=send, capture_output=True, check=True).stdout


def names_in_history(root: Path) -> dict[str, str]:
    """Every object git has stored, with the file name it had (commits have none)."""
    lines = git(root, "-c", "core.quotePath=false", "rev-list", "--all", "--objects").decode("utf-8", "replace")
    return dict((line.split(" ", 1) + [""])[:2] for line in lines.splitlines())


def history(root: Path) -> Iterator[tuple[str, bytes]]:
    """Every version of every file, and every commit and tag, as raw bytes."""
    names = names_in_history(root)
    stream = git(root, "cat-file", "--batch", send="\n".join(names).encode() + b"\n") if names else b""
    position = 0
    while position < len(stream):
        end = stream.index(b"\n", position)
        object_id, kind, size = stream[position:end].decode().split()
        body = stream[end + 1 : end + 1 + int(size)]
        position = end + 1 + int(size) + 1
        if kind != "tree":
            yield f"history: {names[object_id] or kind} ({object_id[:7]})", body


def scan(root: Path = ROOT) -> list[str]:
    secrets = values_in_env(root / ".env")
    report = []
    for name in git(root, "ls-files", "-z").decode("utf-8", "replace").split("\0"):
        path = root / name
        if name and path.is_file():
            report += [f"{name}: {problem}" for problem in problems_in(path.read_bytes(), secrets)]
    for place, body in history(root):
        report += [f"{place}: {problem}" for problem in problems_in(body, secrets)]
    return report


if __name__ == "__main__":
    findings = scan()
    for finding in findings:
        print(finding)
    print(f"Key scan: {len(findings)} problem(s) found." if findings else "Key scan: clean.")
    sys.exit(1 if findings else 0)
