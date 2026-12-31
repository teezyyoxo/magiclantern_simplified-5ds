# SPDX-License-Identifier: GPL-2.0-or-later
"""V381–390. Measure the controller restart on the original bulk task's clock."""
from pathlib import Path
import sys

from test_services import REGS, Replay
from test_startup_usb_bulk_worker import (BUS, CHANNEL, CURRENT, DMA, DONE, EVENT, HEAD,
                                          LIMIT, LINE, MANAGER, PAIR, PORT, PRIVATE, RATE,
                                          REGISTER, SCAN, STAGES, WORKER, advance, note,
                                          recycling, released, service, until)
from test_startup_usb_bulk_waits import (HALT, IDLE, PROGRAM, REARM, RX_TAKE, SWITCH, TX_TAKE,
                                         UC_ARM_REG_LR, continuation, interrupt, origin,
                                         stamp, start, wait)
from test_usb_replay import bundle, run, v, verify_v33

WAIT, READ, TEST, EXIT = 0xfe3dd976, 0xfe3de134, 0xfe3de13e, 0xfe3de150
ERROR = [(0xfe46ebce, (), 0), (0xfe465410, (), 0), (0xfe465410, (), 0), note(6)]


def restart(r, stage):
    frames = start(r, stage)
    rx = stage == "receive"
    site = RX_TAKE if rx else TX_TAKE
    now = wait(r, site, 20, "missing")
    until(r, site+5, 0xfe3de0a6, note(22), note(22), *([] if rx else [*HALT, *RATE]))
    r.code.extend([(0xfe3ddd88, 0xfe3dde32), (REGISTER, 0xfe3dd9aa), (0xfe3ddb54, 0xfe3ddbe2)])
    until(r, 0xfe3de0a7, READ, note(22), *HALT, *PAIR, *PAIR, *PAIR)
    v.require(not r.load(CHANNEL+4) and r.load(0xd209066c) == 1 and r.load(PORT+4) == 1
              and not r.load(BUS+16) and not r.load(BUS+20), "channel reset and port enabled")
    return frames, now


def read_status(r, now, outer, reply, expire):
    due = now+1000
    first = outer is None or due < outer
    until(r, READ+1, WAIT)
    v.require(tuple(r.cpu.reg_read(reg) for reg in REGS[:2]) == (EVENT, 1000), "status wait")
    arm = [(PROGRAM, stamp(due), 0)] if first else []
    until(r, WAIT+1, SWITCH, origin(r, now), *arm)
    v.require(r.load(LINE) == DMA and r.load(PRIVATE) == WORKER
              and r.load(CURRENT) == IDLE, "waiting for status")
    frame = r.cpu.context_save()
    if reply is None:
        if not first:
            v.require(outer == LIMIT and expire is not None, "unexpected outer timeout")
            outer = expire(r, due)
        now = due
        service(r, due, DMA, outer)
    else:
        now += 1
        r.store(PORT+52, reply << 8)
        interrupt(r, True)
        service(r, now, DMA, due if first else outer)
    r.cpu.context_restore(frame)
    rearm = [(REARM, stamp(outer or 0), 0)] if first and reply is not None else []
    until(r, r.cpu.reg_read(UC_ARM_REG_LR), WAIT+4, *rearm)
    v.require(r.cpu.reg_read(REGS[0]) == (9 if reply is None else 0)
              and not r.load(LINE) and not r.load(LINE+8), "status wait outcome")
    until(r, WAIT+5, TEST, *(ERROR if reply is None else []))
    status = r.cpu.reg_read(REGS[0])
    v.require(status == r.load(PORT+52) >> 8, "status from port after wait")
    return now, outer, status


def recover(r, stage, replies, retained=0, on_timeout=None):
    frames, now = restart(r, stage)
    r.store(PORT+52, retained << 8)
    outer = LIMIT
    expire = None if on_timeout is None else lambda r, due: on_timeout(r, frames, due)
    misses = 0
    for reply in replies:
        now, outer, status = read_status(r, now, outer, reply, expire)
        if status == 17:
            until(r, TEST+1, EXIT)
            break
        until(r, TEST+1, SWITCH, origin(r, now), (PROGRAM, stamp(now+10), 0))
        frame = r.cpu.context_save()
        now += 10
        service(r, now, DMA, outer)
        r.cpu.context_restore(frame)
        misses += 1
        until(r, r.cpu.reg_read(UC_ARM_REG_LR), EXIT if misses == 50 else READ)
        if misses == 50:
            break
    else:
        raise AssertionError("incomplete restart")
    v.require(len(replies) == misses + int(misses < 50), "unexpected early exit")
    advance(r, EXIT+1, SCAN, [note(22), (0xfe3f3e0c, (0, 22, None, misses), 0),
                              *recycling(True)])
    return frames, now, outer


def early(r, stage, replies, cost, retained=0):
    frames, now, outer = recover(r, stage, replies, retained)
    v.require(outer == LIMIT and now == (1020 if stage == "receive" else 1022)+cost,
              "time to callback")
    released(r, STAGES[stage][2], True)
    continuation(r, frames, now, True, False)
    return now+20


def exercise(r):
    v.require(early(r, "header", [None], 1000, 17) == 2042, "retained status")


def sweep(rom):
    for stage in STAGES:
        for label, replies, cost, retained in (
                ("ready", [17], 1, 0), ("retained", [None], 1000, 17),
                ("changed", [0, 17], 12, 17), ("delayed", [None, 17], 1011, 0),
                ("thirteen", [None]*13+[17], 13131, 0), ("limit", [0]*50, 550, 0)):
            end = early(Replay(rom), stage, replies, cost, retained)
            print("PASS: restart", stage, label, "open at", end)


if __name__ == "__main__":
    run("v390", exercise, [], "64 full restarts with retained status after the read timeout")
    sweep(bundle(Path(sys.argv[1]), Path(sys.argv[2]), verify_v33)[0])
