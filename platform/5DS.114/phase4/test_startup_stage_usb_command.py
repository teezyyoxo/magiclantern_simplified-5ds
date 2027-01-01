# SPDX-License-Identifier: GPL-2.0-or-later
"""V821–830. Check the command numbers passed to the USB30Drv queue builder."""
from pathlib import Path
import re
import struct
import sys

from unicorn import UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_SP

from test_services import REGS, STACK, Replay
from test_startup_reboot_clock import page, until
from test_startup_stage_handoff import BUILDER
from test_startup_usb_client_start import BUILDER as SUBMIT
from test_startup_usb_dispatch import DRIVER
from test_startup_usb_priority_block import BLOCK, BUFFER, HANDLE, OUT, POST, Q, queues
from test_usb_replay import bundle, run, v, verify_v33

BASE, PACKET = 0xfe490000, BUFFER+512
# Low halfwords of the command load and the final transfer to the builder.
SITES = (
    (0xb60a, 0xb60c, 0), (0xb67c, 0xb67e, 5), (0xb736, 0xb738, 4),
    (0xb7b8, 0xb7ba, 15), (0xb7ec, 0xb7ee, 13), (0xc534, 0xc536, 3),
    (0xd0e0, 0xd0e4, 21), (0xd222, 0xd234, 18), (0xd22a, 0xd234, 17),
    (0xd758, 0xd75c, 22), (0xd7a4, 0xd7a6, 23), (0xd90a, 0xd90e, 24),
    (0xd938, 0xd93c, 27), (0xdc5e, 0xdc62, 25), (0xdcc0, 0xdcc4, 12),
    (0xdcd0, 0xdcd6, 26), (0xdd02, 0xdd08, 27), (0xde46, 0xde4e, 21),
    (0xdfee, 0xdff0, 1), (0xe0b8, 0xe0ba, 10), (0xe70c, 0xe710, 21),
    (0xe7ee, 0xe7f0, 9), (0xebf2, 0xebf4, 15), (0xec28, 0xec2a, 14),
    (0xf314, 0xf318, 11), (0xf36c, 0xf36e, 9), (0xfb0e, 0xfb12, 11),
    (0xfdf2, 0xfdf8, 7), (0xfe0e, 0xfdf8, 6),
)


def references(rom):
    # Check direct Thumb transfers to this one builder in the primary mapping.
    # Check wide branch target alignment before decoding the upper bits.
    hits = set()
    for match in re.finditer(rb'(?=.[\xf0-\xf7].[\x80-\xbf\xd0-\xdf\xf0-\xff])', rom, re.S):
        i = match.start()
        if i & 1:
            continue
        x, y = struct.unpack_from("<HH", rom, i)
        pc = 0xfe000000+i+4
        low = (y & 2047)*2
        if (pc+low-BUILDER) & 4095:
            continue
        sign, j1, j2 = (x >> 10) & 1, (y >> 13) & 1, (y >> 11) & 1
        if y & 0x1000:
            dest = (pc+low+((x & 1023) << 12)+((1 ^ sign ^ j1) << 23)
                    +((1 ^ sign ^ j2) << 22)-(sign << 24))
        elif ((x >> 6) & 15) < 14:
            dest = pc+low+((x & 63) << 12)+(j1 << 18)+(j2 << 19)-(sign << 20)
        else:
            continue
        if dest == BUILDER:
            hits.add(pc-4)
    for address in range(BUILDER-2050, BUILDER+2046, 2):
        word = struct.unpack_from("<H", rom, address-0xfe000000)[0]
        if word >> 11 == 28:
            delta = ((word+1024) % 2048-1024)*2
        elif 0xd000 <= word < 0xde00:
            delta = ((word+128) % 256-128)*2
        elif word & 0xf500 == 0xb100:
            delta = ((word & 0x200) >> 3)+((word & 0xf8) >> 2)
        else:
            continue
        if address+4+delta == BUILDER:
            hits.add(address)
    v.require(hits == {BASE+site for _, site, _ in SITES}, "direct builder references")
    for ptr in (BUILDER+1, BUILDER+1-0x2000000):
        v.require(not any(m.start() % 4 == 0 for m in re.finditer(re.escape(struct.pack("<I", ptr)), rom)),
                  "aligned builder pointer")


def prepare(r):
    queues(r)
    page(r, DRIVER)
    r.store(DRIVER+24, HANDLE)
    r.store(DRIVER+44, 0)
    r.code.extend([*SUBMIT, (POST, POST+4)])


def submit(r, item, payload=0):
    Replay.call(r, BUILDER+1, (item, 0, payload), None, (0xfe3f4508, (12,), PACKET))
    v.require(r.load(Q+16) == 0x10010 and r.load(BUFFER) == PACKET and
              [r.load(PACKET+i) for i in (0, 4, 8)] == [item, 0, payload], "posted envelope")
    Replay.call(r, BLOCK, (HANDLE, OUT, 0), 0)
    v.require(r.load(OUT) == PACKET and r.load(Q+16) == 16, "consumed on driver queue")


def endpoint(r, index):
    start, branch, command = SITES[index]
    prepare(r)
    r.code.extend([(BASE+min(start, branch), BASE+max(start, branch)+4),
                   (0xfe49fdf4, 0xfe49fdfc)])
    # Supply only the non-command arguments and unused return frames.
    for reg in REGS:
        r.cpu.reg_write(reg, 0)
    r.cpu.reg_write(REGS[0], 0xffffffff)
    r.cpu.reg_write(UC_ARM_REG_SP, STACK-8192)
    taken = []
    r.cpu.hook_add(UC_HOOK_CODE, lambda *_: taken.append(r.cpu.reg_read(REGS[0])),
                   begin=BASE+branch, end=BASE+branch)
    until(r, BASE+start+1, BUILDER)
    actual = r.cpu.reg_read(REGS[0])
    v.require(taken == [command] and actual == command and actual != 2, "builder command")
    submit(r, actual)


def exercise(r):
    endpoint(r, 11)


def sweep(rom):
    references(rom)
    for index, (start, branch, command) in enumerate(SITES):
        endpoint(Replay(rom), index)
        print("PASS: builder", hex(start), hex(branch), command)
    r = Replay(rom)
    prepare(r)
    submit(r, 2)
    print("PASS: explicit command 2 control")


if __name__ == "__main__":
    run("v830", exercise, [], "64 command 24 submissions through the native driver queue")
    sweep(bundle(Path(sys.argv[1]), Path(sys.argv[2]), verify_v33)[0])
