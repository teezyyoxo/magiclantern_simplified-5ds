# SPDX-License-Identifier: GPL-2.0-or-later
"""V78. Check diagnostic queue sizing and dispatch up to the first sleep."""
from pathlib import Path
import sys

from unicorn.arm_const import UC_ARM_REG_SP

from test_services import REGS, Replay, STACK
from test_startup_address_views import COPIES, bundle, v, verify_v33
from test_startup_usb_bus_worker import segment
from test_startup_usb_recovery_review import BODY, ENVELOPE, LOGGER, ROOT, TASK, words

FSM, RING, STORAGE = ROOT+1536, ROOT+1664, 0x104000
CREATE, SLEEP = 0xfe3f3e40, 0x1f98
CODE = [(0xfe0ef858, 0xfe0ef85c), (0xfe0ef94e, 0xfe0ef96a), (CREATE, CREATE+4),
        (0x38, 0x158), (0x2514, 0x2574), (0x2f84, 0x2fea), (0x2780, 0x27a0),
        (0x2338, 0x23f8), (0x2488, 0x2514), (0x2ac6, 0x2ae6)]


def check(rom):
    r = Replay(rom)
    cpu = r.cpu
    cpu.mem_map(0, 0x1b000)
    cpu.mem_map(ROOT, 4096)
    for index in (0, 2):
        src, low, high = COPIES[index]
        cpu.mem_write(low, rom[src:src+high-low])
    v.require(not r.load(LOGGER) and not r.load(0xb06c), "inactive diagnostic objects")
    r.code = CODE
    cpu.reg_write(UC_ARM_REG_SP, STACK)
    # Retain the setup register across the intervening service calls.
    segment(r, 0xfe0ef859, 0xfe0ef85c, [])
    name = r.load(0x3564)
    segment(r, 0xfe0ef94f, 0xfe0ef96a, [
        (0x10ea, (0x324,), ROOT), (0x10ea, (24,), TASK), (0x1b90, (4000,), STORAGE),
        (0x1b88, (1000, STORAGE, 0, name), 61),
        (0x203c, (name, 31, 0, 0x24db, TASK), 6), (0x10ea, (32,), FSM),
        (0x1db4, (0x3cc000, 0x40000, 0x20000), RING)])
    v.require(not cpu.reg_read(REGS[0]) and cpu.reg_read(UC_ARM_REG_SP) == STACK
              and r.load(LOGGER) == ROOT and r.load(ROOT+4) == TASK and r.load(ROOT+8) == FSM
              and r.load(TASK+16) == 122 and r.load(TASK+20) == 0x39
              and r.load(FSM+16) == 0x35c0 and r.load(FSM+24) == 2, "diagnostic setup")
    return r


def dispatch(r, state):
    cpu = r.cpu
    # Supply the envelope shape checked in the live queue experiment.
    # The producer's command arguments are data only. No device is mapped.
    cpu.mem_write(BODY, words(0xfdfa0000, 2, 0x20000))
    cpu.mem_write(ENVELOPE, words(ROOT, 14, BODY, 0))
    r.store(FSM+28, state)
    r.store(0xb068, 0)

    def receive(handle, dest, timeout):
        r.store(dest, ENVELOPE)
        return 0

    cpu.reg_write(REGS[0], TASK)
    cpu.reg_write(UC_ARM_REG_SP, STACK)
    segment(r, 0x24db, SLEEP, [(0x304c, (122, None, 0), receive), (0x1284, (ENVELOPE,), 0)])
    v.require(r.load(0x35c0+16*14+8*state+4) == 0x2ac7 and r.load(FSM+28) == state
              and r.load(0xb068) == r.load(BODY) and cpu.reg_read(REGS[0]) == 50,
              "message 14 handler and sleep request")


if __name__ == "__main__":
    image = bundle(Path(sys.argv[1]), Path(sys.argv[2]), verify_v33)[0]
    replay = check(image)
    for mode in (0, 1):
        dispatch(replay, mode)
    print("PASS: 1000 requested queue slots, two diagnostic states, both at 50 ms sleep")
    print("LIMIT: supplied creation and receive services. Stops before sleep and device access.")
