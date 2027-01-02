# SPDX-License-Identifier: GPL-2.0-or-later
"""V1331–1340. Compare the channel's own notice with a later handler call."""
from collections import deque
from pathlib import Path
import sys

from unicorn.arm_const import UC_ARM_REG_PC

from test_services import REGS, Replay
from test_startup_usb_ack_samples import READ, RETURN, WORD
from test_startup_usb_channel_finish import PACKET, begin, consume, finish, irq
from test_startup_usb_scan_order import SECOND, arrival, idle
from test_usb_replay import bundle, run, v, verify_v33


def sample(t, packet, value, misses):
    t.begin(packet)
    if not value:
        t.access(irq.RECHECK+1, RETURN, READ, 24, 0, 0)
        t.tail(RETURN+1)
        return
    t.access(irq.RECHECK+1, irq.HANDLE, READ, 24, 0, irq.REPLY)
    for i in range(misses+1):
        entry = irq.HANDLE+1 if not i else 0xfe49b4e1
        prior = [(irq.LOG, (49, 1), 0)] if not i else []
        t.access(entry, 0xfe49b4e0, READ, 24, 0, irq.REPLY if i == misses else 0, *prior)
    for pc, target, reg, word in ((0xfe49b4e0, 0xfe49d180, 25, 12),
                                  (0xfe49d180, 0xfe49d18c, 26, 0),
                                  (0xfe49d18c, 0xfe49d198, 27, value),
                                  (0xfe49d198, 0xfe49d1a4, 28, 7)):
        t.access(pc+1, target, READ, reg, 0, word)
    t.access(0xfe49d1a5, irq.SELECT, irq.WRITE, 24, irq.REPLY, 0)
    t.tail(irq.SELECT+1)


def trial(r, early, pending, handler, values, misses):
    t = begin(r, 63, 0)
    initial = finish(t, 63, 0, pending, 0x20 | (irq.REPLY if early else 0))
    packets = [PACKET] if pending else []
    if handler:
        arrival(r)
        packets.append(SECOND)
    consume(r)
    v.require(r.load(irq.QUEUE+16) == 10+(len(packets) << 16)
              and len(packets) == len(values), "channel and handler notices")
    expected = 0x60005
    count = initial
    for packet, value in zip(packets, values):
        sample(t, packet, value, misses)
        if value:
            expected = 0x70000 | value
        count += 8+misses if value else 2
        v.require(r.load(WORD) == expected, "reply sample timing")
    idle(r)
    v.require(len(t.trace) == count == t.bus.interrupts and r.load(WORD) == expected
              and r.load(irq.DONE+8) == 1, "return to wait")
    return expected, count


def deadline(r, match, line):
    t = begin(r, 63, 0)
    finish(t, 63, 0, True, 0)
    consume(r)
    t.begin(PACKET)
    t.access(irq.RECHECK+1, irq.HANDLE, READ, 24, 0, irq.REPLY)
    irq.until(r, irq.HANDLE+1, 0xfe49b4c2, (irq.LOG, (49, 1), 0))
    v.require([r.cpu.reg_read(k) for k in REGS[:2]] == [irq.REPLY, 10000], "poll arguments")
    # Use checked register service returns for the long inner loop only.
    previous = r.code
    r.code = [(0xfe49b4c2, 0xfe49b4e8)]
    reads = min(10001, match)
    r.pending = deque(irq.sample(24, irq.REPLY if i == match else 0) for i in range(1, reads+1))
    r.cpu.ctl_remove_cache(0xfe49d116, 0xfe49d180)
    r.cpu.emu_start(0xfe49b4c3, 0xfe49d146, count=120000)
    r.code = previous
    late = match > 10001
    v.require(r.cpu.reg_read(UC_ARM_REG_PC) == 0xfe49d146 and not r.pending
              and r.cpu.reg_read(REGS[0]) == int(late), "last readiness test")
    r.store(r.load(0x5304), line << 16)
    if late and not line:
        irq.until(r, 0xfe49d147, RETURN, (0xfe3f3e0c, (49, 3), 0))
        outcome = "skip"
    else:
        irq.until(r, 0xfe49d147, 0xfe49d176, *([(irq.LOG, (49, 6), 0)] if late else []))
        outcome = "logged" if late else "ready"
    return reads, outcome


if __name__ == "__main__":
    run("v1340", irq.exercise, [], "64 vector checks before peer sample timing")
    rom = bundle(Path(sys.argv[1]), Path(sys.argv[2]), verify_v33)[0]
    for match in (10000, 10001, 10002):
        for line in (0, 1):
            print("PASS: deadline", match, line, *deadline(Replay(rom), match, line))
    for early in (0, 1):
        for pending in (0, 1):
            for handler in (0, 1):
                for mask in range(1 << (pending+handler)):
                    values = [10+i if mask & (1 << i) else 0 for i in range(pending+handler)]
                    for misses in ((0, 1, 4) if mask else (0,)):
                        result = trial(Replay(rom), early, pending, handler, values, misses)
                        print("PASS: peer", early, pending, handler, mask, misses, *result)
