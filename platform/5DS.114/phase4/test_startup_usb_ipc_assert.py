# SPDX-License-Identifier: GPL-2.0-or-later
"""V571–580. Run the processor timeout into the installed startup diagnostic."""
from pathlib import Path
import sys

from test_startup_usb_ipc_wait import (ACK, ASSERT, AT, CURRENT, DONE, IDLE, LOG, MANAGER,
                                       OWNER, POWER_TASK, REGS, RX_LIMIT, STAGES, SWITCH, THREAD,
                                       Replay, blocked, expire, resume, semaphore, service,
                                       suspended, until, words)
from test_startup_usb_power_request import (ALLOC, CAPACITY, COPY, MAIL,
                                            PROPERTY, copy)
from test_startup_usb_report_queue import ERROR_KEY, FLAG, NEW
from test_startup_usb_report_owner import FIRST
from test_startup_usb_report_wake import TAIL
from test_usb_replay import bundle, run, v, verify_v33

DUE = AT+30000
PACKET, SLOT = 0x115800, 0x115840
HANDLER, DECISION = 0xfe0eef6a, 0xfe0ef026


def timeout(r, stage, role):
    entry, frame = blocked(r, stage, role)
    following = RX_LIMIT if stage == "receive" else None
    service(r, DUE-1, IDLE, DUE)
    service(r, DUE, POWER_TASK, following)
    resume(r, frame, False, following)
    expire(r)
    return entry


def report(r, clear=False):
    v.require(r.load(0x5c78) == HANDLER+1 and r.load(FLAG) == 1 and r.load(FIRST) == 29
              and r.load(CURRENT) == POWER_TASK and r.load(MAIL) == THREAD,
              "prior USB diagnostic retained")
    r.code.append((ASSERT, ASSERT+4))
    until(r, ASSERT, HANDLER)
    v.require(r.cpu.reg_read(REGS[2]) == 0x24c, "processor timeout line")
    if clear:
        r.store(FLAG, 0)
    # Present the current test task in the one-entry task lookup used by
    # the diagnostic. Restore the original USB entry after the task switch.
    table = r.load(0x467c)
    r.store(0x467c, POWER_TASK)
    r.store(POWER_TASK+64, 1)

    def name(task, dest):
        r.store(dest, r.load(POWER_TASK))
        return 0

    steps = []
    if clear:
        steps = [(0xfe3f4438, (2, None), name), (0xfe465788, (None, None, None, 0x24c), 0),
                 *[(LOG, (139, 6), 0)]*3, (ALLOC, (16,), PACKET),
                 (COPY, (PACKET+12, None, 4), copy(r)), (NEW, (16,), SLOT), *TAIL]
    until(r, HANDLER+1, DECISION, *steps)
    v.require(r.load(FLAG) == 1 and r.load(CURRENT) == POWER_TASK
              and r.load(MAIL+16) == CAPACITY and r.load(MAIL) == (0 if clear else THREAD),
              "conditional report delivery")
    if clear:
        v.require(words(r, PACKET) == (1, ERROR_KEY, 4, 29)
                  and words(r, SLOT) == (PROPERTY, 6, PACKET, 16), "second diagnostic")
    until(r, DECISION+1, SWITCH)
    r.store(0x467c, table)
    v.require(r.load(CURRENT) == (THREAD if clear else IDLE)
              and suspended(r, MANAGER) and suspended(r, POWER_TASK)
              and not r.load(semaphore(r, OWNER)+8) and not r.load(semaphore(r, ACK)+8)
              and not r.load(DONE+8), "both senders suspended")
    return r.cpu.context_save()


def trial(r, stage, role, clear):
    timeout(r, stage, role)
    report(r, clear)


def exercise(r):
    trial(r, "header", 0, False)


def sweep(rom):
    for stage in STAGES:
        for role in (0, 1):
            for clear in (False, True):
                r = Replay(rom)
                trial(r, stage, role, clear)
                print("PASS: assert", stage, role, "cleared" if clear else "retained",
                      "property selected", r.load(CURRENT) == THREAD, "two suspended")


if __name__ == "__main__":
    run("v580", exercise, [], "64 processor assertions with the original USB report flag retained")
    sweep(bundle(Path(sys.argv[1]), Path(sys.argv[2]), verify_v33)[0])
