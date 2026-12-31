# SPDX-License-Identifier: GPL-2.0-or-later
"""V290. Return the actual command 27 completion to its requesting client."""
from test_startup_usb_client_queue import LOOP, posted
from test_startup_usb_gate_ready import REARM
from test_startup_usb_gate_review import QUEUE
from test_startup_usb_handoff_record import CLOSE
from test_startup_usb_natural_drive import (CLIENT, CURRENT, DECODED, DONE, HEAD, NEXT, OUT, Q,
                                           SWITCH, UC_ARM_REG_LR, WORKER, order, pending27, state,
                                           until)
from test_startup_usb_natural_start import BEGIN27, FREE, READY, sample, writes
from test_usb_replay import run, v


def closed(r):
    client = pending27(r)
    r.code.append((BEGIN27, 0xfe49c6fa))
    until(r, DECODED+1, NEXT, (FREE, (OUT,), 0), sample(24, READY), *writes())
    order(r, WORKER, CLIENT)
    v.require(r.load(QUEUE+16) == 10 and not r.load(DONE+8), "27 alone")
    until(r, NEXT+1, SWITCH)
    worker = r.cpu.context_save()
    r.cpu.context_restore(client)
    batch = posted(r, CLOSE, 3)
    until(r, r.cpu.reg_read(UC_ARM_REG_LR), LOOP, (REARM, (0, 0), 0), *batch[:3], batch[-1])
    v.require(r.load(CURRENT) == CLIENT and not r.load(HEAD) and not r.load(DONE+8)
              and r.load(Q+16) == 0x10010 and r.load(CLOSE) == 3
              and state(r) == (2, 2, 1, 0), "close after matched 27")
    return worker


def exercise(r):
    closed(r)


if __name__ == "__main__":
    run("v290", exercise, [], "64 matched command 27 returns followed by client close messages")
