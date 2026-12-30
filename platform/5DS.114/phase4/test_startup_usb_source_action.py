# SPDX-License-Identifier: GPL-2.0-or-later
"""V174. Exercise the paired manager fields read before USB setup."""
from test_services import Replay
from test_startup_usb_access_budget import BLOCK, LOG, setup
from test_startup_usb_selector_store import state
from test_usb_replay import run, v

ACTIVE, SETTINGS = 0x9d58, 0x9e68
ROW, CONFIG = BLOCK+256, BLOCK+512
FIRST, SECOND, INDEX = 0xfe2d8b30, 0xfe2d8b5e, 0xfe2d8b8c
DECIDE, PREPARE = 0xfe2db110, 0xfe2db0a6
INFO = (LOG, (51, 1), 0)


def prepare(r):
    setup(r)
    if not any(lo <= ACTIVE <= hi for lo, hi, _ in r.cpu.mem_regions()):
        r.cpu.mem_map(0x9000, 4096)
    r.code.extend([(FIRST, INDEX+10), (DECIDE, 0xfe2db1b6), (0xfe39d73a, 0xfe39d742),
                   (0xfe3a089c, 0xfe3a08ba), (0xfe39f326, 0xfe39f358)])
    r.store(ACTIVE, ROW)
    r.store(SETTINGS, CONFIG)
    r.cpu.mem_write(ROW, bytes(160))
    r.cpu.mem_write(CONFIG, bytes(128))


def exercise(r):
    prepare(r)
    for idx in (1, 2, 3):
        r.store(ROW+48+4*idx, 10+idx)
        r.store(ROW+36+4*idx, 20+idx)
    for idx in (0, 1, 2, 3):
        r.store(ROW+132, idx)
        Replay.call(r, INDEX+1, (), idx)
        for entry, value in ((FIRST, 10+idx), (SECOND, 20+idx)):
            calls = [] if idx else [(LOG, (66, 3, None, 0), 0)]
            Replay.call(r, entry+1, (idx,), value if idx else 0, *calls)
    v.require(r.load(ACTIVE) == ROW and r.load(SETTINGS) == CONFIG, "record owners")


if __name__ == "__main__":
    run("v174", exercise, [], "768 manager input lookups across three rows and an unset row")
