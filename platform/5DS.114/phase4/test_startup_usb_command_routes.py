# SPDX-License-Identifier: GPL-2.0-or-later
"""V1021–1030. Check driver handle traffic and dispatch from the same queued packet."""
from pathlib import Path
import re
import struct
import sys

from unicorn import UC_HOOK_CODE, UC_HOOK_MEM_READ
from unicorn.arm_const import UC_ARM_REG_PC, UC_ARM_REG_R4, UC_ARM_REG_R6, UC_ARM_REG_R7, UC_ARM_REG_SP

from test_startup_stage_usb_command import (BASE, BUFFER, BUILDER, DRIVER, HANDLE, PACKET, Q, REGS,
                                            SITES, STACK, Replay, prepare, references as direct, until)
from test_startup_stage_usb_queue import FREE, RECEIVE
from test_usb_replay import bundle, run, v, verify_v33

ROUTES = (0xd392, 0xd39c, 0xd3a6, 0xd438, 0xd3ac, 0xd3b6, 0xd3c0, 0xd3ca,
          0xd3aa, 0xd3da, 0xd3fe, 0xd3aa, 0xd412, 0xd418, 0xd420, 0xd428,
          0xd432, 0xd440, 0xd446, 0xd44c, 0xd454, 0xd45a, 0xd562, 0xd568,
          0xd55c, 0xd55a, 0xd558, 0xd486)
CONTROLS = (*range(28), 28, 31, 0x102, 0x10002, 0x80000002, 0xffffffff)


def references(rom):
    # Follow literal loads of the driver base into immediate word accesses
    # within 128 bytes. Keep every candidate even across register reuse.
    loads, hits = set(), set()
    for base in (DRIVER, DRIVER+24):
        for match in re.finditer(re.escape(struct.pack("<I", base)), rom):
            p = match.start()
            if p % 4:
                continue
            for pc in range(max(0, p-4098), min(p+4096, len(rom)-4), 2):
                a, b = struct.unpack_from("<HH", rom, pc)
                delta = p-((pc+4) & ~3)
                if a >> 11 == 9 and delta == 4*(a & 255):
                    reg = (a >> 8) & 7
                elif a in (0xf8df, 0xf85f) and delta == (b & 4095)*(1 if a == 0xf8df else -1):
                    reg = b >> 12
                else:
                    continue
                loads.add((base, pc))
                for site in range(pc+2, min(pc+130, len(rom)-4), 2):
                    x, y = struct.unpack_from("<HH", rom, site)
                    if x >> 11 in (12, 13) and (x >> 3) & 7 == reg and (x >> 6) & 31 == 6:
                        hits.add((site, x >> 11 == 13))
                    elif x & 0xfff0 in (0xf8c0, 0xf8d0) and x & 15 == reg and y & 4095 == 24:
                        hits.add((site, bool(x & 16)))
    v.require(len(loads) == 53 and all(base == DRIVER for base, _ in loads),
              "driver literal coverage")
    v.require(hits == {(0x49d09e, True), (0x49d35c, True), (0x49d60c, False)},
              "driver queue load and store candidates")


def trial(r, command, site=None):
    prepare(r)
    cpu = r.cpu
    reads = []
    cpu.hook_add(UC_HOOK_MEM_READ, lambda *args: reads.append(cpu.reg_read(UC_ARM_REG_PC)),
                 begin=DRIVER+24, end=DRIVER+27)
    visits = []
    cpu.hook_add(UC_HOOK_CODE, lambda *_: visits.append(cpu.reg_read(REGS[0])),
                 begin=BUILDER, end=BUILDER)
    cpu.reg_write(UC_ARM_REG_SP, STACK-8192)
    for reg, value in zip(REGS, (command if site is None else 0xffffffff, 2, 0x10002, 0)):
        cpu.reg_write(reg, value)
    if site is not None:
        start, branch, expected = SITES[site]
        v.require(command == expected, "caller fixture")
        r.code.extend([(BASE+min(start, branch), BASE+max(start, branch)+4),
                       (0xfe49fdf4, 0xfe49fdfc)])
        until(r, BASE+start+1, BUILDER)
    # Preserve the caller's three arguments through allocation, enqueue and receive.
    args = tuple(cpu.reg_read(reg) for reg in REGS[:3])
    v.require(args[0] == command, "command at entry")
    until(r, BUILDER+1, BASE+0xd0a4, (0xfe3f4508, (12,), PACKET))
    v.require(r.load(BUFFER) == PACKET and r.load(Q+16) == 0x10010 and
              tuple(r.load(PACKET+i) for i in (0, 4, 8)) == args, "same packet")
    r.store(DRIVER+48, BUFFER-4096)
    r.code.extend([(RECEIVE-1, BASE+0xd376), (BASE+0xce90, BASE+0xcebc)])
    cpu.reg_write(UC_ARM_REG_SP, STACK-12288)

    def release(ptr):
        cpu.mem_write(ptr, bytes([0xa5])*12)
        return 0

    target = ROUTES[command] if command < len(ROUTES) else 0xd452
    until(r, RECEIVE, BASE+target, (FREE, (PACKET,), release))
    regs = (UC_ARM_REG_R7, UC_ARM_REG_R6, UC_ARM_REG_R4)
    v.require(tuple(cpu.reg_read(reg) for reg in regs) == args and r.load(PACKET) == 0xa5a5a5a5
              and r.load(Q+16) == 16 and r.load(DRIVER+24) == HANDLE, "decoded before release")
    v.require(reads == [BASE+0xd09e, BASE+0xd35c] and visits == [command]
              and (target == 0xd3a6) == (command == 2), "driver queue and dispatch")
    return target


def exercise(r):
    trial(r, 24, 11)


if __name__ == "__main__":
    run("v1030", exercise, [], "64 command 24 dispatches through the same packet")
    rom = bundle(Path(sys.argv[1]), Path(sys.argv[2]), verify_v33)[0]
    direct(rom)
    references(rom)
    for i, (_, _, item) in enumerate(SITES):
        result = trial(Replay(rom), item, i)
        print("PASS: caller", i, item, hex(result))
    for item in CONTROLS:
        result = trial(Replay(rom), item)
        print("PASS: supplied", item, hex(result))
