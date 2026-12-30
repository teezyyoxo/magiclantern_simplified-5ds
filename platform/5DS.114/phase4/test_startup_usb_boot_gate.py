# SPDX-License-Identifier: GPL-2.0-or-later
"""V164. Separate status readback from selector publication on the cold gate."""
from test_services import Replay
from test_startup_usb_boot_fields import DRIVER, TABLE, registration, state, watch
from test_startup_usb_selector_choice import CHECK, LOG
from test_startup_usb_selector_store import seed
from test_usb_replay import run, v


def exercise(r):
    registration(r, False)
    r.code.extend([(CHECK, 0xfe310fda), (0xfe49dcc8, 0xfe49dcce)])
    changes = []
    hook = watch(r, changes)
    try:
        for gate in (0, 1, 2):
            r.store(TABLE+16, gate)
            for request in (0, 1, 2):
                seed(r, (0, 0, 0, 0))
                r.store(DRIVER+28, 2)
                changes.clear()
                if not gate:
                    Replay.call(r, CHECK+1, (request,), 1)
                    v.require(state(r) == (1, 1, 0, 0) and len(changes) == 2, "alternate")
                else:
                    service = (0xfe49dcce, (), 0) if request == 2 else (LOG, (49, 6), 0)
                    Replay.call(r, CHECK+1, (request,), 2, service)
                    v.require(state(r) == (0, 0, 2*int(request == 2), 0)
                              and not any(offset == 0 for _, offset, _, _ in changes), "status only")
    finally:
        r.cpu.hook_del(hook)


if __name__ == "__main__":
    run("v164", exercise, [], "576 status checks with 192 forced alternate publications")
