# SPDX-License-Identifier: GPL-2.0-or-later
"""V269. Keep the in-flight command and new stop in different buffers."""
from test_startup_usb_client_queue import TRACE
from test_startup_usb_gate_review import LOG, QUEUE, REGS, SIGNAL
from test_startup_usb_handoff_decode import DRIVER
from test_startup_usb_handoff_record import (CLOSE, DONE, LOOP, OUT, Q, RECORD, close, until)
from test_startup_usb_handoff_timing import DECODE, UC_ARM_REG_SP, release
from test_usb_replay import run, v

STOP_PACKET, WAIT23 = 0x385680, 0xfe49d7b0


def stopping(r):
    worker = close(r)
    until(r, LOOP+1, DECODE, TRACE, *release(r, CLOSE))
    v.require(r.load(r.cpu.reg_read(UC_ARM_REG_SP)+96) == 3 and r.load(Q+16) == 16,
              "self delivery")
    r.code.extend([(0xfe310d6c, 0xfe310d94), (0xfe49d782, 0xfe49d7cc)])
    until(r, DECODE+1, WAIT23, (0xfe2d5348, (RECORD+76, RECORD+80, RECORD+84), 0),
          (LOG, (49, 1), 0), (0xfe3f4508, (12,), STOP_PACKET))
    v.require([r.cpu.reg_read(reg) for reg in REGS[:2]] == [SIGNAL, 10000]
              and r.load(QUEUE+16) == 0x1000a and r.load(OUT) == 27 and r.load(STOP_PACKET) == 23
              and not r.load(DRIVER+8) and not r.load(DONE+8), "distinct commands")
    return worker


def exercise(r):
    stopping(r)


if __name__ == "__main__":
    run("v269", exercise, [], "64 close receives posting command 23 while command 27 awaits dispatch")
