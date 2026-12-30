import pytest


@pytest.fixture(autouse=True)
def no_real_money(request, monkeypatch, tmp_path):
    """Only tests marked `live` may use the real API key and the real spend log."""
    if request.node.get_closest_marker("live"):
        return
    monkeypatch.setattr("supportorbit.spend.SPEND_DIR", tmp_path / "spend")
    monkeypatch.setattr("supportorbit.llm.secret", lambda name: None)
