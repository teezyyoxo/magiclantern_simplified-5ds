# SPDX-License-Identifier: GPL-2.0-or-later
"""V162. Follow cold registration to the startup event including service errors."""
from test_startup_usb_boot_fields import registration, state, watch
from test_startup_usb_client_switch import LOG, segment
from test_startup_usb_line_selection import EVENT, OWNER, SEEN
from test_usb_replay import run, v

TAIL = 0xfe0f0bcc
END = 0xfe0f0c5e


def finish(r, pool, error):
    # Rebuild the translated block at the V106 stop boundary on each entry.
    r.cpu.ctl_remove_cache(TAIL, END+2)
    registration(r, pool)
    r.code.append((TAIL, END))
    calls = []
    for pc, args in ((0xfe418644, (66, 25, 4)), (0xfe416e5c, (66, 25, 4)),
                     (0xfe5dee48, (67, 25, None, 1, 4)), (0xfe0fc88e, (157, 25))):
        calls.append((pc, args, error))
        if error:
            calls.append((LOG, (139, 6, None, error), 0))
    calls.extend([(0xfe5dff96, (0xfe41491f, 3), 0), (0xfe41763a, (0xfe41491f, 4), 0),
                  (0xfe0f5ee4, (), 0), (EVENT, (r.load(OWNER), 0x4000), 0)])
    changes = []
    hook = watch(r, changes)
    try:
        segment(r, TAIL+1, END, calls)
    finally:
        r.cpu.hook_del(hook)
    v.require(r.load(SEEN) == 1 and not changes and state(r) == (0, 0, 0, 0), "event before selection")


def exercise(r):
    for pool in (False, True):
        for error in (0, 5):
            finish(r, pool, error)


if __name__ == "__main__":
    run("v162", exercise, [], "256 startup tails including 128 service error sequences and 256 event posts")
