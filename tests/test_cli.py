import subprocess
import sys
import tomllib
from pathlib import Path

import pytest

from supportorbit.cli import main

ROOT = Path(__file__).resolve().parent.parent


def test_version_matches_the_project_file(capsys):
    declared = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))["project"]["version"]
    with pytest.raises(SystemExit) as stop:
        main(["--version"])
    assert stop.value.code == 0
    assert capsys.readouterr().out.strip() == f"supportorbit {declared}"


def test_whoever_starts_a_program_sees_our_log_but_not_that_of_the_libraries():
    """In a program of its own, because pytest has already set up the log of this one."""
    code = (
        "import logging; from supportorbit.config import show_log; show_log();"
        "logging.getLogger('supportorbit.agent').info('Opened ticket T-1011.'); logging.getLogger('httpx').info('Called something.')"
    )
    shown = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, timeout=30).stderr
    assert shown.endswith("INFO Opened ticket T-1011.\n") and len(shown.splitlines()) == 1


def test_without_arguments_it_explains_itself(capsys):
    assert main([]) == 0
    assert "usage: supportorbit" in capsys.readouterr().out
