# SPDX-License-Identifier: GPL-2.0-or-later
"""V1221–1230. Compare the command 22 scan notice and the installed handler."""
from pathlib import Path
import sys

from unicorn.arm_const import UC_ARM_REG_LR, UC_ARM_REG_SP

from test_services import Replay, STACK, STOP
from test_startup_usb_flag_timing import SECOND
from test_startup_usb_gate_queue import RING
from test_startup_usb_handoff_callback import REGISTER, SCAN, exercise, setup
from test_startup_usb_handoff_receive import idle
from test_startup_usb_registered_irq import (ALLOC, BOARD, CLIENT, COMPLETE, CURRENT, DONE, ENTRY,
                                             FIRST, FREE, ISR, LINE, LOG, NEXT, Q, QUEUE, RECHECK,
                                             REPLY, USB_IRQ, VECTOR, WORKER, sample, until)
from test_usb_replay import bundle, run, v, verify_v33


def board(r):
    for page in (VECTOR & ~4095, (VECTOR+8*432-1) & ~4095, LINE-4096, LINE):
        if not any(lo <= page <= hi for lo, hi, _ in r.cpu.mem_regions()):
            r.cpu.mem_map(page, 4096)
    r.code.extend(BOARD)
    saved = r.cpu.context_save()
    until(r, 0xfe0f77f5, 0xfe0f7806)
    r.cpu.context_restore(saved)
    v.require(r.load(0x44d8) == 432 and not r.load(ENTRY), "board initialized")


def arrival(r):
    # Supply a call through the installed vector with the worker still active.
    saved = r.cpu.context_save()
    r.code.append((ISR, ISR+46))
    r.cpu.reg_write(UC_ARM_REG_SP, STACK-12288)
    r.cpu.reg_write(UC_ARM_REG_LR, STOP+1)
    until(r, r.load(ENTRY), STOP, (0xfe3f4440, (), 7), (LOG, (49, 1), 0),
          (ALLOC, (12,), SECOND), (0xfe3f3daa, (7,), 0))
    r.cpu.context_restore(saved)


def notices(r, kind, early, final, when):
    setup(r)
    board(r)
    calls = []
    for index in range(31):
        calls.extend([sample(index, {24: early, 25: kind}.get(index, 0)), (LOG, (49, 1), 0)])
    calls.append(sample(24, final))
    if final:
        calls.extend([(LOG, (49, 1), 0), (ALLOC, (12,), FIRST)])
    until(r, SCAN+1, REGISTER, *calls, (LOG, (49, 1), 0))
    v.require(not r.load(ENTRY) and r.load(QUEUE+16) == 10+(int(bool(final)) << 16),
              "scan notice before installation")
    until(r, REGISTER+1, COMPLETE)
    v.require(r.load(ENTRY) == ISR+1 and r.load(LINE+16) == USB_IRQ and not r.load(DONE+8),
              "vector installed before completion")
    if when == "before":
        arrival(r)
    until(r, COMPLETE+1, NEXT)
    if when == "after":
        arrival(r)
    packets = ([FIRST] if final else [])+([SECOND] if when != "none" else [])
    v.require(r.load(CURRENT) == WORKER and r.load(Q) == CLIENT and r.load(DONE+8) == 1
              and r.load(QUEUE+16) == 10+(len(packets)<<16), "completed with notices")
    for i, ptr in enumerate(packets):
        v.require(r.load(RING+4*(i+1)) == ptr and [r.load(ptr+j) for j in (0, 4, 8)] == [21, 0, 0],
                  "ordered notices without reply payload")
    return packets


def trial(r, kind, early, final, when):
    packets = notices(r, kind, early, final, when)
    for ptr in packets:
        until(r, NEXT+1, RECHECK, (FREE, (ptr,), 0))
        until(r, RECHECK+1, NEXT, sample(24, 0), sample(29, 0))
    idle(r)
    return len(packets)


if __name__ == "__main__":
    run("v1230", exercise, [], "64 setup scan comparisons across both flag observations")
    rom = bundle(Path(sys.argv[1]), Path(sys.argv[2]), verify_v33)[0]
    for kind in (1, 13):
        for early in (0, REPLY):
            for final in (0, REPLY):
                for when in ("none", "before", "after"):
                    n = trial(Replay(rom), kind, early, final, when)
                    print("PASS: notices", kind, int(bool(early)), int(bool(final)), when, n)
