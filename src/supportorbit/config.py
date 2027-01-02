"""Settings, in one place."""

import logging
import os
from pathlib import Path

from dotenv import dotenv_values

ROOT = Path(__file__).resolve().parents[2]

AGENT_MODEL = "claude-haiku-5-5"
AGENT_EFFORT = "high"  # how hard the model thinks; measured in docs/steps/03-system-prompt.md
GRADER_MODEL = "claude-sonnet-5-6"  # used only to grade evals, never to talk to customers
EMBEDDING_MODEL = "BAAI/bge-small-en-v1.5"  # for search; free, runs on this computer. After a change, run `ingest`

# US dollars for the whole project. The agreed limit is $15 (until Step 28: $10); stopping earlier leaves room
# for calls that are already on their way.
WARN_AT = 12.00  # the plan ends at about $11.70, so from here on, it costs more than planned
STOP_AT = 14.90  # ten cents are enough for that, because one call costs less than one cent

# Everything the app writes while it runs. Not in git. The index and the model can be made
# again at any time, but not the spend folder: it holds the costs that are not in the ledger yet.
VAR_DIR = ROOT / "var"
INDEX_DIR = VAR_DIR / "chroma"
MODEL_DIR = VAR_DIR / "models"
SUPPORT_SYSTEM = VAR_DIR / "support_system.db"  # the made-up company's orders and tickets
MEMORY = VAR_DIR / "memory.db"  # what the agent remembers
APP_DB = VAR_DIR / "supportorbit.db"  # answers and search results that can be used again, and what happened in each conversation
TRACE_DIR = VAR_DIR / "traces"  # the conversations that somebody wants to read

# One fixed place for the whole project. Evals will keep their databases somewhere else, but
# the money they spend has to be counted here, or they would slip past the limit.
SPEND_DIR = VAR_DIR / "spend"


def show_log() -> None:
    """Whoever starts one of our programs gets to see when a person has to take over, and why."""
    logging.basicConfig(format="%(asctime)s %(levelname)s %(message)s", datefmt="%H:%M:%S")
    logging.getLogger("supportorbit").setLevel(logging.INFO)  # not those of the libraries: they write a line for every call


def secret(name: str) -> str | None:
    """Read a secret from the environment, or else from `.env`.

    The value is handed to whoever needs it and never put into the environment, so no
    other program we start can pick it up.
    """
    return os.environ.get(name) or dotenv_values(ROOT / ".env").get(name) or None
