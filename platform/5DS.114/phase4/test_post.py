# SPDX-License-Identifier: GPL-2.0-or-later
"""5DS.114 DryOS post and task dispatch, with a synthetic waiting sequencer."""
from hashlib import sha256
from pathlib import Path
import sys

from unicorn.arm_const import UC_ARM_REG_CPSR
from test_dispatch import CURRENT, SLOT, machine
from test_services import v

POST, HOLD, RESUME = 0xfe3f4490, 0x1cc8, 0x1ca8
SWITCH = 0x80006e0e
POOL, WAITER, RUN, DEST = 0x101000, 0x102000, 0x103000, 0x103400
GUI = 0x104000
NEST = 0x4b
IRQ = 0x80
KERNEL = [
    (POST, POST+4), (0x31a0, 0x31d6), (0x1b60, 0x1b64),
    (0x80002336, 0x8000238c), (0x800052d2, 0x8000530a),
    (0x8000544a, 0x8000550c), (0x80002660, 0x80002688), (0x800026c4, 0x800026e0),
    (0x80000836, 0x80000876), (0x80000882, 0x800008f2),
    (HOLD, HOLD+4), (RESUME, RESUME+4), (0x80000f02, 0x80000f50),
    (0x80000a96, 0x80000aae), (0x8000703c, 0x80007040), (0x80007044, 0x80007048),
    (0xfe27da0c, 0xfe27da22),
]


def fixture(r, task, handle, priority):
    """One queue, capacity ten, optional waiting receiver and one ready GUI."""
    k = handle >> 1
    slot = k & 0xffff
    v.require(1 <= slot <= 0x100 and not handle & 1, "fixture queue handle")
    q = POOL + 44*(slot-1)
    r.cpu.mem_write(q, bytes(44))
    r.cpu.mem_write(RUN, bytes(0x400))
    for address, value in [
        (CURRENT, task), (CURRENT+4, 0), (SLOT, 0), (task+8, 0x17),
        (CURRENT+8, RUN), (CURRENT+12, RUN+8*0x17), (CURRENT+16, RUN+0x400),
        (RUN+8*0x17, task), (RUN+8*0x17+4, task),
        (0x46bc, slot), (0x5d50, POOL), (q+16, 10), (q+20, DEST),
        (q+36, k & 0xffff0000), (DEST, 0xdeadbeef),
    ]:
        r.store(address, value)
    if priority is not None:
        r.cpu.mem_write(WAITER, bytes(84))
        for address, value in [(q, WAITER), (q+4, WAITER), (q+12, 1),
                               (WAITER+8, priority), (WAITER+24, DEST+8),
                               (WAITER+72, 0x100), (DEST+8, DEST), (DEST+12, 0)]:
            r.store(address, value)
    return q


def depth(r, task):
    return r.cpu.mem_read(task+NEST, 1)[0]


def mask(r, enabled):
    status = r.cpu.reg_read(UC_ARM_REG_CPSR)
    r.cpu.reg_write(UC_ARM_REG_CPSR, status | IRQ if enabled else status & ~IRQ)


def run(rom_path):
    rom = rom_path.read_bytes()
    v.require(sha256(rom).hexdigest() == v.ROM_HASH, "5DS.114 ROM1 identity")
    r = machine(rom)
    r.code = KERNEL
    handle = 0x020004
    for priority, hold in [(0x15, False), (0x15, True), (0x11, True), (0x19, True), (None, True)]:
        q = fixture(r, GUI, handle, priority)
        switches = []

        def switch(*_):
            # Stock dispatch has already selected the receiver. Model only
            # the eventual return to this GUI stack, without running its peer.
            v.require(r.load(CURRENT) == WAITER and not depth(r, GUI), "premature switch")
            switches.append("resume" if hold else "post")
            r.store(CURRENT, GUI)
            return 0

        change = (SWITCH, (WAITER+80, 0, GUI+80), switch)
        mask(r, True)
        if hold:
            r.call(HOLD, (), 0)
            v.require(depth(r, GUI) == 1, "dispatch hold")
        r.call(POST, (handle, 1), 0, *([] if hold else [change]))
        v.require(r.load(DEST) == 1 and r.load(q+12) == 0 and
                  r.load(q+16) == (10 if priority else 0x1000a) and
                  r.cpu.reg_read(UC_ARM_REG_CPSR) & IRQ, "delivery or IRQ restore")
        mask(r, False)
        high = priority is not None and priority < 0x17
        if hold:
            r.call(RESUME, (), 0, *([change] if high else []))
        expected = ["resume" if hold else "post"] if high else []
        v.require(switches == expected and not depth(r, GUI) and
                  not r.cpu.reg_read(UC_ARM_REG_CPSR) & IRQ, "dispatch order")
        print("PASS: receiver", priority, "hold", hold, "switch", switches)
    q = fixture(r, GUI, handle, None)
    r.store(q+16, 10 | (10 << 16))
    r.call(POST, (handle, 1), 13)
    v.require(r.load(DEST) == 0xdeadbeef, "overwrote full queue")
    r.store(CURRENT+4, 1)
    r.call(HOLD, (), 0xffffffff)
    v.require(not depth(r, GUI), "interrupt context changed task nesting")
    print("PASS: full queue returned 13, interrupt context rejected the hold")


if __name__ == "__main__":
    run(Path(sys.argv[1]))
