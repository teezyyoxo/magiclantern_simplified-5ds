# SPDX-License-Identifier: GPL-2.0-or-later
"""V1151–1160. Follow initialized USB data from the boot copy to driver creation."""
from pathlib import Path
import sys

from unicorn import UC_HOOK_CODE, UC_HOOK_MEM_WRITE
from unicorn.arm_const import UC_ARM_REG_PC

from test_services import Replay
from test_startup_usb_client_queue import ALT, CALLBACK, DRIVER, OWNER, RECORD
from test_startup_usb_client_switch import BOOT, HEAP, POOL, TABLE, cold
from test_startup_usb_resume_sources import DEFAULTS, slots
from test_usb_replay import bundle, run, v, verify_v33

COPY, END = 0xfe0a00da, 0xfe0a00fe
DATA, ZERO, LIMIT = 0x4000, 0x1a770, 0x71928
INIT = 0xfe49d5b0


def boot(r, fill):
    cpu = r.cpu
    v.require([r.load(0xfe0a0120+i) for i in range(0, 16, 4)] == [BOOT, DATA, ZERO, LIMIT],
              "data and clear descriptors")
    cpu.mem_map(0x3000, 0x6f000)
    cpu.mem_write(DATA-4, bytes([fill])*(LIMIT-DATA+8))
    r.code = []
    writes = []

    def note(cpu, access, address, size, value, user):
        writes.append((cpu.reg_read(UC_ARM_REG_PC), address, size, value))

    # On this Unicorn build, tracing stores across the conditional branch
    # can skip the clear-limit load. Run the contiguous loops without hooks,
    # then compare the full ranges and trace only the subsequent installer.
    cpu.hook_del(r.step_hook)
    try:
        cpu.emu_start(COPY+1, END, timeout=4000000)
    finally:
        r.step_hook = cpu.hook_add(UC_HOOK_CODE, r.step)
    v.require(cpu.mem_read(DATA, ZERO-DATA) == cpu.mem_read(BOOT, ZERO-DATA),
              "initialized range")
    v.require(cpu.reg_read(UC_ARM_REG_PC) == END and cpu.mem_read(ZERO, LIMIT-ZERO)
              == bytes(LIMIT-ZERO) and all(cpu.mem_read(a, 4) == bytes([fill])*4
              for a in (DATA-4, LIMIT)), "clear boundaries")
    v.require(slots(r) == DEFAULTS and not any(r.load(x) for x in
              (DRIVER, DRIVER+12, ALT, RECORD+32, TABLE))
              and r.load(DRIVER+96) == 0xfe49d899, "distinct client and reply defaults")
    cpu.hook_add(UC_HOOK_MEM_WRITE, note, begin=DRIVER+72, end=DRIVER+103)
    cpu.hook_add(UC_HOOK_MEM_WRITE, note, begin=OWNER, end=OWNER+19)
    return writes


def create(r, pool, task):
    calls = [(0xfe3f4360, (None, 25, 0, 0xfe49d34b, 0), task)]
    if task & 1:
        calls.extend([(0xfe3f4530, (49, 6), 0), (0xfe54d084, (None, None, 196), 0)])
    calls.extend([(0xfe3f43f8, (None, 1), 70), (0xfe3f43f8, (None, 0), 72),
                  (0xfe3f4470, (None, 10), 74), (0xfe49b58c, (), 42),
                  (0xfe3f4508, (1024,), HEAP if pool else 0)])
    if pool:
        calls.extend([(0xfe3f4288, (HEAP, 1024), POOL), (0xfe2e3050, (POOL,), 1024),
                      (0xfe3f4530, (49, 1), 0)])
    calls.extend([(0xfe415994, (DRIVER+32, DRIVER+36), 0), (0xfe0f1570, (), 0),
                  (0xfe3f4528, (), 0)])
    r.code.append((INIT, 0xfe49d67a))
    Replay.call(r, INIT+1, (49, 25), 0, *calls)
    v.require([r.load(DRIVER+i) for i in (12, 16, 20, 24, 44, 64, 68)]
              == [1, 70, 72, 74, POOL if pool else 0, task, 49], "initialized driver")
    before = bytes(r.cpu.mem_read(DRIVER, 112))
    Replay.call(r, INIT+1, (50, 26), 0)
    v.require(r.cpu.mem_read(DRIVER, 112) == before, "repeat did not recreate driver")


def trial(r, fill, pool, task):
    writes = boot(r, fill)
    create(r, pool, task)
    v.require(not writes and slots(r) == DEFAULTS and not r.load(OWNER),
              "creation did not install the client")


def exercise(r):
    for pool in (False, True):
        cold(r, pool)
        v.require(slots(r) == DEFAULTS and r.load(DRIVER+96) == CALLBACK
                  and r.load(ALT+48) == CALLBACK and r.load(OWNER) == 1, "separate registration")


if __name__ == "__main__":
    run("v1160", exercise, [], "64 pairs of cold registrations with default reply slots")
    rom = bundle(Path(sys.argv[1]), Path(sys.argv[2]), verify_v33)[0]
    for fill in (90, 165):
        for pool in (False, True):
            for task in (66, 67):
                trial(Replay(rom), fill, pool, task)
                print("PASS: image", fill, pool, task, "defaults preserved")
