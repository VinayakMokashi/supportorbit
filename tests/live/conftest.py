import pytest

from supportorbit.desk import open_desk
from supportorbit.kb.index import build_index, open_index


@pytest.fixture(scope="session")
def desk(tmp_path_factory):
    """Our desk with the real model and the real MCP server, but with a memory and a support system of its own.

    All live tests share it. So each test uses customers who do not appear in any other.
    """
    folder = tmp_path_factory.mktemp("desk")
    build_index(index_folder=folder / "index")
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr("supportorbit.desk.open_index", lambda: open_index(index_folder=folder / "index"))
        with open_desk(system=folder / "system.db", memory=folder / "memory.db") as desk:
            yield desk
