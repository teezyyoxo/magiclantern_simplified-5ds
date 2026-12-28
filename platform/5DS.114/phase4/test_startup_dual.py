# SPDX-License-Identifier: GPL-2.0-or-later
"""V48. Deliver the presence notice over serial and follow two drive requests."""
from collections import deque
from hashlib import sha256
from itertools import product
from pathlib import Path
import sys

from unicorn import UC_HOOK_MEM_WRITE, UC_PROT_EXEC, UC_PROT_READ
from unicorn.arm_const import (UC_ARM_REG_LR, UC_ARM_REG_PC, UC_ARM_REG_R0,
                               UC_ARM_REG_R7, UC_ARM_REG_R8, UC_ARM_REG_SP)

from test_services import REGS, STACK, STOP
from test_startup_presence import (BRIDGE, DATA, DEVICE, DRIVE, FLAGS, FM, FM_TASK, GIVE, KEYS, LOCK,
                                   LOCKED, LOG, LOG1, LOG3, MATCH, NODE, PNG, QUEUE, ROOT, ROUTE,
                                   SEND, SEQ, SET, SLOT, TAKE, Measured, Presence, StartupHeap,
                                   bundle, expected_pixels, neutral, snapshot, stock, v, verify_v33)
from test_startup_queue import RECV
from test_startup_serial import (BUFFERS, BUSY, GO, IN, LEVEL, MIRROR, MREQ, OUT, PM_TASK,
                                 RECORDS, REQUEST, RW, RX, SIO, SIO3, STAGE, VECTOR, WORD,
                                 SerialStartup, words)


class Dual(Presence, SerialStartup):
    drain_notice = StartupHeap.drain_notice

    def notify_manager(self):
        cpu = self.cpu
        for line, handler in ((REQUEST, MREQ), (WORD, SIO3)):
            v.require(cpu.mem_read(VECTOR+8*line, 8) == words(handler, 0), "handler installation")
        v.require(self.load(RX+40) == 0xfe54b553 and self.load(RX+48) == LEVEL and
                  self.load(RX+52) == 0xd4013048 and not self.load(0x5118)
                  and all(self.load(BUFFERS+i*4) == RECORDS+i*0x110 for i in range(135)),
                  "wrong receiver initialization")
        self.ops, self.trace, self.raised = [], [], False
        cpu.hook_add(UC_HOOK_MEM_WRITE, self.output, begin=SIO, end=SIO+4095)
        # The IRQ stack occupies the first half of the page below kernel code.
        kernel = bytes(cpu.mem_read(0x80000800, 2048))
        cpu.mem_protect(0x80000000, 4096, RW | UC_PROT_EXEC)
        StartupHeap.notify_manager(self)
        cpu.mem_protect(0x80000000, 4096, UC_PROT_READ | UC_PROT_EXEC)
        v.require(cpu.mem_read(0x80000800, 2048) == kernel, "IRQ stack escaped")
        # The unrelated V44 probe creates its own copy of this page.
        cpu.mem_unmap(0x1b000, 4096)

    def serial_presence(self):
        pm, addr = self.manager_addr, self.load(BUFFERS)
        message = bytes((44, 43, 2, 13, 0, 0, 0, *self.values)) + bytes(34)
        self.request(False)
        for offset in range(0, 44, 2):
            final = offset == 42
            v.require(self.load(GO) == 1 and self.load(RX+8) == offset, "serial clock")
            self.store(GO, 0)
            self.store(IN, int.from_bytes(message[offset:offset+2], "big"))
            steps = [] if offset else [(0xfe52a4cc, (3,), 0)]
            if final:
                steps.extend([(0xfe3f4528, (MIRROR, addr+4, 44), self.copy),
                              (STAGE, (PM_TASK, pm, 10, self.buffer, 20), 0),
                              (0xfe52a552, (3,), 0)])
            self.irq(WORD, *steps)
            clocks = [] if final else [(OUT, 0), (GO, 1)]
            v.require(self.ops == [(BUSY, 0), *clocks] and not self.load(RX+24)
                      and self.load(RX+4) == self.load(pm+24) == final, "presence clock")
        v.require(self.cpu.mem_read(MIRROR, 44) == message and not self.load(0x5118)
                  and self.cpu.mem_read(self.buffer, 20) == words(2, 13, addr+8, 40, 0)
                  and self.trace == [MREQ-1]+[SIO3-1, 0xfe323b46]*21+[SIO3-1, 0xfe465d3e, 0xfe323b46]
                  and self.load(pm+20) == 1 and not self.load(RX+8), "serial presence")

    def call(self, name, args, expected, *calls, **opts):
        if name == 0xfe465d3f and args[1] == 13:
            self.serial_presence()
            return
        if name == 0xfe465ab9 and self.decoding:
            v.require(calls[1] == (0xfe3f43c0, (DATA,), 0), "notice release")
            calls = (calls[0], (0xfe3f43c0, (self.load(BUFFERS)+8,), 0), *calls[2:])
        super().call(name, args, expected, *calls, **opts)

    def initial_messages(self):
        super().initial_messages()
        # The third presence property is independent of the enable flags.
        self.values = (int(self.scenario != "second"), 1, int(self.scenario == "third"))
        self.posted, self.released = [], []

    def step(self, cpu, pc, size, data):
        if self.routing:
            if pc == 0xfe28eb82 and self.mail:
                cpu.emu_stop()
                return
            if pc == RECV:
                q, dst, timeout = (cpu.reg_read(r) for r in REGS[:3])
                v.require(q == QUEUE and not timeout and self.mail.popleft() ==
                          (self.load(ROOT+32), self.load(ROOT+36)), "receive shared command")
                self.store(dst, ROOT+32)
                cpu.reg_write(UC_ARM_REG_R0, 0)
                cpu.reg_write(UC_ARM_REG_PC, cpu.reg_read(UC_ARM_REG_LR))
                return
            if pc == 0xfe28ea06:
                self.released.append((cpu.reg_read(UC_ARM_REG_R8), cpu.reg_read(UC_ARM_REG_R7)))
                v.require(self.released == self.posted, "command was not saved before give")
        super().step(cpu, pc, size, data)

    def drive_send(self, queue, packet, wait):
        v.require(not self.mail and self.posted == self.released and queue == QUEUE
                  and packet == ROOT+32 and not wait, "shared command reuse")
        pair = self.load(packet), self.load(packet+4)
        self.posted.append(pair)
        self.mail.append(pair)
        return 0

    def prepare(self, args):
        cpu = self.cpu
        steps = [LOG3, *self.setup(), (0xfe5ae610, (FM+0x88,), 0)]
        post = [(LOG, (0x21, 1), 0), LOCKED, LOG1, LOG1, LOG1,
                (SEND, (QUEUE, ROOT+32, 0), self.drive_send)]
        both = self.values[0]
        if both:
            steps.extend(post)
        else:
            steps.extend([LOG3, (SET, (0x80000020, None, 4), 0)])
        self.pending = deque(steps+post)
        for reg, val in zip(REGS, args):
            cpu.reg_write(reg, val)
        cpu.reg_write(UC_ARM_REG_SP, STACK)
        cpu.reg_write(UC_ARM_REG_LR, STOP | 1)
        self.routing = self.in_file = True
        with self.allow(*ROUTE):
            if both:
                cpu.emu_start(0xfe5a7dc7, STOP, count=10000)
                v.require(cpu.reg_read(UC_ARM_REG_PC) == 0xfe28eb82 and self.posted == [(8, SLOT)]
                          and self.pending[0] == LOCKED, "second lock")
                # Switch at the second take, then return just after give.
                caller, tail = cpu.context_save(), self.pending
                self.pending = deque([LOG1, LOG1, LOG1, (0xfe3f4480, (LOCK,), 0)])
                cpu.reg_write(UC_ARM_REG_SP, SLOT+4096)
                cpu.emu_start(0xfe28e9b7, 0xfe28ea0a, count=1000)
                v.require(cpu.reg_read(UC_ARM_REG_PC) == 0xfe28ea0a and not self.pending
                          and not self.mail and self.released == [(8, SLOT)], "worker handoff")
                self.saved = cpu.context_save()
                cpu.context_restore(caller)
                self.pending = tail
            cpu.emu_start(0xfe28eb83 if both else 0xfe5a7dc7, STOP, count=10000)
        self.routing = self.in_file = False
        v.require(cpu.reg_read(UC_ARM_REG_PC) == STOP and not self.pending and cpu.reg_read(UC_ARM_REG_SP) == STACK
                  and cpu.reg_read(UC_ARM_REG_R0) == self.file and self.load(self.file+28) == 1
                  and self.load(FM+64) == 0x2000 and self.load(ROOT+8) == BRIDGE and self.load(ROOT) == NODE
                  and self.load(0xa9ec) == DRIVE and self.load(DEVICE+124) == 3
                  and self.load(DEVICE+192+124) == 1
                  and list(self.mail) == [(8, SLOT+16)] and self.posted == self.released+list(self.mail),
                  "second drive pending")

    def check_file(self):
        v.require(self.deliveries == list(KEYS) and self.power == [self.values[0]]
                  and [p[1] for p in self.file_queue] == [1]*25+[0, 2], "presence order")
        while self.file_queue:
            packet = self.file_queue[0]
            if packet[1] == 1 and packet[2] in KEYS:
                level = 3 if packet[2] == KEYS[2] else 2
                self.call(0xfe5a7dc7, self.file_queue.popleft(), self.file, TAKE, (LOG, (0x24, level), 0), GIVE)
            elif packet[1] == 2:
                self.prepare(self.file_queue.popleft())
            else:
                self.dispatch_file()
        self.remaining = 0x2000
        if self.values[0]:
            self.respond(0, False)
        if self.scenario != "waiting":
            self.respond(1, self.scenario == "error")
            self.remaining = 0
        v.require(self.load(SEQ+32) == 0x100000 | self.remaining and not self.file_queue
                  and tuple(self.load(FM+0xcc+0x6c*i) for i in range(3)) == self.values
                  and [self.load(FM+0xc8+0x6c*i) for i in range(3)] == [1, 1, 0]
                  and list(self.mail) == ([(8, SLOT+16)] if self.remaining else [])
                  and self.released+list(self.mail) == self.posted, "drive selection")
        writes = [] if self.values[0] else [(0x80000020, 0)]
        bridge, events = [], []
        decisions = [(0xfe31eaa8, 0, 0x2000)]
        for i in range(2):
            done = self.values[i] and not (i and self.remaining)
            v.require(self.load(FM+0xd0+0x6c*i) == int(done), "drive done")
            if not done:
                continue
            error = i and self.scenario == "error"
            decisions.append((0xfe31eb32, i, 0x2000))
            writes.append((0x80000020+i, 2 if error else 1))
            writes.extend((key+i, 0) for key in (0x2010006, 0x2010000, 0x2010010, 0x2010015))
            bridge.append((0, 1, i, 8))
            if error:
                bridge.append((1, 5, i, 8))
                events.append((1, 15, 2, 0))
            else:
                bridge.extend([(0, 2, i, 8), (0, 5, i, 8)])
                events.extend([(0, 15, i+1, 0x1000 << i), (0, 8, i+1, 0)])
        expected = [(0xfe31d1c7, 0x80)]
        if not self.remaining:
            expected.append((0xfe31eb4f, 0x2000))
        v.require(self.bridge == bridge and self.drive_events == events and self.writes == writes
                  and self.decisions == decisions and self.completions == expected
                  and self.load(self.file+28) == (1 if self.remaining else 2), "drive result")

    def respond(self, index, error):
        # Resume the first command only after its shared buffer contains
        # the second. The second pass starts at the task entry.
        cpu = self.cpu
        device = DEVICE+192*index
        if index:
            steps = [LOG1, LOG1, LOG1, (0xfe3f4480, (LOCK,), 0), LOG1, LOG1, (LOG, (0x23, 3), 0),
                     (0xfe2befd8, (1, device), 0), (0xfe2e3546, (), 0),
                     (0xfe2f3340, (device, 1, 0), int(not error))]
            cpu.reg_write(UC_ARM_REG_SP, SLOT+4096)
            start = 0xfe28e9b7
        else:
            steps = [(0xfe31011e, (), 0), LOG1, LOG1, (LOG, (0x22, 3), 0),
                     (0xfe2befd8, (0, DEVICE), 0), (0xfe3de25e, (0xfe74bdcc, 4, 0), 0),
                     (0xfe2bfb7e, (0,), 0), (0xfe3de25e, (0xfe74bdcc, 4, 0), 4),
                     (0xfe3de25e, (0xfe74be1c, 1, 0), 0), (0xfe30fdcc, (3, DEVICE+104), 0),
                     (0xfe30fca4, (3, 0), 0), (0xfe30fe6a, (3, None), 1), (LOG, (0x22, 6), 0),
                     (0xfe2f218a, (DEVICE, NODE, SLOT, 512, 0), 0), (0xfe2f2074, (DEVICE, 0, 0), 1)]
            cpu.context_restore(self.saved)
            start = 0xfe28ea0b
        if error:
            steps.extend([(LOG, (0x23, 6), 0), LOG3, (0xfe3f5066, (2,), 0),
                          (0xfe5ab17c, (0x82104001,), 0), (STAGE, (FM_TASK, FM, 6, 1, 2), 0)])
        else:
            steps.extend([(0xfe2bf276, (device, index), 0), (0xfe48b714, (device+156, None, 65+index), 0)])
            if index:
                steps.append((0xfe516c80, (), 0))
            steps.extend([(0xfe267ebe, (device, device+156, index, 0), 0),
                          (0xfe51640c, (index,), 0), (0xfe2bf1ac, (device, index), 0),
                          (0xfe46eb84, (index,), 0), (0xfe46ebaa, (0,), 0), (0xfe46eb9c, (index,), 0),
                          *([LOG3]*(index+1)), (STAGE, (FM_TASK, FM, 6, 0, 1+index), 0),
                          (0xfe28f686, (index,), 0), (LOG, (0x22+index, 3), 0)])
        self.routing = True
        self.pending = deque(steps)
        with self.allow(*ROUTE):
            cpu.emu_start(start, STOP, count=5000)
        self.routing = False
        v.require(not self.pending and cpu.reg_read(UC_ARM_REG_PC) == 0xfe28ea40 and
                  list(self.file_queue) == [(FM, 6, int(error), 1+index)], "drive event")
        packet = self.file_queue.popleft()
        steps = [LOG3]
        if error:
            steps.append((LOG, (0x24, 5), 0))
        steps.extend([(0xfe3fb3d8, (), 0), (0xfe31dd30, (FM, 1+index), 0), LOG3])
        steps.extend((SET, (key+index, None, 4), 0) for key in
                     (0x80000020, 0x2010006, 0x2010000, 0x2010010, 0x2010015))
        if index:
            steps.extend(MATCH)
        self.in_file = True
        self.call(0xfe5a7dc7, packet, self.file, *steps, (0xfe3fb3f6, (), 0), limit=5000)
        self.in_file = False


CASES = {"second": 0, "both": 0, "error": 0, "third": 0, "waiting": 0x2000}


def check_frames(dest):
    names = {f"v48-{heap}-{name}.png" for heap in ("nested", "fallback")
             for name, pending in CASES.items() if not pending}
    v.require({p.name for p in dest.iterdir()} == names, "V48 capture set")
    for name in names:
        v.require(sha256((dest/name).read_bytes()).hexdigest() == PNG, "changed frame " + name)


def main(out, rom, dest=None):
    if dest:
        v.require(not dest.exists(), "choose a fresh capture directory")
        neutral()
    data = bundle(out, rom, verify_v33)
    pixels, packets = expected_pixels(*data[1:3]), stock(data[0])
    counts = {0: 0, 0x2000: 0}
    for name, pending in CASES.items():
        class Probe(Dual):
            scenario = name
            timing = "early"

        for pool, thumb, ten, kind in product(FLAGS, FLAGS, FLAGS, (0, 14)):
            r = Probe.__new__(Probe)
            try:
                r.__init__(data, packets, thumb, pool, ten, kind, "last")
            except Measured:
                v.require(pending and r.load(SEQ+32) == pending, "wrong remaining bits")
            else:
                v.require(not pending, "missing stage-one wait")
                r.finish_start(pixels)
                if dest and not thumb and ten and kind == 14:
                    heap = "nested" if pool else "fallback"
                    snapshot(r, pixels, dest, f"{heap}-{name}", "v48")
            counts[pending] += 1
        print("PASS:", name, "16 starts, pending", hex(pending))
    if dest:
        check_frames(dest)
    v.require(counts == {0: 64, 0x2000: 16}, "presence coverage")
    print("PASS: 80 starts, 64 verified menus, 16 pending 0x2000")
    print("LIMIT: supplied serial data, scheduling, locks and lower device services. No physical media.")


if __name__ == "__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))
