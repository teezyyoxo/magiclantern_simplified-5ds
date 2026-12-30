# SPDX-License-Identifier: GPL-2.0-or-later
"""V114. Retire the real marked object before the queued client reopen."""
from test_startup_usb_client_gate import DECODE, receive, segment
from test_startup_usb_resume_sources import DEFAULTS, slots
from test_startup_usb_selector_restore import BLOCK, PACKET, RECORD, close, prepare
from test_usb_replay import run, v


def retire(r, target):
    prepare(r, target)
    r.store(RECORD, 0)
    r.code.extend([(0xfe571dfa, 0xfe571e4c), (0xfe571b66, 0xfe571b84),
                   (0xfe572f0c, 0xfe572f1c)])
    freed = []

    def release(ptr):
        v.require(not r.load(ptr+80) and slots(r) == DEFAULTS, "retired before release")
        freed.append(ptr)
        r.cpu.mem_write(ptr, bytes([0xa5])*84)
        return 0

    close(r, target, [(0xfe49b83a, (42,), 0), (0xfe3111ee, (42, 1), 0),
                      (0xfe326604, (94,), 0), (0xfe30627a, (96,), 0), (0xfe326f0e, (92,), 0),
                      (0xfe326cce, (), 0), (0xfe3f4520, (BLOCK,), release),
                      (0xfe3f3dc0, (90, 1), 0), (0xfe3f43e0, (90,), 0)])
    v.require(freed == [BLOCK] and r.load(RECORD+96) == 1 and not r.load(RECORD+4)
              and r.load(RECORD+36) == int(bool(target)), "close state")


def exercise(r):
    for target in (0, 1, 2):
        retire(r, target)
        if target == 2:
            receive(r, 2)
            segment(r, DECODE+1, 0xfe57233a, [])
            v.require(r.load(BLOCK+80) == 0xa5a5a5a5 and r.load(PACKET) == 0xa5a5a5a5,
                      "reopen without prior marker")


if __name__ == "__main__":
    run("v114", exercise, [], "192 complete teardowns and 64 consumed reopen packets")
