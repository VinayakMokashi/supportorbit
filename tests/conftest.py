from datetime import date

import pytest

from tests.fakes import START, Clock, FakeClient, FakeTools, fake_embedding, words


@pytest.fixture(autouse=True)
def no_real_money(request, monkeypatch, tmp_path):
    """Only tests marked `live` may use the real API key and the real spend log."""
    if request.node.get_closest_marker("live"):
        return
    monkeypatch.setattr("supportorbit.spend.SPEND_DIR", tmp_path / "spend")
    monkeypatch.setattr("supportorbit.config.dotenv_values", lambda file: {})
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)


@pytest.fixture
def fake_model(monkeypatch):
    """Instead of the search model. Enough to test everything around it, and fast."""
    monkeypatch.setattr("supportorbit.kb.index.embed", lambda texts: [fake_embedding(text) for text in texts])
    monkeypatch.setattr("supportorbit.kb.index.fits", lambda text: "far too long" not in text)


@pytest.fixture
def kb(tmp_path):
    """Two small articles, one of which has to be cut in two. Call it to write another one."""

    def write(number: int, text: str) -> None:
        header = f"---\nid: KB-{number:02d}\ntitle: Article {number}\ncategory: Data\n---\n\n"
        (tmp_path / "kb" / f"kb-{number:02d}-test.md").write_text(header + text, encoding="utf-8")

    (tmp_path / "kb").mkdir()
    write(1, "Short.")
    write(2, f"Long.\n\n## First\n\n{words(200)}\n\n## Second\n\n{words(200)}")
    write.folder, write.index = tmp_path / "kb", tmp_path / "index"
    return write


@pytest.fixture
def desk(fake_model, kb, tmp_path):
    """Our desk, with a clock that we can turn (`desk.clock.now`) and a model that says what we want (`desk.says`)."""
    # Not at the top: this loads the library for Claude, which takes seconds, and many tests do without.
    from supportorbit.desk import Desk
    from supportorbit.kb.index import build_index, open_index
    from supportorbit.llm import LLM
    from supportorbit.memory import Memory
    from supportorbit.synthetic import load

    build_index(kb.folder, kb.index)
    memory = Memory(tmp_path / "memory.db")
    for customer in load(date(2026, 12, 31)).customers:
        memory.add_customer(customer)

    class TestDesk(Desk):
        model = FakeClient()

        def says(self, *answers):
            self.model.answers += answers

    return TestDesk(open_index(kb.folder, kb.index), LLM(TestDesk.model), FakeTools(), memory, Clock(START))
