# SPDX-License-Identifier: GPL-2.0-or-later
"""V247. Deliver a completion, then service the deadline before the manager runs."""
from test_startup_usb_gate_ready import (CURRENT, DONE, HEAD, MANAGER, REARM, REGS, WORKER,
                                         order, park, ready, resume, signal)
from test_startup_usb_gate_route import publish
from test_startup_usb_gate_timer import STACK, STOP, UC_ARM_REG_LR, UC_ARM_REG_SP, segment
from test_startup_usb_tick_slice import TICK
from test_startup_usb_tick_return import EXIT, NEXT, OLD
from test_usb_replay import run, v


def interrupt(r, ms=15000):
    worker = r.cpu.context_save()
    r.code.extend([(0x80001976, 0x8000197a), (EXIT-1, 0x80000b10), (0x800008ee, 0x800008f2)])
    r.store(CURRENT+4, 1)
    r.cpu.reg_write(UC_ARM_REG_SP, STACK-12288)
    r.cpu.reg_write(UC_ARM_REG_LR, STOP+1)
    for reg, value in zip(REGS, divmod(ms*1000000, 1000000000)):
        r.cpu.reg_write(reg, value)
    segment(r, TICK, STOP, [(REARM, (15, 0), 0)] if ms < 15000 else [])
    r.store(CURRENT+4, 0)
    for reg, ptr in zip(REGS, (NEXT, OLD)):
        r.store(ptr, 0)
        r.cpu.reg_write(reg, ptr)
    r.cpu.reg_write(UC_ARM_REG_LR, STOP+1)
    segment(r, EXIT, STOP, [])
    v.require(not r.load(NEXT) and not r.load(OLD), "no switch on return")
    r.cpu.context_restore(worker)
    v.require(r.load(CURRENT) == WORKER, "worker at timer return")


def exercise(r):
    _, manager = ready(r)
    interrupt(r, 14999)
    v.require(r.load(DONE) == MANAGER and r.load(HEAD) == MANAGER+40, "early timer")
    signal(r)
    interrupt(r)
    order(r, WORKER, MANAGER)
    v.require(not r.load(HEAD) and not r.load(DONE+8), "single wake")
    park(r)
    resume(r, manager)
    publish(r)


if __name__ == "__main__":
    run("v247", exercise, [], "64 command 24 signals followed by timer service before manager dispatch")
