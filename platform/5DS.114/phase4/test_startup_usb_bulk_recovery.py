# SPDX-License-Identifier: GPL-2.0-or-later
"""V391–400. Follow the caller's deadline during a real sequence of restart waits."""
from pathlib import Path
import sys

from test_services import REGS, Replay
from test_startup_usb_bulk_delivery import (CURRENT, DMA, DONE, HEAD, IDLE, LIMIT, LINE, MANAGER,
                                            PRIVATE, PROGRAM, REARM, STAGES, SWITCH, UC_ARM_REG_LR,
                                            WORKER, advance, origin, recover, service, stamp, until)
from test_startup_usb_bulk_waits import (BULK, DELETE, IN, SEND, SLEEP, TOKEN, park_dma)
from test_startup_usb_controller_poll import (BLOCK, CLIENT, HELD, LOCK, Q, REPORT, RESULT, RX_LIMIT)
from test_startup_usb_controller_recovery import QUEUE, compare, diagnostic, state, suspended
from test_usb_replay import bundle, run, v, verify_v33


def expire(r, frames, due):
    service(r, LIMIT-1, IDLE, LIMIT)
    service(r, LIMIT, MANAGER, due)
    r.cpu.context_restore(frames[1])
    until(r, r.cpu.reg_read(UC_ARM_REG_LR), RESULT)
    v.require(r.cpu.reg_read(REGS[0]) == 9 and not r.load(DONE)
              and r.load(HEAD) == DMA+40, "setup expired during a status read")
    until(r, RESULT+1, REPORT)
    v.require(r.cpu.reg_read(REGS[2]) == 0x20c and r.load(HELD) and not r.load(LOCK+8)
              and r.load(Q) == CLIENT, "setup diagnostic")
    diagnostic(r, MANAGER)
    v.require(r.load(LINE) == DMA and r.load(PRIVATE) == WORKER and not r.load(DONE+8)
              and r.load(HEAD) == DMA+40, "both inner waits survived suspension")
    return RX_LIMIT if frames[3][0][0] == IN else None


def finish(r, frames, now, accepted):
    _, _, worker, calls = frames
    inbound = calls[0][0] == IN
    v.require(r.load(r.load(BLOCK+24)) == 1 and not r.load(PRIVATE)
              and suspended(r, MANAGER) and r.load(HELD), "failed callback after suspension")
    park_dma(r)
    r.cpu.context_restore(worker)
    pc = 0xfe3def80 if inbound else 0xfe3df0a4
    until(r, r.cpu.reg_read(UC_ARM_REG_LR), pc, *([(REARM, (0, 0), 0)] if inbound else []))
    v.require(not r.cpu.reg_read(REGS[0]) and not r.load(HEAD), "private wait returned")
    after = 0xfe49cbdc if inbound else 0xfe49c9ee
    until(r, pc+1, after, (DELETE, (TOKEN,), 0))
    v.require(r.cpu.reg_read(REGS[0]) == 1, "transfer failed at caller")
    r.code = [(a, b) for a, b in r.code if not any(a <= pc < b for pc in (BULK, IN))]
    if inbound and not accepted:
        # Reuse the rejection sequence checked by the earlier setup replay.
        release = next(j for j, (pc, _, _) in enumerate(calls) if pc == 0xfe3f44c8)
        v.require(calls[release+4][0] == 0xfe3ddc38, "four releases before the paired end")
        calls[3:release+4] = [(0xfe3f4530, (49, 6), 0), (0xfe3f4530, (49, 3), 0),
                              *calls[release:release+4], (0xfe3f4530, (49, 6), 0)]
    elif inbound:
        # Provide accepted reply bytes independently of the failed take.
        _, args, supply = calls[0]
        supply(*args)
    i = next(j for j, (pc, _, _) in enumerate(calls) if pc == SLEEP)
    advance(r, after+1, SWITCH, [*calls[1:i], origin(r, now), (PROGRAM, stamp(now+20), 0)])
    saved = r.cpu.context_save()
    service(r, now+20, WORKER)
    r.cpu.context_restore(saved)
    until(r, r.cpu.reg_read(UC_ARM_REG_LR), SEND, *calls[i+1:-1])
    until(r, SEND+1, SWITCH)
    v.require(r.load(CURRENT) == IDLE and suspended(r, MANAGER) and not r.load(HELD)
              and r.load(Q) == CLIENT and r.load(QUEUE) == WORKER and r.load(LOCK+8) == 1
              and r.load(DONE+8) == 1 and not r.load(HEAD) and state(r) == (0, 0, 0, 0),
              "late completion parked without reopening")
    compare(r, MANAGER)


def late(r, stage, misses, accepted=True):
    replies = [None]*misses + ([17] if misses < 50 else [])
    frames, now, outer = recover(r, stage, replies, on_timeout=expire)
    base = 1020 if stage == "receive" else 1022
    v.require(outer != LIMIT and now == base+1010*misses+int(misses < 50), "restart cost")
    finish(r, frames, now, accepted)
    return now+20


def exercise(r):
    v.require(late(r, "header", 14) == 15183, "first overrun")


def sweep(rom):
    for stage in STAGES:
        for misses in (14, 49, 50):
            for accepted in ((False, True) if stage == "receive" else (True,)):
                end = late(Replay(rom), stage, misses, accepted)
                print("PASS: restart", stage, misses, "payload", accepted,
                      "late signal at", end, "manager selected only by resume control")


if __name__ == "__main__":
    run("v400", exercise, [], "64 manager deadlines during restart with late signal and resume control")
    sweep(bundle(Path(sys.argv[1]), Path(sys.argv[2]), verify_v33)[0])
