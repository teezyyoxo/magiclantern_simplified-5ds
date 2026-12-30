# SPDX-License-Identifier: GPL-2.0-or-later
"""V106. Run cold USB registration from the V34 initialized data."""
from unicorn.arm_const import UC_ARM_REG_SP

from test_services import STACK
from test_startup_usb_access_budget import BLOCK, LOG
from test_startup_usb_client_queue import (ALT, CALLBACK, CLIENT, DECODE, DRIVER, LOOP, OWNER,
                                           PACKET, START_CODE, posted, prepare, receive, segment)
from test_startup_usb_line_selection import INIT, START, LINE, TABLE
from test_usb_replay import run, v

HEAP = BLOCK+1024
POOL = BLOCK+2048
BOOT = 0xfeeaa720


def cold(r, pool):
    prepare(r)
    for page in (0x4000, 0x20000, 0x32000):
        if not any(lo <= page <= hi for lo, hi, _ in r.cpu.mem_regions()):
            r.cpu.mem_map(page, 4096)
    for addr, size in ((0x451c, 64), (TABLE, 32), (ALT, 56), (DRIVER, 104)):
        r.cpu.mem_write(addr, bytes(r.cpu.mem_read(BOOT+addr-0x4000, size)))
    r.cpu.mem_write(OWNER, bytes(20))
    v.require([r.load(addr) for addr in (ALT, DRIVER, DRIVER+8, TABLE, TABLE+16)]
              == [0, 0, 0, 0, 1], "cold states")
    r.code.extend([*START_CODE, (INIT, 0xfe0f0bcc), (START, LINE), (0xfe323e6c, 0xfe323edc),
                   (0xfe49d5b0, 0xfe49d67a)])
    calls = [(LOG, (139, 5), 0), (0xfe4c3f74, (0,), 0), (0xfe4c3fc4, (), 0),
             (0xfe4dd8f0, (r.load(0xfea01000), 25), 0), (0xfe3f43f8, (None, 1), 60),
             (0xfe3f43f8, (None, 1), 62), (0xfe49670c, (), 64),
             (0xfe3f4360, (None, 25, 0, 0xfe49d34b, 0), 66),
             (0xfe3f43f8, (None, 1), 70), (0xfe3f43f8, (None, 0), 71),
             (0xfe3f4470, (None, 10), 72), (0xfe49b58c, (), 42),
             (0xfe3f4508, (1024,), HEAP if pool else 0)]
    if pool:
        calls.extend([(0xfe3f4288, (HEAP, 1024), POOL), (0xfe2e3050, (POOL,), 1024),
                      (LOG, (49, 1), 0)])
    calls.extend([(0xfe415994, (DRIVER+32, DRIVER+36), 0), (0xfe0f1570, (), 0),
                  (0xfe3f4528, (), 0), (0xfe4c4086, (), 0), (0xfe2e49c8, (), 0),
                  (0xfe326098, (36, 10), 82), (0xfe3f4470, (None, 16), 81),
                  (0xfe3f4368, (None, 0), 83), (0xfe3f4360, (None, 25, 0, CLIENT+1, 0), 84)])
    for ptr in (PACKET, PACKET+64):
        calls.extend([(LOG, (50, 1, None, 0), 0), *posted(r, ptr, 3)])
    calls.extend([(0xfe40d88e, (), 0), (0xfe11b08c, (), 0)])
    r.cpu.reg_write(UC_ARM_REG_SP, STACK)
    segment(r, INIT+1, 0xfe0f0bcc, calls)
    v.require([r.load(DRIVER+i) for i in (0, 8, 12, 16, 20, 24, 44, 60, 96)]
              == [0, 0, 1, 70, 71, 72, POOL if pool else 0, 42, CALLBACK]
              and r.load(ALT+48) == CALLBACK and not r.load(TABLE), "cold registration")


def exercise(r):
    for pool in (False, True):
        cold(r, pool)
        r.cpu.reg_write(UC_ARM_REG_SP, STACK-4096)
        segment(r, CLIENT+1, LOOP, [])
        for ptr in (PACKET, PACKET+64):
            receive(r, 3, ptr)
            segment(r, DECODE+1, LOOP, [])


if __name__ == "__main__":
    run("v106", exercise, [], "128 cold registrations and 256 close packets before any open")
