# SPDX-License-Identifier: GPL-2.0-or-later
"""V293. Run the command 24 sleep on the same timer list as the manager."""
from test_startup_usb_gate_queue import (CLIENT, CURRENT, DONE, HEAD, LOCK, MANAGER, OUT, Q,
                                         QUEUE, RING, SWITCH, WORKER, order, queue)
from test_startup_usb_gate_release import IDLE, READY, idle_call
from test_startup_usb_gate_wake import DRIVER, FREE, GIVE, PIN, STACK, UC_ARM_REG_SP
from test_startup_usb_handoff_decode import until
from test_startup_usb_natural_exit import PROGRAM, origin, stamp
from test_usb_replay import run, v


def sleeping(r):
    client, manager = queue(r)
    r.store(IDLE+8, 31)
    r.store(IDLE+48, IDLE)
    idle_call(r, READY, 0, IDLE, 0, 0)
    r.cpu.mem_write(WORKER+60, bytes([128, 1]))
    r.store(PIN, 0)
    r.store(DRIVER+48, RING)
    r.code.extend([(0xfe49d34a, 0xfe49d5b0), (0xfe49cdfa, 0xfe49cebc), (GIVE, GIVE+10)])
    r.cpu.reg_write(UC_ARM_REG_SP, STACK-8192)
    until(r, 0xfe49d34b, SWITCH, (FREE, (OUT,), 0), (0xfe49cdc4, (), 0),
          (0xfe311b20, (), 0), (0xfe49cc24, (), 0), (0xfe311b44, (), 0),
          origin(r, 0), (PROGRAM, stamp(20), 0))
    order(r, IDLE, priority=31)
    v.require(r.load(CURRENT) == IDLE and r.load(DONE) == MANAGER and r.load(Q) == CLIENT
              and r.load(QUEUE+16) == 10 and not r.load(LOCK+8), "all three off row")
    v.require(r.load(HEAD) == WORKER+40 and r.load(HEAD+4) == MANAGER+40
              and r.load(WORKER+56) == 20000000 and r.load(MANAGER+52) == 15, "timer pair")
    return client, manager, r.cpu.context_save()


def exercise(r):
    sleeping(r)


if __name__ == "__main__":
    run("v293", exercise, [], "64 native worker sleeps sharing the timer list with the setup waiter")
