# SPDX-License-Identifier: GPL-2.0-or-later
"""V219. Distinguish alternate submission results from the callback owner gate."""
from test_services import Replay
from test_startup_usb_client_gate import OWNER
from test_startup_usb_sixth_enable import (CLOSE, LOG, OTHER, UPDATE, notify, posted)
from test_usb_replay import run, v


def exercise(r):
    notify(r)
    for active in (0, 1):
        r.store(OWNER, active)
        for result in (0, 5, 9):
            r.store(CLOSE, 0)
            tail = [(LOG, (50, 1, None, 0), 0), *posted(r, CLOSE, 3)] if active else []
            Replay.call(r, UPDATE+1, (), None, (0xfe4dd9d4, (2, OTHER, 0, 0, 0), result), *tail)
            v.require(r.load(CLOSE) == 3*active, "owner controls close")


if __name__ == "__main__":
    run("v219", exercise, [], "384 state callbacks with three submission results and both owner states")
