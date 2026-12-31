# SPDX-License-Identifier: GPL-2.0-or-later
"""V511–520. Run the second power callback inline and time the mask change."""
from pathlib import Path
import sys

from test_startup_usb_abort_review import (ACTIVE, IGNORED, LABEL, MASK, MEDIA, NEW, NODE,
                                           TAKEN, TICK, call, service)
from test_startup_usb_power_request import (ABORT, ALLOC, CHANGE, COPY, CURRENT, ENVELOPE, KEY,
                                            LOG, MAIL, MANAGER, POWER_TASK, PROPERTY, QUEUE, REGS,
                                            STATE, STAGES, UC_ARM_REG_LR, Replay, copy, dispatch,
                                            pause, pending, suspended, trigger, until, words)
from test_usb_replay import bundle, run, v, verify_v33

GUI_READY, GUI, RING, PARAM = 0x7384, 0x4b80, 0x1c7f0, 0x20800
ORDERS = ("first", "before", "between", "after")
GUI_LOG = (LOG, (133, 3), 0)


def begin(r, frame, alarm, first, ready):
    trigger(r, first, 128)
    service(r, 15412 if first else 15004, POWER_TASK, alarm)
    r.cpu.context_restore(frame)
    r.code.extend([(0xfe12b30c, 0xfe12b350), (0xfe13fb34, 0xfe13fb3a)])
    if not any(lo <= GUI_READY <= hi for lo, hi, _ in r.cpu.mem_regions()):
        r.cpu.mem_map(0x7000, 4096)
    r.store(GUI_READY, int(ready))
    until(r, r.cpu.reg_read(UC_ARM_REG_LR), 0xfe0f31a0, (LOG, (0, 5, None, None, 0), 0),
          (LOG, (140, 3, None, 128), 0))
    v.require(tuple(r.cpu.reg_read(reg) for reg in REGS[:3]) == (MEDIA, 0x8000, 1)
              and words(r, STATE, 2) == (1, 0x8000) and r.load(MASK) == 128
              and r.load(QUEUE+16) == 10, "new stage before timer mask update")


def interrupt(r, mask):
    # Relative time is supplied independently of CPU instruction count.
    saved = r.cpu.context_save()
    before = words(r, STATE, 2), words(r, QUEUE+16)
    r.store(CURRENT+4, 1)
    call(r, TICK, (409000000,))
    v.require(r.load(ACTIVE+4) == NODE, "alarm held")
    call(r, TICK, (1000000,), LABEL, IGNORED, (0xfe3f3e0c, (140, 22, None, mask), 0))
    r.store(CURRENT+4, 0)
    r.cpu.context_restore(saved)
    v.require(r.load(ACTIVE+4) == ACTIVE and r.load(MASK) == mask
              and before == (words(r, STATE, 2), words(r, QUEUE+16)), "no duplicate stage")


def post(r, entry, tracked=True):
    until(r, entry, 0xfe0f3124, (LOG, (0, 5, None, None, 1), 0),
          (LOG, (140, 3, None, 0x8000), 0), (ALLOC, (16,), CHANGE),
          (COPY, (CHANGE+12, None, 4), copy(r)), (NEW, (16,), ENVELOPE))
    v.require(words(r, CHANGE) == (1, KEY, 4, 0) and words(r, ENVELOPE) == (PROPERTY, 6, CHANGE, 16)
              and r.load(PROPERTY+28) == (ABORT if tracked else 0xffffffff)
              and r.load(STATE) == 2 and r.load(QUEUE+16) == 10 and not r.load(MAIL)
              and r.load(CURRENT) == POWER_TASK and suspended(r, MANAGER), "one property request")


def direct(r, frame, alarm, order, tracked=True):
    begin(r, frame, alarm, order == "first", False)
    event = words(r, PARAM, 3), r.load(GUI+12), r.load(GUI+40)
    if order == "before":
        interrupt(r, 128)
    until(r, 0xfe0f31a1, 0xfe12b34a, GUI_LOG)
    v.require(r.cpu.reg_read(REGS[0]) == 0x8000 and r.cpu.reg_read(REGS[1]) == 0,
              "immediate callback arguments")
    until(r, 0xfe12b34b, 0xfe0f31a4, LABEL, TAKEN)
    v.require(r.load(QUEUE+16) == 0x1000a and r.load(r.load(QUEUE+20)) == 1
              and words(r, STATE, 2) == (1, 0) and r.load(MASK) == 128
              and event == (words(r, PARAM, 3), r.load(GUI+12), r.load(GUI+40)),
              "inline completion queued before timer mask store")
    if order == "between":
        interrupt(r, 128)
    until(r, 0xfe0f31a5, 0xfe0f31a6)
    if order == "after":
        interrupt(r, 0x8000)
    v.require(r.load(MASK) == 0x8000 and r.load(ACTIVE+4) == ACTIVE, "timer accounted for")
    post(r, 0xfe0f31a7, tracked)


def trial(r, stage, order):
    worker, frame, alarm = pending(r, stage)
    direct(r, frame, alarm, order)
    pause(r)
    dispatch(r, worker)


def exercise(r):
    trial(r, "receive", "between")


def sweep(rom):
    for stage in STAGES:
        for order in ORDERS:
            trial(Replay(rom), stage, order)
            print("PASS: inline", stage, order, "timer mask", 32768 if order == "after" else 128,
                  "one stage completion")


if __name__ == "__main__":
    run("v520", exercise, [], "64 inline GUI completions before the timer mask store")
    sweep(bundle(Path(sys.argv[1]), Path(sys.argv[2]), verify_v33)[0])
