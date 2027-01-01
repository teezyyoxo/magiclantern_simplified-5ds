# SPDX-License-Identifier: GPL-2.0-or-later
"""V951–960. Restore the terminal property owner and run index five to task return."""
from pathlib import Path
import sys

from unicorn import UC_HOOK_CODE, UC_HOOK_MEM_WRITE
from unicorn.arm_const import UC_ARM_REG_LR, UC_ARM_REG_SP

from test_services import REGS, STACK, STOP, Replay
from test_startup_stage_fourth_consumer import (ALLOC, CALL, COMPLETE, CONSUMER, CURRENT, END,
                                                FREE, LOG, MACHINE, MATCH, PM, PROP, SEQ, SWITCH,
                                                Services, arrival, body, drain, fourth, initial, park,
                                                preserve_file, stage_three, stage_two, start,
                                                transport, until, words)
from test_startup_stage_fourth_recovery import CLIENT, clients, gui, page
from test_startup_stage_service_fifo import slot
from test_usb_replay import bundle, run, v, verify_v33

KEY, HOLDER = 0x80010000, 0x4524
DECLARE, OWNER, UPDATE, MSG = (0x35a000+64*i for i in range(4))
RECORD = 0x33ecc0  # Existing subscriber record in the cold replay.
PORT, RAM, CTRL = 0xd209f05c, 0xda000000, 0xdac00000


def property_turn(r, kind, packet, size, steps):
    # Capture the two stack positions independently. Each caller resumes
    # at its own posting instruction after the higher priority task parks.
    lr, sp = r.cpu.reg_read(UC_ARM_REG_LR), r.cpu.reg_read(UC_ARM_REG_SP)
    top = r.load(PROP+80)+64
    resume = r.load(top-12)
    v.require(r.load(CURRENT) == PROP and not r.load(slot(r, PROP)), "property wake")
    until(r, SWITCH+1, resume-1)
    v.require(r.cpu.reg_read(UC_ARM_REG_SP) == top, "receiver frame")
    until(r, resume, CALL, (0x1284, (MSG+kind*16,), 0))
    v.require(tuple(r.cpu.reg_read(reg) for reg in REGS) == (PM, kind, packet, size),
              "property envelope")
    v.require(body(r, [*steps, (FREE, (packet,), 0)]) == MACHINE, "property dispatch")
    park(r, PROP, CONSUMER)
    until(r, SWITCH+1, lr-1)
    v.require(r.cpu.reg_read(UC_ARM_REG_SP) == sp, "sender frame")
    return lr


def declare(r):
    # Replay the owner producer previously bounded in index three. The
    # zero initial word comes from the caller's stack. No owner is injected.
    saved = r.cpu.context_save()
    page(r, DECLARE)
    r.code.extend([(0xfe0f2c7a, 0xfe0f2d3c), (0xfe0f0f3c, 0xfe0f0f42), (0xfe46605c, 0xfe4660d4),
                   (0xfe34f856, 0xfe34fb02), (0xfe3518f0, 0xfe35190e),
                   (0xfe34d714, 0xfe34d8b2), (0xfe466168, 0xfe4661c8)])
    r.cpu.reg_write(UC_ARM_REG_SP, STACK-12288)
    r.store(STACK-12288+32, 0)
    v.require(not r.load(HOLDER), "owner initially absent")
    v.require(r.load(RECORD) == KEY and not r.load(RECORD+24) and not r.load(0x4930),
              "unowned startup record")

    def clear(key, ptr, size):
        v.require(not r.load(ptr), "initial subscriber value")
        return 0

    copy = Services(r).copy
    until(r, 0xfe0f0f65, SWITCH, (ALLOC, (32,), DECLARE),
          (0xfe3f4528, (DECLARE+28, None, 4), copy), (0x10ea, (16,), MSG))
    steps = [(0xfe3f4528, (RECORD+4, DECLARE+28, 4), copy), (ALLOC, (24,), OWNER),
             (0xfe465ce2, (0x8003000c, None, 4), clear), (0xfe465ce2, (0x8003000b, None, 4), clear)]
    lr = property_turn(r, 0, DECLARE, 32, steps)
    until(r, lr, 0xfe0f0f7c)
    v.require(r.load(HOLDER) == OWNER and r.load(OWNER) == r.load(RECORD) == KEY
              and r.load(RECORD+24) == OWNER and not r.load(RECORD+4), "owner token")
    r.cpu.context_restore(saved)


def terminal(r, option=0, result=0, port=0):
    v.require(r.load(HOLDER) == OWNER and r.load(0x4930) == 1, "initial property state")
    values = []

    def observe(cpu, pc, size, data):
        values.append((cpu.reg_read(REGS[0]), r.load(cpu.reg_read(REGS[2]))))

    monitor = r.cpu.hook_add(UC_HOOK_CODE, observe, begin=0xfe0f2c7a, end=0xfe0f2c7a)
    for addr in (PORT, RAM, CTRL):
        page(r, addr)
    r.store(0x4534, option)
    r.store(PORT, port)
    r.store(PORT+40, port)
    r.code.extend([(0xfe0f12d0, 0xfe0f133a), (0xfe0f153c, 0xfe0f1566),
                   (0xfe0f0402, 0xfe0f0426), (0xfe0f5db0, 0xfe0f5e1a)])
    v.require(r.load(SEQ+28) == 5 and not r.load(SEQ+32)
              and r.load(r.cpu.reg_read(UC_ARM_REG_SP)+4) == 5, "index five ready")
    steps = [(LOG, (0, 5, None, None, 5), 0), (LOG, (139, 22), 0), (0xfe27ecd8, (), result)]
    if result:
        steps.append((LOG, (139, 6, None, result), 0))
    until(r, 0xfe0fce99, SWITCH, *steps, (ALLOC, (16,), UPDATE),
          (0xfe3f4528, (UPDATE+12, None, 4), Services(r).copy), (0x10ea, (16,), MSG+32))
    v.require(r.cpu.mem_read(UPDATE, 16) == words(OWNER, 0, 4, 1), "terminal update")
    lr = property_turn(r, 2, UPDATE, 16, [])
    r.cpu.hook_del(monitor)
    v.require(values == [(KEY, 1)] and r.load(RECORD+4) == 1 and r.load(0x4930) == 1
              and r.load(SEQ+28) == r.load(SEQ+24) == 6,
              "property delivered on last stage")
    steps = [(0xfe0f4e9c, (0,), result)]
    if result:
        steps.append((LOG, (139, 6, None, result), 0))
    if option == 1:
        def optional(key, ptr, size):
            v.require(r.cpu.mem_read(ptr, 2) == bytes((3, 0)), "optional value")
            return 0
        steps.extend([(LOG, (139, 3), 0), (0xfe465ce2, (0x80040045, None, 2), optional)])
    steps.extend([(0xfe0f1b7c, (), 0), (0xfe465566, (None, 0, 0xfe0f1283), 0),
                  (0xfe0f29c0, (), 0)])
    code = r.code
    tail = [(0xfe52a552, (139,), 0), (LOG, (0, 5), 0),
            (0xfe3f4468, (r.load(SEQ+12),), 0), (FREE, (SEQ,), 0)]
    r.code = [(a, b) for a, b in code if not any(a <= p < b for p, _, _ in steps+tail)]
    writes = []
    hook = r.cpu.hook_add(UC_HOOK_MEM_WRITE, lambda cpu, access, addr, size, val, _:
                          writes.append(val), begin=CTRL+8, end=CTRL+8)
    until(r, lr, 0xfe0f5dfa, *steps)
    v.require(r.cpu.mem_read(RAM, 0x788) == r.cpu.mem_read(0xfe9ffbcc, 0x788), "local copy")
    until(r, 0xfe0f5dfb, STOP, *tail)
    r.cpu.hook_del(hook)
    r.code = code
    v.require(r.load(PORT) == port | 0x4000 and r.load(PORT+40) == port | 1
              and writes == [2, 3, 1] and r.load(CURRENT) == CONSUMER, "terminal return")


def trial(r, position=0, option=0, result=0):
    inbox = start(r)
    frame, deliveries = initial(r, position)
    saved = r.cpu.context_save()
    drain(r, deliveries, position)
    listener = preserve_file(r)
    arrival(r)
    r.cpu.context_restore(saved)
    v.require(stage_two(r, inbox, "last") == 0, "clients ready")
    stage_three(r, inbox, listener)
    declare(r)
    fourth(r, frame, False, 0, False, clients)
    saved = r.cpu.context_save()
    gui(r)
    Replay.call(r, COMPLETE, (r.load(CLIENT+20),), 0, *MATCH)
    r.cpu.context_restore(saved)
    until(r, END+1, 0xfe0fce98)
    terminal(r, option, result, 0xa004 if position else 0)


def exercise(r):
    transport(r, 1, False, "prop")


def sweep(rom):
    for position in (0, 1):
        for option in (0, 1, 2):
            for result in (0, 1):
                trial(Replay(rom), position, option, result)
                print("PASS: terminal", position, option, result, "returned")


if __name__ == "__main__":
    run("v960", exercise, [], "64 property-first queue checks with the peer pending")
    sweep(bundle(Path(sys.argv[1]), Path(sys.argv[2]), verify_v33)[0])
