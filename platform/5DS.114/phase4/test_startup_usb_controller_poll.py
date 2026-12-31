# SPDX-License-Identifier: GPL-2.0-or-later
"""V331–340. Put setup block callbacks on the kernel timeline of command 24."""
from collections import deque
from pathlib import Path
import sys

from unicorn import UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_PC

from test_services import REGS, Replay
from test_startup_usb_controller_start import (BULK, CLIENT, CURRENT, DISPATCH, DONE,
                                              FREE, GIVE, HEAD, HELD, IDLE, IN, LOCK, MANAGER,
                                              OUT, PROGRAM, Q, SEND, SLEEP, SWITCH, UC_ARM_REG_LR,
                                              WORKER, advance, begin, idle_call, open_client,
                                              origin, park, plan, publish, resume, service,
                                              signal, sleep, stamp, until)
from test_startup_usb_controller_waits import (BLOCK, BUS, CREATE, DELETE, GET, LOG, POST,
                                              PRIVATE, REPORT, SET, SPACE, TOKEN, WAKE)
from test_startup_usb_controller_bus import supply
from test_startup_usb_gate_ready import REARM, RESULT
from test_startup_usb_setup_blocks import CALLBACK, COPY, REQUESTS, TAKE
from test_startup_usb_setup_budget import X, Y
from test_usb_replay import bundle, run, v, verify_v33

STAGES = {"header": (BULK, 0, X), "receive": (IN, 0, Y),
          "first": (BULK, 1, 0x400000), "last": (BULK, 293, 0x449000)}
LIMIT, RX_LIMIT = 15000, 60020


def pending(r, stage):
    endpoint, number, buf = STAGES[stage]
    client, manager = begin(r)
    # Keep the activity pair live across the selected transfer.
    r.store(HELD, 0)
    r.store(0x46b4, 37)
    r.cpu.mem_write(PRIVATE, bytes(24))
    r.store(PRIVATE+12, 1)
    for offset, value in ((24, 51), (36, 54), (40, 55), (44, 56), (52, 0)):
        r.store(BUS+offset, value)
    r.code.extend([(0xfe311b20, 0xfe311b48), (0xfe3de18e, 0xfe3de1d8)])
    calls = [(pc, (49, *args[1:]) if pc == LOG else args, value)
             for pc, args, value in plan(r) if pc != 0xfe311b20]
    i = calls.index((0xfe311b44, (), 0))
    calls[i:i+1] = [(WAKE, (), 0), (SET, (51, 16), 0), (0xfe3ddc00, (), 0)]
    external = {pc for pc, _, _ in calls} - {SLEEP, GIVE}
    external.update((CREATE, GET, SPACE, COPY, POST, DELETE))
    r.code = [(a, b) for a, b in r.code if not any(a <= pc < b for pc in external)]
    pc = sleep(r, DISPATCH, 0, [(FREE, (OUT,), 0)])
    pos = [i for i, call in enumerate(calls) if call[0] == endpoint][number]
    native = [(0xfe3dee64, 0xfe3defa0), (BULK, BULK+96), (CALLBACK, CALLBACK+8)]
    # Break at the caller's branch for the selected block, after all earlier services.
    handler, timeout, _ = REQUESTS[endpoint]

    def copy(dest, src, n):
        r.cpu.mem_write(dest, bytes(r.cpu.mem_read(src, n)))
        return dest

    # Enter the selected endpoint at the normal call boundary.
    if number:
        # The last payload block has a distinct buffer but shares its call site.
        def select(cpu, address, size, _):
            if cpu.reg_read(REGS[0]) == buf:
                cpu.emu_stop()

        hook = r.cpu.hook_add(UC_HOOK_CODE, select, begin=0xfe49c9ea, end=0xfe49c9ea)
        try:
            r.pending = deque(calls[1:pos])
            r.cpu.emu_start(pc, endpoint+2, count=300000)
            v.require(not r.pending and r.cpu.reg_read(UC_ARM_REG_PC) == 0xfe49c9ea,
                      "payload selection")
        finally:
            r.cpu.hook_del(hook)
        pc = 0xfe49c9eb
    advance(r, pc, endpoint, [] if number else calls[1:pos])
    r.code.extend(native)
    until(r, endpoint+1, TAKE, (CREATE, (None, 0), TOKEN), (WAKE, (), 0),
          (GET, (56, None), supply(r, BLOCK)), (SPACE, (56, None), supply(r, 3)),
          (COPY, (BLOCK, None, 28), copy), (POST, (54, BLOCK), 0), (SET, (51, 1), 0))
    v.require([r.load(BLOCK+i) for i in range(0, 24, 4)]
              == [handler, buf, 1024, 1, 3, CALLBACK+1]
              and r.load(r.load(BLOCK+24)+4) == TOKEN and r.load(HELD) == 1
              and tuple(r.cpu.reg_read(reg) for reg in REGS[:2]) == (TOKEN, timeout),
              "selected bulk operation")
    until(r, TAKE, SWITCH, *([origin(r, 20)] if timeout else []))
    v.require(r.load(CURRENT) == IDLE and r.load(HEAD) == MANAGER+40
              and r.load(HEAD+4) == (WORKER if timeout else MANAGER)+40
              and r.load(PRIVATE) == WORKER and r.load(DONE) == MANAGER
              and r.load(Q) == CLIENT and not r.load(LOCK+8), "pending block")
    return client, manager, r.cpu.context_save(), calls[pos:]


def stalled(r, stage):
    client, manager, worker, calls = pending(r, stage)
    due = RX_LIMIT if stage == "receive" else None
    service(r, LIMIT-1, IDLE, LIMIT)
    service(r, LIMIT, MANAGER, due)
    r.cpu.context_restore(manager)
    until(r, r.cpu.reg_read(UC_ARM_REG_LR), RESULT)
    v.require(r.cpu.reg_read(REGS[0]) == 9 and not r.load(DONE) and r.load(PRIVATE) == WORKER
              and r.load(HEAD) == (WORKER+40 if due else 0), "manager expired alone")
    until(r, RESULT+1, REPORT)
    v.require(r.cpu.reg_read(REGS[2]) == 0x20c and r.load(HELD) and not r.load(LOCK+8)
              and r.load(Q) == CLIENT, "manager diagnostic with driver blocked")
    return worker, calls


def deliver(r, worker, calls, at, alarm):
    endpoint, args, result = calls[0]
    if endpoint == IN:
        result(*args)
    r.store(CURRENT+4, 1)
    idle_call(r, CALLBACK+1, 0, r.load(BLOCK+24))
    r.store(CURRENT+4, 0)
    service(r, at, WORKER, alarm)
    r.cpu.context_restore(worker)
    check = [(REARM, (0, 0), 0)] if alarm == RX_LIMIT else []
    until(r, r.cpu.reg_read(UC_ARM_REG_LR), 0xfe3def80 if endpoint == IN else 0xfe3df0a4,
          *check)
    v.require(not r.cpu.reg_read(REGS[0]) and not r.load(PRIVATE+8), "private give")
    # Return through the wrapper and use service results for all subsequent transfers.
    after = 0xfe49cbdc if endpoint == IN else 0xfe49c9ee
    until(r, 0xfe3def81 if endpoint == IN else 0xfe3df0a5, after, (DELETE, (TOKEN,), 0))
    r.code = [(a, b) for a, b in r.code if not any(a <= pc < b for pc in (BULK, IN))]
    i = next(j for j, (pc, _, _) in enumerate(calls) if pc == SLEEP)
    due = at+20
    arm = [(PROGRAM, stamp(due), 0)] if alarm != LIMIT or due < LIMIT else []
    advance(r, after+1, SWITCH, [*calls[1:i], origin(r, at), *arm])
    v.require(not r.load(HELD), "activity released")
    return r.cpu.context_save(), calls[i+1:-1]


def timely(r, stage, at):
    client, manager, worker, calls = pending(r, stage)
    frame, tail = deliver(r, worker, calls, at, LIMIT)
    end = at+20
    if end >= LIMIT:
        # The manager deadline was inserted first. At equality it also runs first.
        service(r, LIMIT, MANAGER, end if end > LIMIT else None)
        r.cpu.context_restore(manager)
        until(r, r.cpu.reg_read(UC_ARM_REG_LR), RESULT)
        v.require(r.cpu.reg_read(REGS[0]) == 9 and not r.load(DONE+8) and not r.load(DONE)
                  and r.load(HEAD) == (WORKER+40 if end > LIMIT else 0), "original timer first")
        until(r, RESULT+1, REPORT)
        v.require(r.cpu.reg_read(REGS[2]) == 0x20c and not r.load(LOCK+8), "before final give")
        return
    service(r, end, WORKER, LIMIT)
    r.cpu.context_restore(frame)
    until(r, r.cpu.reg_read(UC_ARM_REG_LR), SEND, *tail)
    signal(r)
    park(r)
    resume(r, manager)
    r.code.append((POST, POST+4))
    publish(r)
    open_client(r, client)


def exercise(r):
    stalled(r, "header")
    stalled(r, "receive")

def sweep(rom):
    for stage in STAGES:
        stalled(Replay(rom), stage)
        for at in (20, 14979, 14980, 14981):
            timely(Replay(rom), stage, at)
            print("PASS:", stage, "callback at", at, "ms",
                  "manager diagnostic" if at+20 >= LIMIT else "client open")


if __name__ == "__main__":
    run("v340", exercise, [], "128 manager expiries with a pending block and the activity flag held")
    sweep(bundle(Path(sys.argv[1]), Path(sys.argv[2]), verify_v33)[0])
