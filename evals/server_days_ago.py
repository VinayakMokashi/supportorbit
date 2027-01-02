"""The program with the tools, for a visit that was days ago: on that day, "today" was another one.

`play.py` starts it with the number of days and the file with the orders and tickets. It runs until the visits of that day are over.
"""

import sys
from datetime import timedelta
from pathlib import Path

from supportorbit import mcp_server, support_system, tools

real_today = support_system.today
behind, system = timedelta(days=int(sys.argv[1])), Path(sys.argv[2])
for module in (mcp_server, support_system, tools):  # each of them looks it up under a name of its own
    module.today = lambda: real_today() - behind

support_system.refresh(support_system.today(), system)
mcp_server.make_server(system).run()
