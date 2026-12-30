# SPDX-License-Identifier: GPL-2.0-or-later
"""V112. Trace selector publication and the separate cleanup fields."""
from test_startup_usb_access_budget import DRIVER, LOG, REPORT
from test_startup_usb_selector_store import Replay, TABLE, seed, setup, state, watch
from test_usb_replay import run, v

CHOOSE, STRICT, RELEASE, CHECK = 0xfe310efa, 0xfe310f3c, 0xfe310f88, 0xfe310fa8
NOTE = (0xfe3f3e0c, (49, 22), 0)
ALTERNATE = (LOG, (49, 22), 0)


def exercise(r):
    setup(r)
    r.code = [(0xfe310ec2, 0xfe310fda), (0xfe49dcc8, 0xfe49dcce)]
    r.store(TABLE+24, 49)
    writes = []
    hook = watch(r, writes)
    try:
        for fn in (CHOOSE, STRICT):
            for gate, result in ((0, 2), (1, 1), (1, 2)):
                seed(r, (0, 0, 0, 2))
                r.store(TABLE+16, gate)
                r.store(DRIVER+28, result)
                calls = [(0xfe3dd880, (1,), 0), (0xfe49d8e4, (), 0)] if gate else []
                selected = result if gate else 1
                if selected == 2:
                    calls.append(NOTE)
                elif fn == STRICT:
                    calls.append((REPORT, (None, None, 0x198), 0))
                else:
                    calls.append(ALTERNATE)
                writes.clear()
                Replay.call(r, fn+1, (), None, *calls)
                stores = [e[3] for e in writes if e[1] == 0]
                expected = [selected, 1] if fn == CHOOSE and selected == 1 else [selected]
                alt = 1 if fn == CHOOSE and selected == 1 else 2
                v.require(stores == expected and state(r) == (selected, selected, 2*gate, alt),
                          "publication order")
                writes.clear()
                calls = [(0xfe3dd880, (0,), 0), (0xfe324536, (), 0)]
                if gate:
                    calls.append((0xfe49dc4c, (), 0))
                Replay.call(r, RELEASE+1, (), None, *calls)
                v.require(state(r) == (selected, 0, 2*gate, alt)
                          and all(e[1] for e in writes), "cleanup retained selector")
    finally:
        r.cpu.hook_del(hook)


if __name__ == "__main__":
    run("v112", exercise, [], "384 selector decisions and 384 cleanup paths")
