# SPDX-License-Identifier: GPL-2.0-or-later
"""V1250 companion. Contrast a repeated client start with direct state registration."""
from pathlib import Path
import sys

from unicorn import UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_LR, UC_ARM_REG_SP

from test_services import Replay
from test_startup_usb_callback_setup import OWNER, REGISTER, TAIL, packet
from test_startup_usb_first_state import (CALLBACK, DEFAULTS, DRIVER, LOG, PROFILES, TABLE, gate,
                                          sample, slots, start, until, wake, watch, worker)
from test_startup_usb_gate_queue import SWITCH
from test_startup_usb_initial_delivery import DECODE, ENTRY, LOOP, OPEN, TRACE, opening, release
from test_usb_replay import bundle, v, verify_v33

FIRST, SECOND = 0x385600, 0x385640


def receive(r, pc, address, code, *calls):
    until(r, pc, DECODE, *calls, *release(r, address))
    v.require(r.load(r.cpu.reg_read(UC_ARM_REG_SP)+96) == code and r.load(address) == 0xa5a5a5a5,
              "delivered state copy")
    if code == 3:
        until(r, DECODE+1, LOOP)


def trial(r, cut, profile, direct):
    client, manager = start(r, cut)
    sample(r, PROFILES[profile])
    events = []
    watch(r, events)
    active = int(profile in ("two", "retry", "last"))
    v.require(r.load(DRIVER) == active and r.load(OWNER) == 1, "after sample")
    saved = r.cpu.context_save()
    # The normal repeat goes through the original client creation guard.
    guard = []
    token = r.cpu.hook_add(UC_HOOK_CODE, lambda *_: guard.append(r.load(OWNER)),
                           begin=0xfe5729c8, end=0xfe5729c8)
    try:
        Replay.call(r, REGISTER+1, (66, 25, 4), 0, *TAIL[:2])
    finally:
        r.cpu.hook_del(token)
    v.require(guard == [1] and not events and r.load(worker.Q) == worker.CLIENT and not r.load(TABLE),
              "guard prevents a second state read")
    if not direct:
        r.cpu.context_restore(saved)
        wake(r, manager)
        return "waiting"

    # A separate control calls the setter directly. Do not change the
    # provider word, selector or client registration flag.
    calls = []
    for address, value in ((FIRST, 0), (SECOND, active)):
        calls.extend([(LOG, (50, 1, None, value), 0), *packet(r, address, 2 if value else 3)])
    Replay.call(r, 0xfe310e31, (CALLBACK, 0), 0, *calls)
    v.require(events == [(CALLBACK-1, 0, 0), (CALLBACK-1, 0, active)]
              and not r.load(worker.Q) and r.load(worker.Q+16) == 0x10010,
              "one direct close and one queued state")
    r.cpu.context_restore(saved)
    gate.order(r, worker.WORKER, worker.CLIENT)
    until(r, worker.SEND+1, SWITCH)
    gate.order(r, worker.CLIENT, worker.MANAGER)
    v.require(r.load(worker.CURRENT) == worker.CLIENT and not r.load(TABLE), "client first")
    r.cpu.context_restore(client)
    receive(r, r.cpu.reg_read(UC_ARM_REG_LR), FIRST, 3)
    receive(r, LOOP+1, SECOND, 2 if active else 3, TRACE)
    if active:
        r.code.extend([(OPEN, ENTRY), (0xfe310d94, 0xfe310dc8), (0xfe310dfc, 0xfe310e30),
                       (0xfe310fe8, 0xfe311000)])
        v.require(opening(r, 0) == (0, 0) and slots(r) == DEFAULTS, "no early handle")
        return "diagnostic"
    until(r, LOOP+1, SWITCH, TRACE)
    v.require(r.load(worker.CURRENT) == worker.MANAGER and r.load(worker.Q) == worker.CLIENT,
              "both closes drained")
    return "closes"


if __name__ == "__main__":
    rom = bundle(Path(sys.argv[1]), Path(sys.argv[2]), verify_v33)[0]
    for cut in range(4):
        for profile in ("off", "one", "two", "retry", "last", "fallback"):
            for direct in (False, True):
                result = trial(Replay(rom), cut, profile, direct)
                print("PASS: active", cut, profile, direct, result)
