# SPDX-License-Identifier: GPL-2.0-or-later
"""V173. Complete the last handler and follow the sequence worker to exit."""
from test_startup_usb_final_worker import AFTER, LOCK, LOG, SEQ, UNLOCK, segment, state, terminal
from test_usb_replay import run, v

PORT = 0xd209f05c


def exercise(r):
    if not any(lo <= PORT <= hi for lo, hi, _ in r.cpu.mem_regions()):
        r.cpu.mem_map(PORT & ~4095, 4096)
    for value in (0, 0xa004):
        r.cpu.ctl_remove_cache(AFTER, 0xfe0f133a)
        terminal(r, int(bool(value)))
        r.code.append((0xfe0f153c, 0xfe0f1566))
        for pos in (PORT, PORT+40):
            r.store(pos, value)
        segment(r, AFTER+1, 0xfe0fcf2a, [LOCK, UNLOCK, LOCK, UNLOCK, (0xfe0f5db0, (), 0),
                                         (0xfe0f5dfa, (), 0), (0xfe52a552, (139,), 0),
                                         (LOG, (0, 5, None, 50), 0), (0xfe3f4468, (70,), 0),
                                         (0xfe3f4520, (SEQ,), 0)])
        v.require(r.load(PORT+40) == value|1 and r.load(PORT) == value|0x4000
                  and state(r) == (0, 0, 0, 0), "exit with selection unchanged")


if __name__ == "__main__":
    run("v173", exercise, [], "128 final worker exits with queue and sequence release")
