# SPDX-License-Identifier: GPL-2.0-or-later
"""V253. Observe the scan decision in the live ten-slot driver queue."""
from test_startup_usb_flag_timing import ALLOC, FIRST, LOG, READ, REPLY
from test_startup_usb_gate_queue import RING
from test_startup_usb_handoff_decode import CURRENT, DONE, QUEUE, WORKER, until
from test_startup_usb_handoff_work import ACCESS, SCAN, setup
from test_usb_replay import run, v

REGISTER = 0xfe49ddda


def scan(r, first=0, final=0):
    setup(r)
    calls = []
    for index in range(31):
        calls.extend([(ACCESS, (READ, index, 0), first if index == 24 else 0),
                      (LOG, (49, 1), 0)])
    calls.append((ACCESS, (READ, 24, 0), final))
    pending = int(bool(final & REPLY))
    if pending:
        calls.extend([(LOG, (49, 1), 0), (ALLOC, (12,), FIRST)])
    until(r, SCAN+1, REGISTER, *calls, (LOG, (49, 1), 0))
    v.require(r.load(CURRENT) == WORKER and r.load(QUEUE+16) == 10+(pending << 16)
              and not r.load(DONE+8), "queue before registration")
    if pending:
        v.require(r.load(RING+4) == FIRST and [r.load(FIRST+i) for i in (0, 4, 8)] == [21, 0, 0],
                  "command 21 in next slot")


def exercise(r):
    for first in (0, REPLY):
        for final in (0, REPLY):
            scan(r, first, final)


if __name__ == "__main__":
    run("v253", exercise, [], "256 native queue comparisons between early and final register 24 samples")
