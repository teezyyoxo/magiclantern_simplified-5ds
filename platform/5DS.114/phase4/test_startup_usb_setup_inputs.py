# SPDX-License-Identifier: GPL-2.0-or-later
"""V90. Exercise the registered channel input separately from final status."""
from pathlib import Path
import sys

from unicorn import UC_HOOK_CODE, UC_HOOK_MEM_READ
from unicorn.arm_const import UC_ARM_REG_LR, UC_ARM_REG_PC, UC_ARM_REG_SP

from test_services import REGS, Replay, STACK
from test_startup_usb_access_budget import ACCESS, DRIVER, GIVE, LOG, READ
from test_startup_usb_bus_worker import segment
from test_startup_usb_flag_owners import BUS
from test_startup_usb_setup_budget import CONTROL, ENTRY, LEVEL, SLEEP, start
from test_startup_usb_setup_chain import configure, plan
from test_startup_usb_setup_poll import LINE, PIN, TABLE, WAIT
from test_startup_usb_setup_receive import RECEIVE
from test_startup_usb_setup_send import SEND
from test_usb_replay import bundle, v, verify_v33

REGISTERED = 0xd20b0050
DISABLED = (LOG, (0, 3), 0)


def registration(r):
    # Enter the initial registration branch with an empty pointer slot.
    r.store(TABLE+20, 0)
    r.cpu.reg_write(UC_ARM_REG_SP, STACK)
    r.code.extend([(0xfe0f0bb2, 0xfe0f0bbe), (0xfe310c78, 0xfe310c88)])
    segment(r, 0xfe0f0bb3, 0xfe310c86, [])
    v.require([r.load(TABLE+i) for i in (20, 24, 28)] == [REGISTERED, 49, 25],
              "input and setup arguments")


def rejected(r, ready):
    calls = [(SLEEP, (20,), 0), (BUS, (CONTROL, 4, 1), 0), (BUS, (CONTROL, 4, 17), 0),
             (0xfe311b20, (), 0)]
    for pc, args, result in start(r, False):
        if pc in (SEND, RECEIVE):
            if not ready:
                calls.append(DISABLED)
        elif pc not in (LINE, PIN):
            calls.append((pc, args, result))
    if not ready:
        calls[-1] = DISABLED
    return [*calls, (0xfe311b44, (), 0), (SLEEP, (20,), 0)]


def check(rom, ready, status, exhaust=False):
    r = Replay(rom)
    configure(r)
    registration(r)
    r.store(REGISTERED, ready << 16)
    r.store(LEVEL, status << 16)
    cpu = r.cpu
    pins, reads, sleeps = [], [], []
    original = plan(r)
    calls = original[:-13] if ready and not exhaust else rejected(r, ready)
    calls.extend(original[-13:] if status else [(GIVE, (55,), 0)])

    def pin(cpu, access, addr, size, value, data):
        if addr in (REGISTERED, LEVEL):
            pins.append(addr)

    def enter(cpu, pc, size, data):
        v.require(cpu.reg_read(REGS[3]) == (1, 4)[len(reads)], "channel")
        reads.append(0)
        sleeps.append(0)

    def service(cpu, pc, size, data):
        if pc == ACCESS and reads and sleeps[-1] < 500:
            reads[-1] += 1
            if reads[-1] % 10000 == 1:
                v.require(tuple(cpu.reg_read(x) for x in REGS[:3]) == (READ, 29, 0), "read")
        elif pc == SLEEP and reads and sleeps[-1] < 500:
            sleeps[-1] += 1
            v.require(cpu.reg_read(REGS[0]) == 20 and reads[-1] == 10000*sleeps[-1], "pause")
        else:
            return r.step(cpu, pc, size, data)
        cpu.reg_write(REGS[0], 0)
        cpu.reg_write(UC_ARM_REG_PC, cpu.reg_read(UC_ARM_REG_LR))

    cpu.hook_add(UC_HOOK_MEM_READ, pin, begin=LEVEL, end=REGISTERED+3)
    if exhaust:
        cpu.hook_del(r.step_hook)
        cpu.hook_add(UC_HOOK_CODE, enter, begin=WAIT, end=WAIT)
        for pc in {row[0] for row in calls}:
            cpu.hook_add(UC_HOOK_CODE, service, begin=pc, end=pc)
    Replay.call(r, ENTRY, (), 0, *calls, limit=140000000 if exhaust else 300000)
    n = 1003 if exhaust else (298 if ready else 3)
    v.require(pins == [REGISTERED]*n+[LEVEL], "separate channel and status reads")
    word = 2 if status else (7 if ready and not exhaust else 1)
    v.require((r.load(DRIVER), r.load(DRIVER+28)) == (int(status), word), "completion words")
    if exhaust:
        v.require(reads == [5000000]*2 and sleeps == [500]*2, "both waits exhausted")
    print("PASS: channel", ready, "status", status, "registered reads", n,
          "requested ms", 40+20*sum(sleeps), "final word", word)


if __name__ == "__main__":
    rom = bundle(Path(sys.argv[1]), Path(sys.argv[2]), verify_v33)[0]
    for ready in (False, True):
        for status in (False, True):
            check(rom, ready, status)
    check(rom, True, True, exhaust=True)
    print("LIMIT: supplied levels and samples. No device timing inferred.")
