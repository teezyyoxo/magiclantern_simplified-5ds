# SPDX-License-Identifier: GPL-2.0-or-later
"""V287. Deliver an interrupt through the handler registered during clean startup."""
from test_startup_usb_gate_release import READY, idle_call
from test_startup_usb_gate_review import (CHECK, IDLE, STACK, STOP, TRACE, UC_ARM_REG_LR,
                                          UC_ARM_REG_SP)
from test_startup_usb_handoff_receive import SWITCH, order
from test_startup_usb_natural_repeat import ALLOC, FIRST, ISR, LOG
from test_startup_usb_natural_return import Q
from test_startup_usb_natural_stop import (CLIENT, CURRENT, DONE, LOOP, QUEUE, WORKER, direct,
                                          finish, until)
from test_usb_replay import run, v


def irq(r):
    worker = finish(r, direct(r))
    running = r.cpu.context_save()
    r.store(IDLE+8, 31)
    r.store(IDLE+48, IDLE)
    idle_call(r, READY, 0, IDLE, 0, 0)
    r.cpu.context_restore(running)
    until(r, LOOP+1, SWITCH, TRACE)
    client = r.cpu.context_save()
    v.require(r.load(CURRENT) == IDLE and r.load(Q) == CLIENT and r.load(QUEUE) == WORKER,
              "waiting before interrupt")
    r.code.append((ISR, 0xfe49d0f2))
    r.store(CURRENT+4, 1)
    r.cpu.reg_write(UC_ARM_REG_SP, STACK-12288)
    r.cpu.reg_write(UC_ARM_REG_LR, STOP+1)
    until(r, ISR+1, STOP, (0xfe3f4440, (), 7), (LOG, (49, 1), 0), (ALLOC, (12,), FIRST),
          (0xfe3f3daa, (7,), 0))
    order(r, WORKER)
    v.require(r.load(CURRENT) == IDLE and not r.load(QUEUE) and r.load(FIRST) == 21
              and not r.load(DONE+8) and r.load(Q) == CLIENT, "interrupt wake")
    r.store(CURRENT+4, 0)
    r.cpu.reg_write(UC_ARM_REG_LR, STOP+1)
    until(r, CHECK, SWITCH)
    v.require(r.load(CURRENT) == WORKER, "worker selected on check")
    return client, worker


def exercise(r):
    irq(r)


if __name__ == "__main__":
    run("v287", exercise, [], "64 registered interrupt entries delivering a late notice to the blocked worker")
