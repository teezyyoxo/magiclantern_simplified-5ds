# SPDX-License-Identifier: GPL-2.0-or-later
"""V208. Route the actual open through the waiting client queue."""
from test_startup_usb_access_budget import POST
from test_startup_usb_client_gate import OWNER
from test_startup_usb_priority_block import (CLIENT, CURRENT, DRIVER, HANDLE, MANAGER, OUT, Q, order, wait)
from test_startup_usb_source_caller import (BEFORE, CLAIM, DECIDE, DECISION, DEST, INFO, NOTE,
                                            NOTIFY, PREFIX, REGS, RELEASE, SAVED, STACK, STOP,
                                            UC_ARM_REG_LR, UC_ARM_REG_SP, WAIT, open_post, post,
                                            segment, setup_call, state, timer)
from test_usb_replay import run, v


def waiting_open(r, driver=False):
    setup_call(r)
    manager = r.code.copy()
    saved = wait(r, driver)
    r.code.extend(manager)
    r.store(OWNER+4, HANDLE)
    r.cpu.reg_write(UC_ARM_REG_SP, STACK-4096)
    r.cpu.reg_write(UC_ARM_REG_LR, STOP+1)
    r.cpu.reg_write(REGS[0], 0)
    r.cpu.reg_write(REGS[1], 65)
    # Supply the command 24 send, then enter the real client send service.
    r.cpu.ctl_remove_cache(BEFORE, BEFORE+8)
    r.code.remove((POST, POST+4))
    segment(r, DECIDE+1, 0xfe49d912, [DECISION, *PREFIX, INFO, CLAIM, *post(r, 24)])
    r.code.append((POST, POST+4))
    start = open_post(r)
    segment(r, 0xfe49d913, BEFORE, [WAIT, *start[:4], start[-1]])
    v.require(r.load(OUT) == DEST and r.load(DEST) == 2 and not r.load(Q+12)
              and r.load(CURRENT) == MANAGER and state(r) == (0, 0, 0, 0)
              and not r.load(SAVED), "delivered with manager current")
    order(r, MANAGER, *([DRIVER] if driver else []), CLIENT)
    return saved


def exercise(r):
    for extra in (False, True):
        waiting_open(r, extra)
        segment(r, BEFORE+1, STOP, [RELEASE, NOTE, NOTIFY, timer(76)])
        v.require(state(r) == (2, 2, 2, 0) and r.load(CURRENT) == MANAGER
                  and r.load(SAVED) == 76 and r.load(OUT) == DEST, "timer before client")


if __name__ == "__main__":
    run("v208", exercise, [], "128 actual open posts with direct delivery before selection")
