# SPDX-License-Identifier: GPL-2.0-or-later
"""V131. Exercise the alternate state edges through the installed event table."""
from test_services import Replay
from test_startup_usb_access_budget import LOG, setup
from test_startup_usb_client_queue import ALT
from test_usb_replay import run, v

SLOTS, ROWS = 0x5e378, 0xfea3e7e4
CLIENT = 0xfe572995
TRACE = (LOG, (49, 1), 0)


def prepare(r):
    setup(r)
    if not any(lo <= SLOTS <= hi for lo, hi, _ in r.cpu.mem_regions()):
        r.cpu.mem_map(SLOTS & ~4095, 4096)
    r.code = [(0xfe4de0d6, 0xfe4de0d8), (0xfe4de208, 0xfe4de244),
              (0xfe324146, 0xfe32417e), (0xfe32468e, 0xfe3246e6)]
    r.store(SLOTS+16, 112)
    r.store(ALT+28, 49)
    for i, fn in enumerate((0xfe4de209, 0xfe4de215, 0xfe4de221, 0xfe4de22d, 0xfe4de239)):
        v.require(not r.load(ROWS+8*i) and r.load(ROWS+8*i+4) == fn, "event table entry")


def exercise(r):
    prepare(r)
    for initial in (0, 1):
        r.store(ALT+4, initial)
        Replay.call(r, 0xfe324147, (CLIENT, 92), 0, (CLIENT-1, (92, initial), 0))
        for i in (0, 0, 1, 1, 0, 1):
            level = 1-i
            changed = r.load(ALT+4) != level
            notify = [(CLIENT-1, (92, level), 0)] if changed else []
            Replay.call(r, r.load(ROWS+8*i+4), (), 112, TRACE, *notify)
            v.require(r.load(ALT+4) == level, "edge state")


if __name__ == "__main__":
    run("v131", exercise, [], "768 alternate state events and 128 immediate registrations")
