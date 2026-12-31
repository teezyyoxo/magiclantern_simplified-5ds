# SPDX-License-Identifier: GPL-2.0-or-later
"""V291. Follow the next stop when the prior command has fully returned."""
from test_startup_usb_gate_review import DECODE, LOG, RECORD, TRACE
from test_startup_usb_handoff_close import STOP_PACKET, release
from test_startup_usb_natural_drive import PROGRAM, origin, stamp
from test_startup_usb_natural_timer import MARKER, RELEASE
from test_startup_usb_natural_usb import (CLIENT, CLOSE, CURRENT, DONE, FREE, HEAD,
                                         LOOP, NEXT, QUEUE, SWITCH, UC_ARM_REG_LR, WORKER,
                                         closed, order, until)
from test_usb_replay import run, v


def stop23(r):
    worker = closed(r)
    until(r, LOOP+1, DECODE, TRACE, *release(r, CLOSE))
    r.code.extend([(0xfe310d6c, 0xfe310d94), (0xfe49d782, 0xfe49d7cc),
                   (0xfe49df0c, 0xfe49df18)])
    r.store(MARKER, 0)
    until(r, DECODE+1, SWITCH, (0xfe2d5348, (RECORD+76, RECORD+80, RECORD+84), 0),
          (LOG, (49, 1), 0), (0xfe3f4508, (12,), STOP_PACKET),
          origin(r, 40), (PROGRAM, stamp(10040), 0))
    v.require(r.load(CURRENT) == WORKER and r.load(DONE) == CLIENT and r.load(HEAD) == CLIENT+40
              and r.load(QUEUE+16) == 10 and r.load(STOP_PACKET) == 23, "direct stop")
    client = r.cpu.context_save()
    r.cpu.context_restore(worker)
    until(r, r.cpu.reg_read(UC_ARM_REG_LR), NEXT, (FREE, (STOP_PACKET,), 0), (RELEASE, (49,), 0))
    order(r, WORKER, CLIENT)
    v.require(r.load(MARKER) == 1 and not r.load(DONE+8) and not r.load(DONE), "matched stop")
    return client


def exercise(r):
    stop23(r)


if __name__ == "__main__":
    run("v291", exercise, [], "64 stop requests directly received and signalled by their own worker")
