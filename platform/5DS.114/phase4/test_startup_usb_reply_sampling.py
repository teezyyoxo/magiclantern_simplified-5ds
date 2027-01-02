# SPDX-License-Identifier: GPL-2.0-or-later
"""V1231–1240. Decode two pending command 21 notices on the same worker."""
from itertools import product
from pathlib import Path
import sys

from unicorn import UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_LR, UC_ARM_REG_SP

import test_startup_usb_registered_irq as irq
from test_services import Replay
from test_startup_usb_callback_recovery import INSTALLED, RECORD, ROUTE, TRACE
from test_startup_usb_client_queue import posted
from test_startup_usb_handoff_empty import MESSAGE, order
from test_startup_usb_handoff_reply import CALLBACK, PACK, SWITCH_BRANCH
from test_startup_usb_handoff_timing import DECODE, release
from test_startup_usb_scan_order import (CLIENT, CURRENT, DONE, FREE, LOG, NEXT, Q, QUEUE, RECHECK,
                                         REPLY, WORKER, idle, notices, sample, until)
from test_usb_replay import bundle, run, v, verify_v33


def pair(r, scanned, when):
    frames = []

    def capture(cpu, *_):
        if r.load(CURRENT) == WORKER and r.load(Q) == CLIENT and r.load(RECORD+36) == 1:
            frames.append(cpu.context_save())

    token = r.cpu.hook_add(UC_HOOK_CODE, capture, begin=SWITCH_BRANCH, end=SWITCH_BRANCH)
    try:
        packets = notices(r, scanned, REPLY, REPLY, when)
    finally:
        r.cpu.hook_del(token)
    v.require(len(frames) == 1 and len(packets) == 2 and not r.load(RECORD+60), "waiting client")
    r.code.extend([(ROUTE, ROUTE+36), (INSTALLED, 0xfe5721c2), (0xfe2dcfc8, 0xfe2dcfd4),
                   (0xfe31161e, 0xfe311624), (irq.HANDLE, 0xfe49d236)])
    return frames[0], packets


def service(r, ptr, value, messages, events):
    until(r, NEXT+1, RECHECK, (FREE, (ptr,), 0))
    if value == 0:
        until(r, RECHECK+1, NEXT, sample(24, 0), sample(29, 0))
        return

    def ack(*args):
        events.append("ack")
        return 0

    r.store(irq.PIN, 1 << 16)
    until(r, RECHECK+1, irq.HANDLE, sample(24, REPLY))
    until(r, irq.HANDLE+1, irq.SELECT, TRACE, (irq.OWNER, (), irq.PIN),
          sample(24, REPLY), sample(25, value), *(sample(i, 0) for i in (26, 27, 28)),
          (irq.ACCESS, (irq.WRITE, 24, REPLY), ack))
    if value == 13:
        until(r, irq.SELECT+1, NEXT, TRACE, (0xfe3f3e0c, (50, 3), 0), sample(29, 0))
    else:
        until(r, irq.SELECT+1, PACK, (LOG, (50, 3), 0))
        address = MESSAGE+64*len(messages)
        calls = posted(r, address, 10)
        until(r, PACK+1, NEXT, *calls[:3], calls[-1], sample(29, 0))
        messages.append(address)
        v.require(r.load(address) == 10, "message 10")


def trial(r, scanned, when, values):
    client, packets = pair(r, scanned, when)
    events, messages, expected = [], [], []
    for target in (CALLBACK, INSTALLED):
        r.cpu.hook_add(UC_HOOK_CODE, lambda cpu, pc, *_: events.append(pc), begin=target, end=target)
    count = 0
    for ptr, value in zip(packets, values):
        if value:
            expected.extend(["ack", CALLBACK if value == 1 else INSTALLED])
            count = count+1 if value == 1 else 0
        service(r, ptr, value, messages, events)
        v.require(events == expected and r.load(RECORD+60) == count and r.load(DONE+8) == 1
                  and r.load(CURRENT) == WORKER, "acknowledge then dispatch")
    v.require(r.load(QUEUE+16) == 10 and r.load(Q+16) == 16+(int(len(messages) == 2)<<16),
              "one direct handoff before buffering")
    if not messages:
        idle(r)
    else:
        order(r, WORKER, CLIENT)
        until(r, NEXT+1, irq.SWITCH)
        v.require(r.load(CURRENT) == CLIENT and r.load(QUEUE) == WORKER, "client selected")
        r.cpu.context_restore(client)
        until(r, r.cpu.reg_read(UC_ARM_REG_LR), DECODE, *release(r, messages[0]))
        v.require(r.load(r.cpu.reg_read(UC_ARM_REG_SP)+96) == 10 and r.load(messages[0]) == 0xa5a5a5a5
                  and (len(messages) == 1 or r.load(messages[1]) == 10), "first copy survives")
    return len(events)//2, len(messages), count


if __name__ == "__main__":
    run("v1240", irq.exercise, [], "64 board limit controls before paired reads")
    rom = bundle(Path(sys.argv[1]), Path(sys.argv[2]), verify_v33)[0]
    for scanned, when in product((1, 13), ("before", "after")):
        for values in product((0, 1, 13), repeat=2):
            result = trial(Replay(rom), scanned, when, values)
            print("PASS: sampled", scanned, when, *values, *result)
