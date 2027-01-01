# SPDX-License-Identifier: GPL-2.0-or-later
"""V681–690. Read the native wait clock and program the actual alarm."""
from pathlib import Path
import sys

from unicorn import UC_HOOK_MEM_READ

import test_startup_usb_ipc_wait as sender
from test_services import Replay
from test_startup_reboot_clock import ALARM, CLOCK, TIMER, LINE, TICK, pulse, timestamp
from test_startup_reboot_timing import STAGES, VECTOR, bulk, page, save_waiter, until
from test_startup_worker import COUNTERS
from test_usb_replay import bundle, run, v, verify_v33

FINE = COUNTERS+0x10c
READ, WRITE = 0x80006f84, 0x80006e04
PATH = [(bulk.REARM, bulk.REARM+4), (READ, READ+4), (WRITE, WRITE+10), (0xfe0f7954, 0xfe0f7970),
        (0xfe0f784e, 0xfe0f7868), (0xfe0f786e, 0xfe0f78ca)]


def arm(r, stage, base, count):
    worker = sender.request(r, stage)
    sender.tail(r, "normal")
    sender.transmit(r, 0)
    previous = r.cpu.context_save()
    page(r, COUNTERS)
    r.code.extend(PATH)
    r.store(FINE, count)
    r.store(0x449c, 0)
    r.store(0x4498, TICK)
    r.store(VECTOR+8*TIMER, 0xfe0f786f)
    Replay.call(r, 0xfe0f7969, bulk.stamp(base), None)
    reads = []
    hook = r.cpu.hook_add(UC_HOOK_MEM_READ, lambda *args: reads.append(1), begin=FINE, end=FINE)
    try:
        fraction = (10000-count)*1000 if count else 0
        Replay.call(r, 0xfe0f784f, (), fraction)
        v.require(reads == [1], "fine counter positive control")
        r.cpu.context_restore(previous)
        until(r, sender.BEFORE+1, sender.SWITCH)
    finally:
        r.cpu.hook_del(hook)
    due = base+30000
    v.require(reads == [1] and timestamp(r, CLOCK) == bulk.stamp(base)
              and timestamp(r, ALARM) == timestamp(r, sender.POWER_TASK+52) == bulk.stamp(due)
              and r.load(bulk.HEAD) == sender.POWER_TASK+40, "native deadline")
    frame = r.cpu.context_save()
    sender.drain(r, worker)
    sender.send(r)
    return due, frame


def trial(r, stage, base, count):
    due, frame = arm(r, stage, base, count)
    waiter = save_waiter(r, frame)
    v.require(r.load(sender.CURRENT) == bulk.IDLE, "idle before clock")
    Replay.call(r, 0xfe0f7969, bulk.stamp(due-20), None)
    page(r, LINE)
    for addr in (0x44b0, 0x44b4, 0x549c):
        r.store(addr, r.load(0xfeeaa720+addr-0x4000))
    pulse(r, due-10)
    v.require(timestamp(r, ALARM) == bulk.stamp(due), "one tick early")
    pulse(r, due, waiter)
    following = bulk.RX_LIMIT if stage == "receive" else 0
    v.require(timestamp(r, ALARM) == bulk.stamp(following), "remaining alarm")
    until(r, waiter[0]+1, sender.AFTER)
    v.require(r.cpu.reg_read(sender.REGS[0]) == 9, "timeout at exact tick")
    sender.expire(r)
    return due


def exercise(r):
    trial(r, "header", 15410, 7000)


def sweep(rom):
    for stage in STAGES:
        for base, counts in ((15410, (7000, 5000, 1)), (15420, (0, 9999, 1)), (15990, (1,))):
            for count in counts:
                due = trial(Replay(rom), stage, base, count)
                print("PASS: native clock", stage, base, "counter", count, "timeout", due)


if __name__ == "__main__":
    run("v690", exercise, [], "64 native clock reads and alarm expirations on the exact tick")
    sweep(bundle(Path(sys.argv[1]), Path(sys.argv[2]), verify_v33)[0])
