# SPDX-License-Identifier: GPL-2.0-or-later
"""V561–570. Carry the power sender through the native processor wait and wake."""
from pathlib import Path
import sys

from test_services import REGS, STOP
from test_startup_usb_bulk_recovery import (HEAD, IDLE, PROGRAM, REARM, RX_LIMIT, SWITCH,
                                            UC_ARM_REG_LR, origin, service, stamp, until)
from test_startup_usb_ipc_vector import (ACK, BELL, CURRENT, DONE, LINK, MANAGER, OWNER,
                                         POWER_TASK, STAGES, TRACE, TX, Replay, complete, request,
                                         semaphore, setup, suspended, words)
from test_startup_usb_power_release import IPC, LOG, drain, send, tail
from test_startup_usb_power_request import CHANNEL, FREE, THREAD
from test_startup_usb_abort_schedule import SEQUENCE
from test_usb_replay import bundle, run, v, verify_v33

BEFORE, AFTER, ASSERT = 0x800062e6, 0x800062f0, 0x80007024
AT = 15413
ORDERS = ("early", "waiting", "last", "expiry")
FINISH = [(0x80006d06, (0x3e,), 0), (LOG, (0, 5), 0),
          (0xfe3f4468, (CHANNEL,), 0), (FREE, (SEQUENCE,), 0)]


def transmit(r, role):
    entry = setup(r, role, 1)
    r.code.extend([(IPC, IPC+4), (0x8000351e, 0x80003572), (0x80004270, 0x80004290),
                   (0x80006360, 0x800063ce), (0x800066c8, 0x8000680a),
                   (0x80006252, 0x80006310), (0x800088ca, 0x80008908)])
    r.store(TX+12, 16)
    until(r, IPC, BEFORE, (TRACE, (0x40, 1), 0), (TRACE, (0x3f, 1), 0),
          (TRACE, (0x3e, 1, None, 0x180f), 0), (0x80006fdc, (0x3e,), 0),
          (TRACE, (0x3e, 1, None, 0x0100180f), 0), (TRACE, (0x3e, 1, None, 0x0100180f), 0))
    v.require(r.load(TX) == 0x0100180f and r.load(BELL) == (0x1000 if role else 0x100)
              and not r.load(LINK+40) and not r.load(semaphore(r, OWNER)+8)
              and not r.load(semaphore(r, ACK)+8), "command issued while holding channel")
    return entry


def wait(r, ms, earlier=None):
    due = ms+30000
    steps = [] if earlier is not None and earlier < due else [(PROGRAM, stamp(due), 0)]
    until(r, BEFORE+1, SWITCH, origin(r, ms), *steps)
    obj = semaphore(r, ACK)
    v.require(r.load(CURRENT) == THREAD and r.load(obj) == POWER_TASK
              and r.load(obj+8) == 0xffffffff and words(r, POWER_TASK+52, 2) == stamp(due)
              and r.load(HEAD+4 if not steps else HEAD) == POWER_TASK+40,
              "power worker blocked on completion semaphore")
    return r.cpu.context_save()


def resume(r, frame, success, following=None):
    r.cpu.context_restore(frame)
    steps = [(REARM, stamp(following or 0), 0)] if success else []
    until(r, r.cpu.reg_read(UC_ARM_REG_LR), AFTER, *steps)
    v.require(r.cpu.reg_read(REGS[0]) == (0 if success else 9)
              and not r.load(semaphore(r, ACK)) and not r.load(semaphore(r, OWNER)+8),
              "processor wait result")


def finish(r):
    until(r, AFTER+1, STOP, *FINISH)
    v.require(r.load(semaphore(r, OWNER)+8) == 1 and not r.load(semaphore(r, ACK)+8)
              and suspended(r, MANAGER) and not r.load(DONE+8), "sender returned alone")


def expire(r):
    until(r, AFTER+1, ASSERT, (TRACE, (0x3e, 6, None, 9), 0))
    v.require(r.cpu.reg_read(REGS[2]) == 0x24c and suspended(r, MANAGER), "timeout assertion")


def blocked(r, stage, role):
    worker = request(r, stage)
    tail(r, "normal")
    entry = transmit(r, role)
    power = wait(r, AT)
    drain(r, worker)
    send(r)
    return entry, power


def trial(r, stage, order, role=0):
    if order == "early":
        request(r, stage)
        tail(r, "normal")
        entry = transmit(r, role)
        complete(r, entry)
        v.require(r.load(semaphore(r, ACK)+8) == 1, "stored early credit")
        until(r, BEFORE+1, AFTER)
        v.require(not r.cpu.reg_read(REGS[0]) and r.load(CURRENT) == POWER_TASK, "early take")
        finish(r)
        return
    entry, power = blocked(r, stage, role)
    due = AT+30000
    following = RX_LIMIT if stage == "receive" else None
    success = order != "expiry"
    if not success:
        service(r, due-1, IDLE, due)
    else:
        complete(r, entry)
    at = {"waiting": AT+1, "last": due-1, "expiry": due}[order]
    service(r, at, POWER_TASK, due if success else following)
    resume(r, power, success, following)
    v.require(r.load(HEAD) != POWER_TASK+40, "sender timer removed")
    if success:
        finish(r)
    else:
        expire(r)


def exercise(r):
    trial(r, "header", "last")


def sweep(rom):
    for stage in STAGES:
        for role in (0, 1):
            for order in ORDERS:
                r = Replay(rom)
                trial(r, stage, order, role)
                print("PASS: wait", stage, role, order, "owner", r.load(semaphore(r, OWNER)+8),
                      "USB suspended")


if __name__ == "__main__":
    run("v570", exercise, [], "64 native processor waits with a last millisecond interrupt")
    sweep(bundle(Path(sys.argv[1]), Path(sys.argv[2]), verify_v33)[0])
