# SPDX-License-Identifier: GPL-2.0-or-later
"""V169. Follow stage four to the next callback registration."""
from test_startup_usb_access_budget import BLOCK, REPORT
from test_startup_usb_boot_rechoose import HANDLER, LOG, SEQ, USB, advance, segment, state
from test_usb_replay import run, v

CALLBACKS = 0xfe0f127c


def stage(r, result, buffer):
    r.cpu.ctl_remove_cache(HANDLER, 0xfe0f1282)
    advance(r, USB)
    r.code.append((HANDLER, 0xfe0f1282))
    calls = [(LOG, (139, 3), 0), (0xfe60b13c, (14, 25, 0xfe0f15bd, 4096), result)]
    if result:
        calls.append((LOG, (139, 6, None, result), 0))
    calls.extend((pc, (), 0) for pc in (0xfe50ca8e, 0xfe5b9684, 0xfe417446, 0xfe5dfbbc))
    calls.append((0xfe464784, (139, 0x70800), buffer))
    if not buffer:
        calls.append((REPORT, (None, None, 0x4fa), 0))
    calls.extend([(0xfe45e938, (buffer, 0x70800), 0), (0xfe2d1926, (), 0),
                  (0xfe2d1730, (0xfd7a0000,), 0), (0xfe594fbe, (18,), 0),
                  (0xfe12b23c, (0xfe0f15bd, 0x8000, 131, 23, 24), 0),
                  (0xfe52aa06, (82, 25, 0, 0), 0), (0xfe5712b0, (), 0)])
    segment(r, 0xfe0fceed, CALLBACKS, calls)
    v.require(r.load(SEQ+32) == 0x209000 and state(r) == (0, 0, 0, 0), "stage five pending")


def exercise(r):
    for result in (0, 1):
        for buffer in (BLOCK, 0):
            stage(r, result, buffer)


if __name__ == "__main__":
    run("v169", exercise, [], "256 stage four handlers and 128 allocation reports before callback setup")
