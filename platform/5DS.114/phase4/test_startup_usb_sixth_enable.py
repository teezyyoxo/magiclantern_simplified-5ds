# SPDX-License-Identifier: GPL-2.0-or-later
"""V218. Follow the level change to the installed client callback."""
from test_startup_usb_client_queue import PACKET, posted
from test_startup_usb_client_start import LOG
from test_startup_usb_sixth_open import (ALT, DRIVER, GIVE, NEW, RECORD, UPDATE, segment, shutdown)
from test_startup_usb_sixth_select import OTHER
from test_usb_replay import run, v

ENABLE = 0xfe49d738
CLOSE = PACKET+128


def notify(r, result=0):
    shutdown(r)
    r.code.extend([(UPDATE, 0xfe324248), (0xfe496ec2, 0xfe496ee2)])
    if not any(a <= 0x32000 <= b for a, b, _ in r.cpu.mem_regions()):
        r.cpu.mem_map(0x32000, 4096)
    r.cpu.mem_write(0x32f00, bytes(12))
    r.cpu.ctl_remove_cache(ENABLE, ENABLE+8)
    segment(r, UPDATE+1, ENABLE, [(0xfe4dd9d4, (2, OTHER, 0, 0, 0), result),
                                (LOG, (50, 1, None, 0), 0), *posted(r, CLOSE, 3),
                                (GIVE, (101,), 0)])
    v.require(r.load(CLOSE) == 3 and not r.load(ALT) and not r.load(DRIVER+8)
              and r.load(RECORD+32) == NEW, "close before USB enable")


def exercise(r):
    notify(r)


if __name__ == "__main__":
    run("v218", exercise, [], "64 alternate level drops posting a close before USB enable")
