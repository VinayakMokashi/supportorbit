import pytest

from supportorbit.desk import open_desk
from supportorbit.kb.index import build_index, open_index


@pytest.fixture(scope="session")
def index(tmp_path_factory):
    """Every desk in the live tests searches in this index, and not in the one of the app."""
    folder = tmp_path_factory.mktemp("index")
    build_index(index_folder=folder)
    index = open_index(index_folder=folder)
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr("supportorbit.desk.open_index", lambda: index)
        yield index


@pytest.fixture(scope="session")
def desk(index, tmp_path_factory):
    """Our desk with the real model and the real MCP server, but with a memory and a support system of its own.

    The live tests share it. So each test uses customers who do not appear in any other.
    """
    folder = tmp_path_factory.mktemp("desk")
    with open_desk(system=folder / "system.db", memory=folder / "memory.db", cache=folder / "cache.db") as desk:
        yield desk
