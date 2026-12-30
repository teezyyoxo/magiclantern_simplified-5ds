# SPDX-License-Identifier: GPL-2.0-or-later
"""V200. Continue cold registration into the manager factory on the same stack."""
from test_services import REGS
from test_startup_usb_client_gate import copy
from test_startup_usb_boot_fields import PACKET, registration, state
from test_startup_usb_client_gate import OWNER, segment
from test_usb_replay import run, v

MANAGER = 0xfe416e5c


def reach(r, pool, reply):
    # Re-establish the two stop boundaries before each independent pass.
    r.cpu.ctl_remove_cache(0xfe0f0bcc, 0xfe0f0bfe)
    r.cpu.ctl_remove_cache(MANAGER, 0xfe416f18)
    registration(r, pool)
    r.code.append((0xfe0f0bcc, 0xfe0f0bfc))
    calls = [(0xfe418644, (66, 25, 4), reply)]
    if reply:
        calls.append((0xfe3f4530, (139, 6, None, reply), 0))
    segment(r, 0xfe0f0bcd, MANAGER, calls)
    v.require([r.cpu.reg_read(reg) for reg in REGS[:3]] == [66, 25, 4]
              and r.load(0x5054) == 25 and r.load(OWNER+8) == 84
              and r.load(PACKET) == r.load(PACKET+64) == 3 and state(r) == (0, 0, 0, 0),
              "manager arguments after client creation")


ALLOC, CLEAR, BUILD = 0xfe464784, 0xfe3f4518, 0xfe4643fc
BASE, DISPATCH, JOB = 0x110000, 0x110200, 0x110300
COPY = 0xfe3f44e8


def install(r, pool, reply=0, address=BASE):
    reach(r, pool, reply)
    r.store(0x5040, 0)
    r.code.extend([(MANAGER, 0xfe416ef8), (0xfe2b49f8, 0xfe2b4a18)])
    calls = [(COPY, (None, 0xfe7452f0, 32), copy(r)),
             (0xfe46587a, (None, 0xfe416e4d), 0), (ALLOC, (66, 144), address)]
    if address:
        def zero(dest, length):
            r.cpu.mem_write(dest, bytes(length))
            return 0
        calls.extend([(CLEAR, (BASE, 144), zero),
                      (0xfe3f44b8, (None, 0, 0xfe9f7b40, 50, 2), DISPATCH)])
    segment(r, MANAGER+1, BUILD if address else 0xfe0f0bfc, calls)
    if address:
        v.require([r.cpu.reg_read(reg) for reg in REGS] == [r.load(0xfe7452ec), 25, 0, 1200]
                  and r.load(BASE+8) == DISPATCH and not r.load(0x5040), "task request")


def exercise(r):
    for pool in (False, True):
        for reply in (0, 5):
            r.cpu.ctl_remove_cache(BUILD, BUILD+8)
            install(r, pool, reply)


if __name__ == "__main__":
    run("v200", exercise, [], "256 cold manager requests with client and manager priority 25")
