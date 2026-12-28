# SPDX-License-Identifier: GPL-2.0-or-later
"""V49. Exercise the local event and callback behind the outbound 0x4807."""
from itertools import product
from pathlib import Path
import sys

from unicorn import UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_PC, UC_ARM_REG_R4, UC_ARM_REG_R8, UC_ARM_REG_SP

from test_services import REGS, STACK, Replay
from test_startup_defaults import LOG
from test_startup_incoming import (FLAGS, SEQ, Incoming, Measured, bundle, expected_pixels,
                                   stock, v, verify_v33)

LOCAL, LIST, HEAD, NODE = 0x390000, 0x390300, 0x390340, 0x390360
OBJECT, CONTEXT, SOURCE, DEST = 0x390400, 0x390500, 0x390600, 0x390c00
SEND, SIZE = 0xfe3f4278, 0x5c0
LENGTH, READ = 0x391800, 0x391810
LOCK, UNLOCK = 0xfe3f4328, 0xfe3f4330
MODEL = [(0xfe19304e, 0xfe1930ac), (0xfe192fa4, 0xfe192fa8), (0xfe191dc8, 0xfe191df6),
         (0xfe0f50de, 0xfe0f52ec), (0xfe0f53ec, 0xfe0f5406), (0xfe5dff5a, 0xfe5dff96),
         (0xfe3051da, 0xfe30526a), (0xfe3052ca, 0xfe30533e), (0xfe3053a6, 0xfe305454),
         (0xfe0f5018, 0xfe0f502e), (0xfe5dcd92, 0xfe5dcdd8), (0xfe5ddc76, 0xfe5ddd46),
         (0xfe5ddb8e, 0xfe5ddb94)]


class Producer(Incoming):
    def initial_messages(self):
        super().initial_messages()
        cpu = self.cpu
        cpu.mem_map(LOCAL, 8192)
        cpu.hook_add(UC_HOOK_CODE, self.step, begin=LENGTH, end=READ)
        self.copy(0xb074, 0xfeeb1794, 12)
        self.code.extend(MODEL)
        self.sent_events = []
        self.events_seen = []
        saved = cpu.context_save()
        self.pending.clear()
        cpu.reg_write(UC_ARM_REG_SP, STACK)
        with self.allow((0xfe13ff3c, 0xfe13ff48)):
            self.pending.append((0xfe40e566, (0x91f7, 0xfe19304f, 0), self.bind))
            cpu.emu_start(0xfe13ff3d, 0xfe13ff48, count=100)
        v.require(cpu.reg_read(UC_ARM_REG_PC) == 0xfe13ff48 and not self.pending, "service registration")
        # Install the event handler up to the first lower service.
        cpu.reg_write(UC_ARM_REG_R4, OBJECT)
        cpu.reg_write(UC_ARM_REG_R8, 0x505c)
        with self.allow((0xfe5def22, 0xfe5def30), (0xfe1911ce, 0xfe1911ea)):
            cpu.emu_start(0xfe5def23, 0xfe1911ea, count=100)
        v.require(cpu.reg_read(UC_ARM_REG_PC) == 0xfe1911ea and self.load(0xa048) == 0xfe5dcd93
                  and self.load(0x505c) == self.load(0xa04c) == OBJECT and not self.load(0x5060),
                  "event registration")
        cpu.context_restore(saved)
        self.store(OBJECT+12, 0x36)
        self.store(OBJECT+(0xb4 if self.scenario == "second" else 0xb0),
                   1 if self.scenario == "second" else 2)
        # Function pointers in this synthetic transport have no device backend.
        self.store(CONTEXT, SOURCE)
        self.store(CONTEXT+16, LENGTH | 1)
        self.store(CONTEXT+8, READ | 1)
        self.store(0xa05c, 0x174)
        self.dispatch_event(False)

    def bind(self, identifier, callback, arg):
        self.service = callback
        return 0

    def dispatch_event(self, subscribed):
        marker = 0x36 if subscribed else 0x12
        self.cpu.mem_write(SOURCE, bytes([marker])*SIZE)
        steps = [(0xfe3f4518, (None, 36), self.zero), (LENGTH, (SOURCE,), SIZE),
                 (LOG, (0x36, 1), 0), (0xfe3f43c8, (0x174, 1), 0), (LOG, (0x36, 3, None, 35), 0)]
        if not subscribed:
            steps.append((0xfe3f43f0, (SIZE,), DEST))
        steps.extend([(READ, (SOURCE, DEST, SIZE, 0, 0), self.read_data),
                      (0xfe3f44a8, (0x174, 1), 0), (LOG, (0x36, 3), 0)])
        if subscribed:
            steps.extend([(LOCK, (0x170, 0), 0), (SEND, (0x4807, DEST, SIZE, 0, 0), 0),
                          (LOCK, (0x172, 0), 0), (UNLOCK, (0x172,), 0), (UNLOCK, (0x170,), 0)])
        steps.extend([(0xfe3f43d0, (0x174, 1, 0), 0), (0xfe40d8bc, (CONTEXT, None), self.response)])
        self.call(self.service, (0, CONTEXT, 0, 0, 0), None, *steps)
        v.require(self.load(OBJECT+0x7c) == DEST and self.cpu.mem_read(DEST, SIZE) == bytes([marker])*SIZE
                  and self.sent_events == ([0x4807] if subscribed else []), "event forwarding")

    def read_data(self, src, dst, length, arg, tail):
        self.copy(dst, src, length)
        return 0

    def response(self, ctx, record):
        v.require(self.load(record) == 0x2001, "transport response")
        return 0

    def step(self, cpu, pc, size, data):
        if pc == 0xfe3f4510 and self.pending and self.pending[0][2] in (LIST, HEAD, NODE):
            original = self.code
            self.code = [(a, b) for a, b in original if not a <= pc < b]
            try:
                return Replay.step(self, cpu, pc, size, data)
            finally:
                self.code = original
        if pc == 0xfe5ddc76:
            self.events_seen.append(self.load(0x5060))
        if pc == SEND and cpu.reg_read(REGS[0]) == 0x4807:
            self.sent_events.append(cpu.reg_read(REGS[0]))
        if pc == 0xfe0f50e8:
            v.require(tuple(cpu.reg_read(r) for r in REGS[:2]) == (0x9e, 20)
                      and self.load(SEQ+28) == 2 and not self.load(0x5060), "listener stage")
        super().step(cpu, pc, size, data)

    def file_setup(self):
        def setting(key, ptr, length):
            self.store(ptr, LOCAL+0x280)
            self.store(length, 4)
            return 0

        steps = super().file_setup()
        i = steps.index((0xfe0f50e8, (), 0))
        title = self.load(0xfe743c88)
        init = [(0xfe464784, (0x9e, 0x274), LOCAL), (0xfe3f4518, (LOCAL, 0x274), self.zero),
                (0xfe1143f0, (), 0x160), (0xfe4643fc, (title, 20, 0, 100, 500), 0x162),
                (0xfe3f44d0, (title, 0), 0x164), (0xfe14b2c8, (100,), 0x166),
                (0xfe14b2c8, (200,), 0x168), (0xfe46a386, (0x2050001, None, None), setting),
                (0xfe3f4518, (LOCAL+0x58, 512), self.zero), (0xfe433e00, (), 0), (0xfe433d9a, (), 0),
                (LOG, (0x36, 3), 0), (0xfe3f4510, (40,), LIST), (0xfe3f4510, (20,), HEAD),
                (0xfe3f40b4, (self.load(0xb074),), 0x170), (0xfe3f40b4, (self.load(0xb07c),), 0x172),
                (0xfe3f4510, (20,), NODE), (LOCK, (0x170, 0), 0), (UNLOCK, (0x170,), 0)]
        init.extend((0xfe2afa02, (k, 0x9e), 0) for k in (*range(12), 18, 19, 21, 14, 15))
        init.extend([(0xfe3f4270, (0x4005, 0xfe0f4f87, 0), 0), (0xfe0f5538, (), 0)])
        steps[i:i+1] = init
        return steps

    def advance(self, index, services):
        super().advance(index, services)
        if index == 1:
            v.require(self.load(0x5060) == LIST and self.load(LIST+8) == NODE+12
                      and self.load(NODE+4) == 0xfe0f5019 and not self.load(NODE+8)
                      and self.load(SEQ+32) == 0x102080, "listener installation")
            self.dispatch_event(True)
            v.require(self.events_seen == [0, LIST] and self.load(SEQ+32) == 0x102080 and not self.posts,
                      "startup mask")


def main(out, rom):
    data = bundle(out, rom, verify_v33)
    pixels, packets = expected_pixels(*data[1:3]), stock(data[0])
    complete = held = 0
    for name, when in product(("first", "second", "reverse"), ("early", "late")):
        class Probe(Producer):
            scenario, timing = name, when

        for pool, thumb, ten, kind in product(FLAGS, FLAGS, FLAGS, (0, 14)):
            r = Probe.__new__(Probe)
            try:
                r.__init__(data, packets, thumb, pool, ten, kind, "last")
            except Measured:
                v.require(when == "late" and r.load(SEQ+32) == 0x80, "unexpected wait")
                held += 1
            else:
                v.require(when == "early", "premature startup")
                r.finish_start(pixels)
                complete += 1
        print("PASS:", name, when, "16 starts, incoming records and two transport events")
    v.require((complete, held) == (48, 48), "IPC coverage")
    print("PASS: 96 starts, 48 verified menus and 48 pending 0x80")
    print("LIMIT: synthetic data, supplied service state and timing. No live transport or peer.")


if __name__ == "__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))
