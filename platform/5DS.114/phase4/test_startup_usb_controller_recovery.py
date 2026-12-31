# SPDX-License-Identifier: GPL-2.0-or-later
"""V341–350. Check independent progress after a pending setup or enable diagnostic."""
from pathlib import Path
import sys

from test_services import REGS, Replay
from test_startup_report import ERROR_KEY, HANDLER, LOG, PM_TASK, STAGE
from test_startup_resume_control import CONTROL, RESUME
from test_startup_usb_gate_timer import STACK, STOP, UC_ARM_REG_SP
from test_startup_usb_controller_poll import (CLIENT, CURRENT, DONE, HEAD, HELD, IDLE,
                                             LOCK, MANAGER, PRIVATE, Q, REPORT, RX_LIMIT,
                                             SEND, SWITCH, UC_ARM_REG_LR, WORKER, deliver,
                                             service, stalled, until)
from test_startup_usb_controller_bus import (COMPLETE, DECODED, DELETE, INNER, INSTALL, ISR,
                                            LOGGED, REARM, RECORD, TOKEN, block, callback,
                                            operations, setup, start)
from test_startup_usb_gate_release import FLAG, PACKET, PROPERTY, QUEUE, segment, state
from test_usb_replay import bundle, run, v, verify_v33


def suspended(r, task):
    return r.cpu.mem_read(task+73, 1)[0] == 2


def diagnostic(r, task, selected=IDLE):
    v.require(r.load(CURRENT) == task, "diagnostic owner")
    # Use the V300 handler fixture. Only the reporting task is in the lookup table.
    caller = r.cpu.context_save()
    r.code.extend([(0xfe0efa06, 0xfe0efa0c), (0xfe54d0a4, 0xfe54d0aa), *HANDLER])
    r.store(0x5c78, 0)
    r.store(FLAG, 0)
    r.store(0x511c, PROPERTY)
    r.store(PROPERTY+4, PM_TASK)
    r.code.extend([(0xfe465a94, 0xfe465ab8), (0xfe465b5a, 0xfe465b5e)])
    r.cpu.ctl_remove_cache(0xfe0efa0c, 0xfe0efa14)
    segment(r, 0xfe0efa07, 0xfe0efa0c, [])
    v.require(r.load(0x5c78) == 0xfe0eef6b, "handler registration")
    r.cpu.context_restore(caller)
    r.store(0x467c, task)
    r.store(0x46b0, 1)
    r.store(task+64, 1)

    def name(task, dest):
        r.store(dest, r.load(0xfe741e48))
        return 0

    def copy(dest, src, size):
        r.cpu.mem_write(dest, bytes(r.cpu.mem_read(src, size)))
        return dest

    calls = [(0xfe3f4438, (2, None), name), (0xfe465788, (), 0), *[(LOG, (139, 6), 0)]*3,
             (0xfe3f4510, (16,), PACKET), (0xfe3f4528, (PACKET+12, None, 4), copy),
             (STAGE, (PM_TASK, PROPERTY, 6, PACKET, 16), 0), (0xfe52ba7a, (None,), 0),
             (0xfe595676, (None, None), 0), (LOG, (139, 6), 0),
             (0xfe3f4130, (12, 0xfdfa0000, 2, 0x20000), 0)]
    r.code = [(a, b) for a, b in r.code if not any(a <= pc < b for pc, _, _ in calls)]
    segment(r, REPORT+1, SWITCH, calls)
    v.require(r.load(CURRENT) == selected and suspended(r, task)
              and r.load(FLAG) == 1 and [r.load(PACKET+i) for i in range(0, 16, 4)]
              == [1, ERROR_KEY, 4, 29], "diagnostic suspended current task")


def manager(r, stage):
    worker, calls = stalled(r, stage)
    diagnostic(r, MANAGER)
    v.require(r.load(PRIVATE) == WORKER and r.load(HELD) and not r.load(LOCK+8)
              and r.load(Q) == CLIENT and not r.load(DONE+8), "stall across suspension")
    return worker, calls


def late(r, stage, at):
    worker, calls = manager(r, stage)
    alarm = RX_LIMIT if stage == "receive" else None
    service(r, at-1, IDLE, alarm)
    frame, tail = deliver(r, worker, calls, at, alarm)
    service(r, at+20, WORKER)
    r.cpu.context_restore(frame)
    until(r, r.cpu.reg_read(UC_ARM_REG_LR), SEND, *tail)
    until(r, SEND+1, SWITCH)
    v.require(r.load(CURRENT) == IDLE and suspended(r, MANAGER) and not r.load(HELD)
              and r.load(Q) == CLIENT and r.load(QUEUE) == WORKER and r.load(LOCK+8) == 1
              and r.load(DONE+8) == 1 and not r.load(HEAD) and state(r) == (0, 0, 0, 0),
              "driver returned to receive without restarting manager")


def never(r, stage):
    worker, _ = manager(r, stage)
    inbound = stage == "receive"
    service(r, RX_LIMIT-1, IDLE, RX_LIMIT if inbound else None)
    if inbound:
        service(r, RX_LIMIT, WORKER)
        r.cpu.context_restore(worker)
        until(r, r.cpu.reg_read(UC_ARM_REG_LR), 0xfe3def80)
        v.require(r.cpu.reg_read(REGS[0]) == 9 and not r.load(PRIVATE), "receive expiry")
        until(r, 0xfe3def81, REPORT)
        v.require(r.cpu.reg_read(REGS[2]) == 0x70a and r.load(FLAG) == 1, "second report")
        # Switch the isolated task lookup to the driver. Keep the handler and flag untouched.
        r.store(0x467c, WORKER)
        r.store(WORKER+64, 1)
        until(r, REPORT+1, SWITCH)
        v.require(r.load(CURRENT) == IDLE and suspended(r, WORKER), "driver suspended")
    for ms in (60021, 90000, 180000, 300000):
        service(r, ms, IDLE)
        v.require(suspended(r, MANAGER) and not r.load(HEAD) and r.load(HELD) == 1
                  and not r.load(LOCK+8) and not r.load(DONE+8) and r.load(Q) == CLIENT
                  and r.load(PRIVATE) == (0 if inbound else WORKER)
                  and suspended(r, WORKER) == inbound and state(r) == (0, 0, 0, 0),
                  "no independent progress")


def enable_expiry(r):
    # Use V330's ten trailing misses. Leave the driver continuation available.
    client = setup(r)
    now, engine = 40, None
    for i, (pre, op) in enumerate(operations()):
        calls = [(DELETE, (TOKEN,), 0)] if i else []
        frame = block(r, INNER+5 if i else DECODED+1, calls+pre, op, now, CLIENT)
        dma = start(r, now, engine)
        missed = i >= 24
        engine = callback(r, dma, frame, now, None if missed else 0)
        now += 1000 if missed else 0
    v.require(now == 10040 and r.load(CURRENT) == CLIENT, "client runs before last return")
    r.cpu.context_restore(client)
    until(r, r.cpu.reg_read(UC_ARM_REG_LR), REPORT)
    v.require(r.cpu.reg_read(REGS[2]) == 0x166, "enable timeout")
    diagnostic(r, CLIENT, WORKER)
    r.cpu.context_restore(frame)
    until(r, r.cpu.reg_read(UC_ARM_REG_LR), INNER+4, (REARM, (0, 0), 0))
    v.require(not r.cpu.reg_read(REGS[0]), "last access succeeded")
    until(r, INNER+5, COMPLETE, (DELETE, (TOKEN,), 0), LOGGED,
          (INSTALL, (None, 170, ISR+1, 0), 0))
    until(r, COMPLETE+1, SWITCH)
    v.require(r.load(CURRENT) == IDLE and r.load(QUEUE) == WORKER
              and not r.load(RECORD+36) and r.load(DONE+8) == 1
              and suspended(r, CLIENT) and not r.load(HEAD), "late enable completion")


def compare(r, task):
    for ms in (120000, 180000, 300000):
        service(r, ms, IDLE)
        v.require(suspended(r, task) and r.load(DONE+8) == 1 and not r.load(HEAD)
                  and r.load(FLAG) == 1 and r.load(QUEUE) == WORKER, "still suspended")
    # Positive control only. Stop when the scheduler selects the explicitly resumed task.
    r.code.extend(CONTROL)
    r.cpu.reg_write(UC_ARM_REG_SP, STACK-12288)
    r.cpu.reg_write(UC_ARM_REG_LR, STOP+1)
    r.cpu.reg_write(REGS[0], 2)
    until(r, RESUME, SWITCH)
    v.require(r.load(CURRENT) == task and not suspended(r, task)
              and r.load(DONE+8) == 1 and r.load(FLAG) == 1, "resume without token removal")


def exercise(r):
    never(r, "header")
    never(r, "receive")

def recovery(rom):
    for stage in ("header", "receive", "first", "last"):
        for at in (15001, 60019):
            r = Replay(rom)
            late(r, stage, at)
            compare(r, MANAGER)
            print("PASS: late block", stage, at, "manager selected only by resume control")
    r = Replay(rom)
    enable_expiry(r)
    compare(r, CLIENT)
    print("PASS: ten trailing misses, late enable and client resume control")


if __name__ == "__main__":
    run("v350", exercise, [], "128 manager suspensions and 64 second diagnostics with no bulk callback")
    recovery(bundle(Path(sys.argv[1]), Path(sys.argv[2]), verify_v33)[0])
