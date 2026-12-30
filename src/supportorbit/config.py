"""Settings, in one place."""

import os
from pathlib import Path

from dotenv import dotenv_values

ROOT = Path(__file__).resolve().parents[2]

AGENT_MODEL = "claude-haiku-5-5"
AGENT_EFFORT = "high"  # how hard the model thinks; measured in docs/steps/03-system-prompt.md
GRADER_MODEL = "claude-sonnet-5-6"  # used only to grade evals, never to talk to customers

# US dollars for the whole project. The agreed limit is $10; stopping earlier leaves room
# for calls that are already on their way.
WARN_AT = 7.00
STOP_AT = 9.50

# One fixed place for the whole project. Evals will keep their databases somewhere else, but
# the money they spend has to be counted here, or they would slip past the limit.
SPEND_DIR = ROOT / "var" / "spend"


def secret(name: str) -> str | None:
    """Read a secret from the environment, or else from `.env`.

    The value is handed to whoever needs it and never put into the environment, so no
    other program we start can pick it up.
    """
    return os.environ.get(name) or dotenv_values(ROOT / ".env").get(name) or None
