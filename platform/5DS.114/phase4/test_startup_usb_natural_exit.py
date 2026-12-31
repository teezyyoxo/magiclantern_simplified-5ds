# SPDX-License-Identifier: GPL-2.0-or-later
"""V282. Dispatch command 22 when no timeout or resume was supplied."""
from test_startup_usb_gate_review import CLOCK, LOG, OUT, POST, PROGRAM, constructor, post
from test_startup_usb_handoff_decode import DECODED
from test_startup_usb_natural_wait import (CLIENT, CURRENT, DECODE, DONE, HEAD, RECORD,
                                          SWITCH, UC_ARM_REG_LR, WORKER, order, timely, until)
from test_usb_replay import run, v


def stamp(ms):
    return divmod(ms*1000000, 1000000000)


def origin(r, ms):
    def now(sec, ns):
        s, n = stamp(ms)
        r.store(sec, s)
        r.store(ns, n)
        return 0
    return (CLOCK, (None, None), now)


def enable(r, worker, ms=20):
    r.code.append((POST, POST+4))
    r.cpu.mem_write(CLIENT+60, bytes([128, 1]))
    until(r, DECODE+1, SWITCH, *constructor(r), (LOG, (49, 1), 0), post(r, 22)[0],
          origin(r, ms), (PROGRAM, stamp(ms+10000), 0))
    order(r, WORKER)
    v.require(r.load(CURRENT) == WORKER and r.load(HEAD) == CLIENT+40 and r.load(DONE) == CLIENT
              and r.load(DONE+8) == 0xffffffff and not r.load(RECORD+36), "waiting for 22")
    client = r.cpu.context_save()
    r.cpu.context_restore(worker)
    until(r, r.cpu.reg_read(UC_ARM_REG_LR), DECODED)
    v.require(r.load(OUT) == 22, "driver message")
    return client


def exercise(r):
    enable(r, timely(r))


if __name__ == "__main__":
    run("v282", exercise, [], "64 clean command 22 waits with the first completion already consumed")
