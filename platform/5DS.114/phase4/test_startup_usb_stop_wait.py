# SPDX-License-Identifier: GPL-2.0-or-later
"""V156. Pause at the stop timeout report inside the client close."""
from test_services import REGS
from test_startup_usb_client_close import (DECODE, DROP, DRIVER, RECORD, RESET, TABLE,
                                            receive, request, segment)
from test_startup_usb_stop_event import OUT, RANGES, REPORT, WAIT, stop_post
from test_usb_replay import run, v


def diagnostic(r, reject):
    request(r, True)
    r.code.extend([*RANGES, (RESET, 0xfe310d94), (0xfe310ec2, 0xfe310efa)])
    r.store(TABLE+24, 49)
    r.store(TABLE+28, 0)
    r.store(DRIVER+48, OUT+512)
    obj = r.load(RECORD+32)
    receive(r, 3)
    segment(r, DECODE+1, REPORT, [*DROP, *stop_post(r, reject), (WAIT[0], WAIT[1], 9)])
    v.require(r.cpu.reg_read(REGS[2]) == 0x18c and not r.load(DRIVER+8)
              and r.load(TABLE) == 2 and obj and r.load(RECORD+32) == obj,
              "stop timeout before cleanup")


def exercise(r):
    diagnostic(r, False)
    diagnostic(r, True)


if __name__ == "__main__":
    run("v156", exercise, [], "128 stop diagnostics with the USB client still published")
