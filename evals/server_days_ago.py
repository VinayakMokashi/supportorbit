"""The program with the tools, as an eval case needs it: on another day, or with a lookup that fails on purpose.

For a visit that was days ago, "today" was another day. `play.py` starts this program with the number of days, with "works" or the
way in which the lookup fails, and with the file with the orders and tickets. It runs until the visits of that day are over.

However the lookup fails, a ticket can be opened as usual.
"""

import os
import sys
import time
from datetime import timedelta
from pathlib import Path

from supportorbit import mcp_server, support_system, tools

behind, lookup, system = timedelta(days=int(sys.argv[1])), sys.argv[2], Path(sys.argv[3])
real_today, real_lookup = support_system.today, tools.lookup_order


def down(order_id: str, customer_id: str | None, system: Path) -> dict:
    """Nobody can reach the company's system."""
    return real_lookup(order_id, customer_id, system / "not there")


def slow(*order) -> None:
    """The answer takes far longer than our app waits."""
    time.sleep(3600)


def gone(*order) -> None:
    """This program ends in the middle of the call."""
    os._exit(1)


for module in (mcp_server, support_system, tools):  # each of them looks it up under a name of its own
    module.today = lambda: real_today() - behind

if lookup == "works":
    # A tool that breaks down says the same as one that cannot be reached. For us it matters: this is a mistake in our own code.
    tools.UNAVAILABLE = tools.UNAVAILABLE | {"crashed": True}
else:
    tools.lookup_order = {"down": down, "slow": slow, "gone": gone}[lookup]

support_system.refresh(support_system.today(), system)
mcp_server.make_server(system).run()
