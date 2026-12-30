# SPDX-License-Identifier: GPL-2.0-or-later
"""V191. Exercise the event and completion callbacks installed on the alternate driver."""
from test_services import Replay
from test_startup_usb_client_gate import OWNER, TRACE
from test_startup_usb_client_queue import posted
from test_startup_usb_pair_owner import ACK, READY
from test_startup_usb_recovery_decision import DRIVER, PACKET, attach, row
from test_usb_replay import run, v


def exercise(r):
    attach(r)
    r.code.append((0xfe5720c0, 0xfe572108))
    for active in (True, False):
        r.store(OWNER, int(active))
        for index in (1, 2):
            func, obj, _ = row(r, index)
            token = 50+index if active else 60+index
            calls = [(READY, (83, 1), 0), *posted(r, PACKET, 5)] if active else []
            Replay.call(r, func, (obj, token), None, *calls)
            finish = [TRACE, (ACK, (83, 1), 0)] if active else []
            Replay.call(r, r.load(DRIVER+4), (r.load(DRIVER+8),), None, *finish)
            v.require(r.load(PACKET) == 5 and r.load(PACKET+4) == (token if active else 52),
                      "alternate event state")


if __name__ == "__main__":
    run("v191", exercise, [], "128 alternate event deliveries and 128 inactive comparisons")
