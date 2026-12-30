# SPDX-License-Identifier: GPL-2.0-or-later
"""V80. Check the USB scan, interrupt notification and deferred reply read."""
from collections import deque
from pathlib import Path
import sys

from unicorn import UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_LR, UC_ARM_REG_PC, UC_ARM_REG_SP

from test_services import REGS, Replay, STACK, STOP
from test_startup_usb_access_budget import DRIVER, LOG, READ, WRITE, accesses, setup
from test_startup_usb_bus_worker import segment
from test_startup_usb_dispatch import DONE, FREE, GIVE, NEXT, QUEUE, RECEIVE, SIGNAL
from test_startup_usb_flag_owners import BOTH, REPLY, READY
from test_startup_usb_status import ACCESS, NATIVE, PIN, POLL
from test_usb_replay import bundle, run, v, verify_v33

SCAN, ISR, SEND = 0xfe49ddfe, 0xfe49d0c4, 0xfe49d088
INIT, ALLOC, POST = 0xfe49dd82, 0xfe3f4508, 0xfe3f4490
FIRST, SECOND = 0x385100, 0x385120
CODE = [*NATIVE, (INIT, 0xfe49ddf0), (SCAN, 0xfe49de54), (SEND, 0xfe49d0f2),
        (0xfe49ce90, 0xfe49cf16), (0xfe49d116, 0xfe49d236), (0xfe49d34a, 0xfe49d5a2)]


def configure(r):
    setup(r)
    for page in (0xd2050000, 0xd4013000):
        if not any(lo <= page <= hi for lo, hi, _ in r.cpu.mem_regions()):
            r.cpu.mem_map(page, 4096)
    for i, value in ((20, DONE), (24, QUEUE), (44, 0), (48, FIRST+512)):
        r.store(DRIVER+i, value)
    r.code = CODE.copy()


def post(r, fifo, address):
    def send(handle, packet):
        v.require([r.load(packet+i) for i in (0, 4, 8)] == [21, 0, 0], "reply notice")
        fifo.append(packet)
        return 0
    return [(ALLOC, (12,), address), (POST, (QUEUE, address), send)]


def scan(r, early, late):
    fifo = deque()
    calls = [(0xfe52a4cc, (49,), 0), (0xfe3f4440, (), 0), (0xfe3f4448, (), 0),
             (ACCESS, (WRITE, 10, 8), 0), (ACCESS, (WRITE, 8, 0x2001), 0),
             (0xfe3f4440, (), 0), (0xfe3f4448, (), 0)]
    for index in range(31):
        calls.extend([(ACCESS, (READ, index, 0), early if index == 24 else 0),
                      (LOG, (0, 1), 0)])
    calls.append((ACCESS, (READ, 24, 0), late))
    if late & REPLY:
        calls.extend([(LOG, (0, 1), 0), *post(r, fifo, FIRST)])
    calls.extend([(LOG, (0, 1), 0), (0xfe3f4378, (None, 170, ISR+1, 0), 0), (GIVE, (DONE,), 0)])
    Replay.call(r, INIT+1, (), 0, *calls, limit=4000)
    v.require(list(fifo) == ([FIRST] if late & REPLY else []), "scan uses final sample")


def overlap(r, later):
    fifo = deque()
    cpu = r.cpu
    cpu.reg_write(UC_ARM_REG_SP, STACK-4096)
    cpu.reg_write(UC_ARM_REG_LR, STOP | 1)

    def take(handle, dest, timeout):
        r.store(dest, fifo.popleft())
        return 0

    def receive(packet):
        return [(RECEIVE, (QUEUE, None, 0), take), (FREE, (packet,), 0)]

    fifo.append(FIRST)
    r.store(FIRST, 26)
    r.store(FIRST+4, 0)
    r.store(FIRST+8, 0)
    transfer = [(ACCESS, (op, reg-0x81, value), result)
                for op, reg, value, result in accesses(2, 0)]
    # Suspend after the command writes and before the reply poll.
    segment(r, 0xfe49d34b, 0xfe49c764, [
        *receive(FIRST), (PIN, (0xd20b0028,), 1), *transfer[:6]])
    saved = cpu.context_save()
    Replay.call(r, ISR+1, (), 0, (0xfe3f4440, (), 7), (LOG, (0, 1), 0),
                *post(r, fifo, SECOND), (0xfe3f3daa, (7,), 0))
    cpu.context_restore(saved)
    segment(r, 0xfe49c765, NEXT, [*transfer[6:], (SIGNAL, (DONE,), 0)])
    v.require(list(fifo) == [SECOND] and r.load(DRIVER+28) == 2, "status finishes first")
    segment(r, NEXT+1, 0xfe49d358, [])
    calls = [*receive(SECOND), (ACCESS, (READ, 24, 0), later)]
    if later & REPLY:
        calls.extend([(LOG, (0, 1), 0), (0xfe310cac, (), 0xd20b0028),
                      (PIN, (0xd20b0028,), 1), (ACCESS, (READ, 24, 0), REPLY),
                      *((ACCESS, (READ, n, 0), 2 if n == 25 else 0) for n in range(25, 29)),
                      (ACCESS, (WRITE, 24, REPLY), 0)])
    calls.append((ACCESS, (READ, 29, 0), 0))
    segment(r, 0xfe49d359, NEXT, calls)
    v.require(not fifo and r.load(DRIVER+28) == 2, "notice consumed")


def exercise(r):
    configure(r)
    for early in (READY, REPLY):
        for late in (0, REPLY, READY, BOTH):
            scan(r, early, late)
    for later in (0, READY, REPLY, BOTH):
        overlap(r, later)


def limits(rom):
    # Count every real loop iteration, with one service hook per read.
    r = Replay(rom)
    cpu = r.cpu
    cpu.hook_del(r.step_hook)

    def read(cpu, pc, size, data):
        nonlocal count
        v.require(tuple(cpu.reg_read(x) for x in REGS[:3]) == (READ, 24, 0), "flag read")
        count += 1
        cpu.reg_write(REGS[0], mask if count == match else mask ^ BOTH)
        cpu.reg_write(UC_ARM_REG_PC, cpu.reg_read(UC_ARM_REG_LR))

    cpu.hook_add(UC_HOOK_CODE, read, begin=ACCESS, end=ACCESS)
    for mask, bound in ((READY, 10000), (REPLY, 10000), (REPLY, 100000)):
        for match in (bound+1, bound+2):
            count = 0
            Replay.call(r, POLL+1, (mask, bound), int(match > bound+1), limit=20*(bound+2))
            v.require(count == bound+1, "inclusive read limit")
    print("PASS: six poll boundaries and 240006 simulated register reads")


if __name__ == "__main__":
    run("v80", exercise, [], "512 startup scans and 256 interrupt overlaps")
    limits(bundle(Path(sys.argv[1]), Path(sys.argv[2]), verify_v33)[0])
