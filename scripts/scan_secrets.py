"""Look for keys and private email addresses before anything is pushed.

    uv run python scripts/scan_secrets.py

Checks every file git tracks, plus every line ever added in the history,
because a key that was committed and later deleted is still public. Prints
where a problem is, never the secret itself. Exit code 1 means "do not push".
"""

import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

PATTERNS = {
    "Anthropic key": re.compile(r"sk-ant-[A-Za-z0-9_\-]{20,}"),
    "Hugging Face token": re.compile(r"\bhf_[A-Za-z0-9]{30,}"),
    "GitHub token": re.compile(r"\b(?:gh[pousr]_[A-Za-z0-9]{36,}|github_pat_[A-Za-z0-9_]{40,})"),
    "OpenAI key": re.compile(r"\bsk-(?:proj-)?[A-Za-z0-9]{32,}"),
    "AWS key": re.compile(r"\bAKIA[0-9A-Z]{16}\b"),
    "Private key": re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
}
# The name must start with a letter or digit, or a Python decorator in a diff would match.
EMAIL = re.compile(r"[A-Za-z0-9][A-Za-z0-9._%+\-]*@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}")
# Made-up people use example.com. The other two belong to commit messages.
ALLOWED_EMAIL = re.compile(
    r"@(?:[a-z0-9\-]+\.)*example\.(?:com|org|net)$|@users\.noreply\.github\.com$|^noreply@anthropic\.com$",
    re.IGNORECASE,
)


def values_in_env(path: Path = ROOT / ".env") -> list[str]:
    """The real secrets on this machine, so an exact copy is caught whatever it looks like."""
    if not path.exists():
        return []
    values = []
    for line in path.read_text(encoding="utf-8-sig").splitlines():
        name, separator, value = line.partition("=")
        value = value.strip().strip("\"'")
        if separator and not name.strip().startswith("#") and len(value) >= 12:
            values.append(value)
    return values


def problems_in(text: str, known_secrets: list[str]) -> list[str]:
    """Name each kind of problem found in a piece of text, without repeating the secret."""
    found = [name for name, pattern in PATTERNS.items() if pattern.search(text)]
    if any(secret in text for secret in known_secrets):
        found.append("A value from .env")
    if any(not ALLOWED_EMAIL.search(email) for email in EMAIL.findall(text)):
        found.append("Email address that is not on example.com")
    return found


def git(*args: str) -> str:
    result = subprocess.run(
        ["git", *args], cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace", check=True
    )
    return result.stdout


def scan() -> list[str]:
    secrets = values_in_env()
    report = []
    for name in git("ls-files").splitlines():
        path = ROOT / name
        if not path.is_file():
            continue
        text = path.read_bytes().decode("utf-8", errors="ignore")
        for number, line in enumerate(text.splitlines(), 1):
            report += [f"{name}:{number}: {problem}" for problem in problems_in(line, secrets)]

    commit = "?"
    for line in git("log", "--all", "-p", "--no-color", "--format=commit %h%n+%an <%ae>%n+%cn <%ce>%n+%B").splitlines():
        if line.startswith("commit "):
            commit = line.split()[1]
        elif line.startswith("+"):
            report += [f"history, commit {commit}: {problem}" for problem in problems_in(line, secrets)]
    return sorted(set(report))


if __name__ == "__main__":
    findings = scan()
    for finding in findings:
        print(finding)
    print(f"Key scan: {len(findings)} problem(s) found." if findings else "Key scan: clean.")
    sys.exit(1 if findings else 0)
