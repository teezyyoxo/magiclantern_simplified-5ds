# SPDX-License-Identifier: GPL-2.0-or-later
"""V172. Follow the final queue entry and distinguish the optional service."""
from test_services import REGS
from test_startup_usb_boot_rechoose import LOCK, RECEIVE, UNLOCK, WORKER, segment
from test_startup_usb_final_order import BITS, LOG, SEQ, complete, install, state
from test_usb_replay import run, v

FINAL, AFTER = 0xfe0f12d0, 0xfe0f1330


def terminal(r, optional):
    install(r)
    complete(r, BITS)
    r.code.append((FINAL, 0xfe0f133a))
    r.store(0x4534, optional)

    def receive(queue, dest, timeout):
        r.store(dest, 5)
        return 0

    r.cpu.reg_write(REGS[0], SEQ)
    calls = [(RECEIVE, (70, None, 0), receive), (LOG, (0, 5, None, 50, 5), 0), LOCK, UNLOCK,
             (LOG, (139, 22), 0), (0xfe27ecd8, (), 0),
             (0xfe466168, (r.load(0x4524), None, 4, 0), 0), (0xfe0f4e9c, (0,), 0)]
    if optional:
        calls.append((0xfe0f0402, (), 0))
    calls.extend([(0xfe0f1b7c, (), 0), (0xfe465566, (None, 0, 0xfe0f1283), 0),
                  (0xfe0f29c0, (), 0)])
    segment(r, WORKER+1, AFTER, calls)
    v.require(r.load(SEQ+28) == 6 and state(r) == (0, 0, 0, 0), "terminal handler")


def exercise(r):
    for option in (0, 1):
        terminal(r, option)


if __name__ == "__main__":
    run("v172", exercise, [], "128 terminal dispatches with both final branch settings")
