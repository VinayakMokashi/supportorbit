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


def test_without_arguments_it_explains_itself(capsys):
    assert main([]) == 0
    assert "usage: supportorbit" in capsys.readouterr().out
