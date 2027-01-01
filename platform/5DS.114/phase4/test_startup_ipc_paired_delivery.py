# SPDX-License-Identifier: GPL-2.0-or-later
"""V671–680. Pair two primary-image replays under explicit signal assumptions."""
from pathlib import Path
import sys

from unicorn import UC_HOOK_MEM_WRITE

from test_startup_ipc_receive_signal import FIRST, PACKED, SECOND, SIGNAL, fresh, receive
from test_startup_ipc_receive_owner import ALTERNATE, COMMAND, deliver
from test_startup_reboot_timing import (ACK, AFTER, ASSERT, DECISION, DUE, FINISH, LINE_ID,
                                        OWNER, POWER_TASK, PROP, REGS, STAGES, STOP, VECTOR,
                                        Replay, bulk, check_usb, expire, interrupt, monitor,
                                        overlap, release_usb, resume, save_waiter, semaphore,
                                        service, stalled, suspend_task, until, vector)
from test_startup_usb_ipc_wait import BELL, TX
from test_usb_replay import bundle, run, v, verify_v33


def pending(r, stage):
    seen = monitor(r)
    saved = []

    def deadline(replay, frames, due):
        previous = replay.code[:]
        overlap(replay, frames, due, saved)
        replay.code = previous
        return DUE

    frames, now, outer = bulk.recover(r, stage, [None]*14+[17], on_timeout=deadline)
    release_usb(r, frames, now)
    entry, power, _, r.code, count = saved
    v.require(outer == DUE and entry == VECTOR+8*LINE_ID and count == 8, "integrated wait")
    r.store(0x46bc, count)
    interrupt(r, 0x8000)
    service(r, 15412, bulk.IDLE, DUE)
    waiter = save_waiter(r, power)
    v.require(r.load(TX) == PACKED and r.load(BELL) == 0x100, "outbound packet and signal")
    return seen, power, waiter


def complete(r):
    until(r, AFTER+1, STOP, *FINISH)
    v.require(r.load(semaphore(r, OWNER)+8) == 1 and not r.load(semaphore(r, ACK)+8),
              "channel returned")
    suspend_task(r, 0xfe0ef02f)


def park(r):
    expire(r)
    r.code.append((ASSERT, ASSERT+4))
    until(r, ASSERT, DECISION)
    suspend_task(r, DECISION+1)
    stalled(r, 0)


def pair(r, other, stage, edge, held=False, registered=False):
    seen, power, waiter = pending(r, stage)
    word = r.load(TX)
    writes = []
    service(r, DUE-1, bulk.IDLE, DUE)

    def output(cpu, access, addr, width, value, unused):
        if value == 0:  # fixture initialization
            return
        writes.append(value)
        if value == edge:
            # Assumption under test. Neither emulator models this connection.
            vector(r, waiter)
            until(r, waiter[0]+1, AFTER, (bulk.REARM, bulk.stamp(0), 0))
            v.require(not r.cpu.reg_read(REGS[0]) and not r.load(bulk.HEAD), "sender awake")
            complete(r)

    hook = other.cpu.hook_add(UC_HOOK_MEM_WRITE, output, begin=SIGNAL-16, end=SIGNAL-16)
    try:
        if held:
            receive(other, 1, 31, packed=word)
        else:
            keys = (ALTERNATE, COMMAND) if registered else (ALTERNATE,)
            trace, hit = deliver(other, 1, keys, word)
            v.require(trace == [COMMAND, ALTERNATE] and hit == registered, "peer lookup")
    finally:
        other.cpu.hook_del(hook)
    v.require(writes == ([FIRST] if held else [FIRST, SECOND]), "receiver output")
    awake = edge in writes
    if not awake:
        service(r, DUE, POWER_TASK)
        resume(r, power, False)
        park(r)
    service(r, 300000, bulk.IDLE)
    check_usb(r)
    if not awake:
        stalled(r, 0)
    expected = [("controller", PROP)]
    if awake:
        expected.append(("completion", LINE_ID))
    v.require(seen == expected, "only modeled completions")
    return awake


def exercise(r):
    other = fresh(bytes(r.cpu.mem_read(0xfe000000, 32 << 20)))
    pair(r, other, "header", SECOND)


def sweep(rom):
    for stage in STAGES:
        for held, registered in ((False, False), (False, True), (True, False)):
            for edge in (None, FIRST, SECOND):
                result = pair(Replay(rom), fresh(rom), stage, edge, held, registered)
                print("PASS: pair", stage, "held", held, "registered", registered,
                      "output", edge, "sender awake", result, "USB suspended")


if __name__ == "__main__":
    run("v680", exercise, [], "64 paired receiver releases with a supplied completion interrupt")
    sweep(bundle(Path(sys.argv[1]), Path(sys.argv[2]), verify_v33)[0])
