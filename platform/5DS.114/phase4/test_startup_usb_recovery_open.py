# SPDX-License-Identifier: GPL-2.0-or-later
"""V189. Construct an alternate driver object for the client callback checks."""
from test_services import Replay
from test_startup_usb_client_gate import BLOCK, copy, prepare
from test_startup_usb_client_queue import ALT
from test_usb_replay import run, v

MAKE, VALID = 0xfe49670c, 0xfe498570
DRIVER, TEMPLATE = BLOCK+2560, 0xfea00f50


def construct(r, address, handle):
    r.code.extend([(MAKE, 0xfe496736), (VALID, 0xfe498586)])
    Replay.call(r, MAKE+1, (), address, (0xfe3f4508, (92,), address),
                (0xfe3f44e8, (address, TEMPLATE, 92), copy(r)),
                (0xfe3f43f8, (None, 1), handle), (0xfe3f4368, (None, 0), handle+2))
    v.require(r.cpu.mem_read(address, 56) == r.cpu.mem_read(TEMPLATE, 56)
              and r.load(address+56) == handle and r.load(address+60) == handle+2
              and r.cpu.mem_read(address+64, 28) == r.cpu.mem_read(TEMPLATE+64, 28),
              "constructor fields")
    Replay.call(r, VALID+1, (address,), 1)


def exercise(r):
    prepare(r)
    before = r.load(ALT+24)
    for index in (0, 1):
        construct(r, DRIVER+128*index, 100+index*4)
    v.require(r.load(ALT+24) == before, "construction separate from publication")


if __name__ == "__main__":
    run("v189", exercise, [], "128 alternate driver constructions and 128 validated handles")
