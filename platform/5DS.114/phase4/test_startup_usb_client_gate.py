# SPDX-License-Identifier: GPL-2.0-or-later
"""V101. Check which client messages survive the object check at startup."""
from unicorn.arm_const import UC_ARM_REG_SP

from test_services import STACK
from test_startup_usb_access_budget import BLOCK, LOG, setup
from test_startup_usb_bus_worker import segment
from test_startup_usb_client_wait import CLIENT, RECEIVE_CLIENT
from test_startup_usb_resume_sources import OWNER, RECORD, TEMPLATE
from test_usb_replay import run, v

LOOP, DECODE = 0xfe5722c2, 0xfe5722cc
PACKET = BLOCK+256
TRACE = (LOG, (50, 1), 0)


def prepare(r):
    setup(r)
    for page in (0x9000, 0x30000):
        if not any(lo <= page <= hi for lo, hi, _ in r.cpu.mem_regions()):
            r.cpu.mem_map(page, 4096)
    r.code = [(CLIENT, 0xfe572476), (RECEIVE_CLIENT, 0xfe572f7e)]
    r.store(OWNER+4, 81)
    r.store(OWNER+16, 82)
    r.store(RECORD+32, 0)
    r.store(RECORD+40, 0)
    r.store(RECORD+36, 0)
    r.cpu.reg_write(UC_ARM_REG_SP, STACK)
    segment(r, CLIENT+1, LOOP, [])


def copy(r):
    def move(dest, src, length):
        r.cpu.mem_write(dest, bytes(r.cpu.mem_read(src, length)))
        return dest
    return move


def receive(r, number, packet=PACKET):
    def take(queue, dest, timeout):
        r.store(dest, packet)
        return 0

    def release(pool, ptr):
        r.cpu.mem_write(ptr, bytes([0xa5])*36)
        return 0

    v.require(r.load(packet) == number, "client packet")
    segment(r, LOOP+1, DECODE, [
        TRACE, (0xfe3f4498, (81, None, 0), take),
        (0xfe3f44e8, (None, packet, 36), copy(r)), (0xfe3261ce, (82, packet), release), TRACE])
    v.require(r.load(packet) == 0xa5a5a5a5 and r.load(r.cpu.reg_read(UC_ARM_REG_SP)+96) == number,
              "client retained the copy")


def supply(r, number):
    r.cpu.mem_write(PACKET, bytes(36))
    r.store(PACKET, number)
    receive(r, number)


def exercise(r):
    for number, target in ((10, 0xfe57289e), (11, 0xfe5728c2)):
        prepare(r)
        for obj in (0, BLOCK):
            r.store(RECORD+32, obj)
            r.store(BLOCK+80, r.load(TEMPLATE+80) ^ 1)
            supply(r, number)
            segment(r, DECODE+1, LOOP, [(LOG, (None, 1, None, number, obj), 0)])
        r.store(BLOCK+80, r.load(TEMPLATE+80))
        supply(r, number)
        segment(r, DECODE+1, target, [])
    prepare(r)
    supply(r, 2)
    segment(r, DECODE+1, 0xfe57233a, [])
    v.require(not r.load(RECORD+32), "open without an object")


if __name__ == "__main__":
    run("v101", exercise, [], "448 client receives, 256 ignored messages and 64 opens")
