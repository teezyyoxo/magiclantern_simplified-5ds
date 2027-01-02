# SPDX-License-Identifier: GPL-2.0-or-later
"""V1051–1060. Resolve alternate command routes and follow driver setup or teardown."""
from pathlib import Path
import re
import struct
import sys

from unicorn import UC_HOOK_MEM_READ
from unicorn.arm_const import UC_ARM_REG_PC, UC_ARM_REG_SP

from test_startup_usb_command_routes import (CONTROLS, DRIVER, HANDLE, STACK, Replay,
                                             trial as packet, until)
from test_startup_stage_usb_command import BASE, BUILDER, SITES
from test_usb_replay import bundle, run, v, verify_v33

SETUP = BASE+0xcdfa
SIGNAL = BASE+0xce86


def edges(rom):
    # Branches into each caller's final command-setting window, into the
    # builder or its store sequence, and into the worker's shared setup.
    target = {BASE+pc for a,b,_ in SITES for pc in range(a,b+2,2)}
    target.update(range(BUILDER,BUILDER+26,2))
    target.update((BASE+0xd3a6, BASE+0xd576, SETUP, SIGNAL))
    hits = set()
    for m in re.finditer(rb'(?=.[\xf0-\xf7].[\x80-\xbf\xd0-\xdf\xf0-\xff])', rom, re.S):
        i = m.start()
        if i & 1:
            continue
        a, b = struct.unpack_from("<HH", rom, i)
        pc = 0xfe000004+i
        low = pc+2*(b & 2047)
        s, j, k = a >> 10 & 1, b >> 13 & 1, b >> 11 & 1
        if b & 4096:
            dest = low+((a & 1023) << 12)+((1 ^ s ^ j) << 23)+((1 ^ s ^ k) << 22)-(s << 24)
        elif (a >> 6) & 15 < 14:
            dest = low+((a & 63) << 12)+(j << 18)+(k << 19)-(s << 20)
        else:
            continue
        if dest in target:
            hits.add((pc-4,dest))
    for i in range(min(target)-2050,max(target)+2046,2):
        x = struct.unpack_from("<H",rom,i-0xfe000000)[0]
        if x >> 11 == 28:
            off = ((x+1024)%2048-1024)*2
        elif 0xd000 <= x < 0xde00:
            off = ((x+128)%256-128)*2
        elif x & 0xf500 == 0xb100:
            off = ((x & 0x200) >> 3)+((x & 0xf8) >> 2)
        else:
            continue
        if i+4+off in target:
            hits.add((i,i+4+off))
    for m in re.finditer(rb'(?=...[\xfa\xfb])',rom,re.S):
        i = m.start()
        if i & 3:
            continue
        ins = struct.unpack_from("<I",rom,i)[0]
        dest = 0xfe000008+i+((ins & 0x7fffff)*4)+((ins >> 23) & 2)-((ins >> 23 & 1) << 25)
        if dest in target:
            hits.add((0xfe000000+i,dest))
    callers = {(BASE+site, BUILDER) for _, site, _ in SITES}
    other = {(0xd226, 0xd22e), (0xfe10, 0xfdf4), (0xd55c, 0xd576),
             (0xd3a6, 0xcdfa), (0xd576, 0xcdfa), (0xdcc6, 0xdd02), (0xdec0, 0xde4e)}
    other.update((src, 0xce86) for src in (0xce1a, 0xce3a, 0xce5a, 0xce78))
    v.require(hits == callers | {(BASE+a, BASE+b) for a, b in other}, "direct transfer coverage")
    for site in (BUILDER, SETUP, SIGNAL, BASE+0xd3a6):
        for alias in (site, site-0x2000000):
            v.require(struct.pack("<I", alias+1) not in rom, "stored Thumb pointer")


def classify(r):
    # The apparent short branch is the second half of the transfer for 12.
    v.require(packet(r, 12, 14) == 0xd412, "wide transfer")
    v.require(r.load(BASE+0xdec0) == BASE+0xd0c5, "handler pointer")
    r.code.append((BASE+0xddda, BASE+0xdde6))
    r.cpu.reg_write(UC_ARM_REG_SP, STACK-8192)
    until(r, BASE+0xdddb, BASE+0xdde6, (0xfe3f4378, (None, 170, BASE+0xd0c5, 0), 0))


def close(r, command):
    v.require(packet(r, command) == 0xd452, "out-of-range dispatch")
    reads = []
    r.cpu.hook_add(UC_HOOK_MEM_READ, lambda *_: reads.append(r.cpu.reg_read(UC_ARM_REG_PC)),
                   begin=DRIVER+24, end=DRIVER+27)
    r.code.extend([(BASE+0xd452, BASE+0xd454), (BASE+0xd5a2, BASE+0xd5b0)])
    until(r, BASE+0xd453, 0xfe3f4140, (0xfe3f4468, (HANDLE,), 0))
    v.require(reads == [BASE+0xd5a2] and r.cpu.reg_read(UC_ARM_REG_SP) == STACK-12288,
              "queue deletion and worker exit")


def setup(r, item, mode):
    target = packet(r, item, 11 if item == 24 else None)
    v.require(target == (0xd55c if item == 24 else 0xd3a6), "setup route")
    r.code.extend([(BASE+0xd3a6, BASE+0xd3ac), (BASE+0xd55c, BASE+0xd55e),
                   (BASE+0xd576, BASE+0xd57e), (BASE+0xd590, BASE+0xd596),
                   (SETUP, BASE+0xce90)])
    r.store(DRIVER+16, 70)
    r.store(DRIVER+20, 72)
    r.store(DRIVER+28, 0)
    r.store(DRIVER+68, 0)
    reset, configure, sense = (BASE+0xcdc4, (), 0), (BASE+0xcc24, (), 0), BASE+0xc6fa
    delay = (0xfe3f4500, (20,), 0)
    calls = [reset, (0xfe311b20, (), 0), configure, (0xfe311b44, (), 0), delay,
             (sense, (), int(mode > 0))]
    if mode:
        calls.extend([(0xfe310cac, (), 0), (0xfe4c3f60, (), int(mode > 1))])
        if mode == 1:
            calls.append((0xfe3f4530, (0, 3), 0))
        else:
            calls.extend([(BASE+0xc8da, (), 0), (0xfe3f4500, (10,), 0), reset, configure,
                          delay, (sense, (), int(mode > 2))])
            if mode > 2:
                calls.extend([(0xfe310cac, (), 0), (0xfe4c3f60, (), int(mode == 4)),
                              (0xfe3f4530, (0, 6 if mode == 4 else 3), 0)])
    calls.append((0xfe3f4124, (72,), 0))
    if item == 24:
        calls.append((0xfe3f4480, (70,), 0))
    until(r, BASE+target+1, BASE+0xd59a, *calls)
    v.require(r.load(DRIVER+28) == int(mode == 1), "first-pass state only")


def exercise(r):
    setup(r, 24, 2)


if __name__ == "__main__":
    run("v1060", exercise, [], "64 command 24 setup retries and lock releases")
    rom = bundle(Path(sys.argv[1]), Path(sys.argv[2]), verify_v33)[0]
    edges(rom)
    classify(Replay(rom))
    print("PASS: alternate routes resolved")
    for i, (_, _, item) in enumerate(SITES):
        print("PASS: transfer", i, item, hex(packet(Replay(rom), item, i)))
    for command in CONTROLS[28:]:
        close(Replay(rom), command)
        print("PASS: teardown", command)
    for command in (2, 24):
        for mode in range(5):
            setup(Replay(rom), command, mode)
            print("PASS: setup", command, mode, "unlock" if command == 24 else "signal")
