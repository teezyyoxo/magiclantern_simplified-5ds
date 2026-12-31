# SPDX-License-Identifier: GPL-2.0-or-later
"""V471–480. Let the waiting property worker compete with the reporting manager."""
from pathlib import Path
import sys

from test_services import REGS, Replay, STACK, STOP
from test_startup_usb_controller_poll import RESULT, pending
from test_startup_usb_report_queue import (ALLOC, CAPACITY, COPY, CURRENT, DROP, ERROR_KEY, FLAG,
                                           HANDLER, IDLE, LIMIT, LOG, MAIL, MANAGER, NEW, PACKET,
                                           PM_ENTRY, PRIVATE, PROPERTY, READY, REPORT, RX_LIMIT,
                                           SLOT, STAGES, SWITCH, TASK, THREAD, UC_ARM_REG_LR,
                                           UC_ARM_REG_SP, WORKER, copy, idle_call, service,
                                           setup, suspended, until, words)
from test_startup_usb_report_owner import (ACTION, ACTION_KEY, FIRST, FREE, FSM, RETURN, install,
                                           register, take_action)
from test_startup_usb_abort_dispatch import (BUFFER, FRAME, GATE, RX, SIGNAL, TX_TABLE, action_owner)
from test_usb_replay import bundle, run, v, verify_v33

TAIL = [(0xfe52ba7a, (None,), 0), (0xfe595676, (None, None), 0), (LOG, (139, 6), 0),
        (0xfe3f4130, (12, 0xfdfa0000, 2, 0x20000), 0)]


def block(r, priority):
    setup(r)
    r.store(THREAD+8, priority)
    r.store(CURRENT+4, 1)
    idle_call(r, READY, 0, THREAD, 0, 0)
    r.store(CURRENT+4, 0)
    service(r, LIMIT-1, THREAD, LIMIT)
    r.cpu.reg_write(UC_ARM_REG_SP, STACK-24576)
    r.cpu.reg_write(UC_ARM_REG_LR, STOP+1)
    r.cpu.reg_write(REGS[0], TASK)
    until(r, 0x24db, SWITCH)
    v.require(r.load(CURRENT) == IDLE and r.load(MAIL) == THREAD
              and r.load(MANAGER+8) == 25, "receiver already waiting")
    return r.cpu.context_save()


def submit(r, early):
    caller = r.cpu.context_save()
    r.code.extend([(0xfe0efa06, 0xfe0efa0c), (0xfe54d0a4, 0xfe54d0aa), *HANDLER,
                   (0xfe465a94, 0xfe465ab8), (0xfe465b5a, 0xfe465b5e)])
    r.store(0x5c78, 0)
    r.store(FLAG, 0)
    r.store(0x511c, PROPERTY)
    r.store(PROPERTY+4, TASK)
    until(r, 0xfe0efa07, 0xfe0efa0c)
    v.require(r.load(0x5c78) == 0xfe0eef6b, "handler registration")
    r.cpu.context_restore(caller)
    r.store(0x467c, MANAGER)
    r.store(0x46b0, 1)
    r.store(MANAGER+64, 1)

    def name(task, dest):
        r.store(dest, r.load(0xfe741e48))
        return 0

    calls = [(0xfe3f4438, (2, None), name), (0xfe465788, (), 0), *[(LOG, (139, 6), 0)]*3,
             (ALLOC, (16,), PACKET), (COPY, (PACKET+12, None, 4), copy(r)),
             (NEW, (16,), SLOT)]
    r.code = [(a, b) for a, b in r.code if not any(a <= pc < b for pc, _, _ in calls+TAIL)]
    until(r, REPORT+1, SWITCH, *calls, *([] if early else TAIL))
    v.require(r.load(CURRENT) == THREAD and suspended(r, MANAGER) != early and r.load(FLAG) == 1
              and words(r, PACKET) == (1, ERROR_KEY, 4, 29)
              and words(r, SLOT) == (PROPERTY, 6, PACKET, 16) and not r.load(MAIL)
              and r.load(MAIL+16) == CAPACITY, "order at direct handoff")
    return r.cpu.context_save()


def wake(r, frames, due, priority=20):
    worker = block(r, priority)
    service(r, LIMIT, MANAGER, due)
    r.cpu.context_restore(frames[1])
    until(r, r.cpu.reg_read(UC_ARM_REG_LR), RESULT)
    v.require(r.cpu.reg_read(REGS[0]) == 9, "expired setup")
    until(r, RESULT+1, REPORT)
    v.require(r.cpu.reg_read(REGS[2]) == 0x20c, "report location")
    manager = submit(r, priority < 25)
    r.cpu.context_restore(worker)
    until(r, r.cpu.reg_read(UC_ARM_REG_LR), PM_ENTRY-1, (DROP, (SLOT,), 0))
    v.require(tuple(r.cpu.reg_read(reg) for reg in REGS) == (PROPERTY, 6, PACKET, 16),
              "direct error packet")
    return manager


def act(r, early):
    # Install the two isolated registration fixtures before looking up the report.
    install(r)
    register(r)
    r.code.extend([(0xfe2df2de, 0xfe2df302), (0xfe2de0fc, 0xfe2de126),
                   (0xfe54b73c, 0xfe54b78c), (0xfe323c46, 0xfe323cae),
                   (0xfe3f4440, 0xfe3f4444), (0x186e, 0x1876),
                   (0x1ada, 0x1aee), (0xfe333994, 0xfe3339b8), (0xfe3f3daa, 0xfe3f3db4)])
    action_owner(r)
    r.store(GATE, 1)
    r.store(GATE-4, 0)
    r.store(RX+12, 0)
    r.store(RX+16, 0)
    r.store(RX+44, SIGNAL)
    r.store(TX_TABLE, BUFFER)
    r.store(SIGNAL, 0)
    r.cpu.mem_write(BUFFER, bytes(64))
    until(r, PM_ENTRY, RETURN, (LOG, (139, 22), 0),
          (LOG, (139, 22, 0xfe0f0134, 0x65, 0xfe0f0120), 0),
          (ALLOC, (14,), ACTION), (COPY, (ACTION+12, None, 2), copy(r)),
          (NEW, (16,), SLOT+16), (FREE, (PACKET,), 0))
    v.require(r.load(FIRST) == 29 and r.load(ACTION+4) == ACTION_KEY
              and r.load(MAIL+16) == CAPACITY+65536, "action buffered by its sender")
    take_action(r)
    until(r, PM_ENTRY, RETURN, (COPY, (None, None, 3), copy(r)),
          (COPY, (BUFFER+5, None, 6), copy(r)), (FREE, (ACTION,), 0))
    v.require(r.cpu.reg_read(REGS[0]) == FSM and r.load(SIGNAL) == 0xc0003
              and bytes(r.cpu.mem_read(BUFFER+2, 10)) == FRAME
              and suspended(r, MANAGER) != early, "abort queued in expected order")
    until(r, RETURN+1, SWITCH)
    v.require(r.load(MAIL) == THREAD and r.load(CURRENT) == (MANAGER if early else IDLE),
              "worker returned to receive")
    return r.cpu.context_save()


def finish_report(r, manager):
    r.cpu.context_restore(manager)
    until(r, r.cpu.reg_read(UC_ARM_REG_LR), 0x262e)
    v.require(not r.cpu.reg_read(REGS[0]) and not suspended(r, MANAGER), "interrupted post returned")
    until(r, 0x262f, SWITCH, *TAIL)
    v.require(suspended(r, MANAGER) and r.load(CURRENT) == IDLE, "suspension after action")
    return r.cpu.context_save()


def schedule(r, frames, due, priority):
    manager = wake(r, frames, due, priority)
    early = priority < 25
    receiver = act(r, early)
    if early:
        manager = finish_report(r, manager)
    v.require(r.load(MAIL) == THREAD and r.load(PRIVATE) == WORKER
              and suspended(r, MANAGER) and r.load(CURRENT) == IDLE, "same final waiters")
    return manager, receiver


def trial(r, stage, priority):
    frames = pending(r, stage)
    schedule(r, frames, RX_LIMIT if stage == "receive" else None, priority)


def exercise(r):
    trial(r, "header", 20)


def sweep(rom):
    for stage in STAGES:
        for priority in (20, 24, 25, 26):
            trial(Replay(rom), stage, priority)
            print("PASS: wake", stage, priority,
                  "abort before suspension" if priority < 25 else "suspension before abort")


if __name__ == "__main__":
    run("v480", exercise, [], "64 direct property handoffs with abort queued before suspension")
    sweep(bundle(Path(sys.argv[1]), Path(sys.argv[2]), verify_v33)[0])
