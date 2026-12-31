# SPDX-License-Identifier: GPL-2.0-or-later
"""V581–590. Compare processor interrupt delivery on either side of timeout selection."""
from pathlib import Path
import sys

from test_services import STACK, STOP
from test_startup_resume_control import CONTROL, RESUME
from test_startup_usb_ipc_assert import (ACK, ASSERT, DECISION, CAPACITY, CURRENT, DONE, DUE, FIRST, FLAG, IDLE,
                                         LOG, MAIL, MANAGER, OWNER, PACKET, POWER_TASK,
                                         REGS, RX_LIMIT, SLOT, STAGES, SWITCH, THREAD,
                                         Replay, expire, report, resume, semaphore,
                                         service, suspended, until)
from test_startup_usb_ipc_wait import (AFTER, AT, complete, drain, finish, request, send,
                                       tail, transmit, wait)
from test_startup_usb_power_request import (DROP, FREE, PM_ENTRY, RETURN, RX, SIGNAL,
                                            UC_ARM_REG_LR, UC_ARM_REG_SP)
from test_usb_replay import bundle, run, v, verify_v33

ORDERS = ("interrupt", "tick", "assert", "parked", "repeat", "resume")


def second_report(r, worker):
    r.cpu.context_restore(worker)
    until(r, r.cpu.reg_read(UC_ARM_REG_LR), PM_ENTRY-1, (DROP, (SLOT,), 0))
    v.require(r.cpu.reg_read(REGS[1]) == 6 and r.cpu.reg_read(REGS[2]) == PACKET,
              "second diagnostic handoff")
    until(r, PM_ENTRY, RETURN, (LOG, (139, 22, None, 29, 29), 0), (FREE, (PACKET,), 0))
    until(r, RETURN+1, SWITCH)
    v.require(r.load(CURRENT) == IDLE and r.load(FIRST) == 29 and r.load(FLAG) == 1
              and r.load(MAIL) == THREAD and r.load(MAIL+16) == CAPACITY
              and r.load(RX+12) == r.load(RX+16) == 3 and r.load(SIGNAL) == 0xd0002,
              "first error suppresses a second outgoing abort")


def select_power(r):
    table = r.load(0x467c)
    r.store(0x467c, POWER_TASK)
    r.code.extend(CONTROL)
    r.cpu.reg_write(UC_ARM_REG_SP, STACK-57344)
    r.cpu.reg_write(UC_ARM_REG_LR, STOP+1)
    r.cpu.reg_write(REGS[0], 2)
    until(r, RESUME, SWITCH)
    r.store(0x467c, table)
    v.require(r.load(CURRENT) == POWER_TASK and not suspended(r, POWER_TASK)
              and suspended(r, MANAGER) and r.load(semaphore(r, ACK)+8) == 1,
              "explicit power selection without consuming late signal")


def stalled(r, count=1):
    v.require(suspended(r, MANAGER) and suspended(r, POWER_TASK)
              and not r.load(semaphore(r, OWNER)+8) and not r.load(semaphore(r, ACK))
              and r.load(semaphore(r, ACK)+8) == count, "suspended with independent credit")


def trial(r, stage, order):
    receiver = request(r, stage)
    tail(r, "normal")
    entry = transmit(r, 0)
    frame = wait(r, AT)
    drain(r, receiver)
    worker = r.cpu.context_save()
    send(r)
    following = RX_LIMIT if stage == "receive" else None
    service(r, DUE-1, IDLE, DUE)
    if order == "interrupt":
        complete(r, entry)
    service(r, DUE, POWER_TASK, following)
    if order == "tick":
        complete(r, entry)
    if order == "interrupt":
        # The tick has removed the expired timer, even though the interrupt
        # already satisfied the wait. There is no later cancellation call.
        r.cpu.context_restore(frame)
        until(r, r.cpu.reg_read(UC_ARM_REG_LR), AFTER)
        v.require(not r.cpu.reg_read(REGS[0]), "interrupt won at the deadline")
        finish(r)
        return
    resume(r, frame, False, following)
    expire(r)
    if order == "assert":
        complete(r, entry)
    if order in ("tick", "assert"):
        # Here a completion is already stored at assertion entry. Run the
        # retained-flag branch and preserve it through the native suspension.
        table = r.load(0x467c)
        r.store(0x467c, POWER_TASK)
        r.store(POWER_TASK+64, 1)
        r.code.append((ASSERT, ASSERT+4))
        until(r, ASSERT, DECISION)
        v.require(r.load(FLAG) == 1 and r.load(MAIL) == THREAD, "no duplicate report")
        until(r, DECISION+1, SWITCH)
        r.store(0x467c, table)
    else:
        report(r, order == "repeat")
    if order == "repeat":
        second_report(r, worker)
    if order in ("parked", "repeat", "resume"):
        stalled(r, 0)
        complete(r, entry)
    service(r, DUE+1, IDLE, following)
    stalled(r)
    v.require(not r.load(DONE+8), "no USB credit from processor handler")
    if order == "resume":
        select_power(r)


def exercise(r):
    trial(r, "header", "parked")


def sweep(rom):
    for stage in STAGES:
        for order in ORDERS:
            r = Replay(rom)
            trial(r, stage, order)
            print("PASS: boundary", stage, order, "credit", r.load(semaphore(r, ACK)+8),
                  "power suspended", suspended(r, POWER_TASK))


if __name__ == "__main__":
    run("v590", exercise, [], "64 late processor interrupts with both tasks still suspended")
    sweep(bundle(Path(sys.argv[1]), Path(sys.argv[2]), verify_v33)[0])
