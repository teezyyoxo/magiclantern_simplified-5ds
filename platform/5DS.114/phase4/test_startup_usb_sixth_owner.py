# SPDX-License-Identifier: GPL-2.0-or-later
"""V223. Check the pending close at the USB stop timeout."""
from test_services import REGS
from test_startup_usb_client_start import REPORT
from test_startup_usb_sixth_switch import ALT, DRIVER, NEW, RECORD, TAKE, WAIT, segment, state, stop
from test_usb_replay import run, v


def exercise(r):
    stop(r, 9)
    r.cpu.ctl_remove_cache(REPORT, REPORT+8)
    segment(r, WAIT+1, REPORT, [(TAKE, (71, 10000), 9)])
    v.require(r.cpu.reg_read(REGS[2]) == 0x18c and not r.load(ALT+8) and not r.load(DRIVER+8)
              and r.load(RECORD+32) == NEW and r.load(NEW+80) and state(r) == (2, 2, 2, 0),
              "USB shutdown report retains client")


if __name__ == "__main__":
    run("v223", exercise, [], "64 command 23 expiry reports with both enable flags cleared")
