"""Our documents point to each other a lot. Every link has to lead to a file that exists."""

import re

from supportorbit.config import ROOT


def dead_links(file) -> list[str]:
    text = re.sub(r"```.*?```|`[^`\n]*`", "", file.read_text(encoding="utf-8"), flags=re.S)  # code is not a link
    links = re.findall(r"\]\(([^)#\s]+)", text)
    return [link for link in links if "://" not in link and not (file.parent / link).exists()]


def test_every_link_leads_to_a_file():
    files = [*ROOT.glob("*.md"), *(file for folder in ("docs", "data", "evals") for file in (ROOT / folder).rglob("*.md"))]
    assert len(files) > 30
    assert {file.relative_to(ROOT).as_posix(): dead for file in files if (dead := dead_links(file))} == {}


def test_a_dead_link_is_found(tmp_path):
    (tmp_path / "here.md").write_text("[a](here.md) [b](gone.md#part) [c](https://example.com/x) `[d](code.md)`", encoding="utf-8")
    assert dead_links(tmp_path / "here.md") == ["gone.md"]
