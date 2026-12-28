# SPDX-License-Identifier: GPL-2.0-or-later
"""V36. Deliver paired 5DS.114 startup notices through the registered serial IRQs."""
from collections import deque
from hashlib import sha256
from itertools import product
from pathlib import Path
import sys

from unicorn import UC_HOOK_MEM_WRITE, UC_PROT_EXEC, UC_PROT_READ
from unicorn.arm_const import (UC_ARM_REG_CPSR, UC_ARM_REG_LR, UC_ARM_REG_PC,
                               UC_ARM_REG_SP, UC_ARM_REG_SPSR)

from test_dispatch import CURRENT
from test_peer_link import BUSY, GO, IN, MREQ, OUT, SIO, SIO3
from test_receiver import BUFFERS, LISTENER, MIRROR, RECORDS, RX
from test_services import STACK, STOP
from test_startup_heap import LOCK, LOG, Ordered, PM_TASK, STAGE
from test_startup_overlap import MASK
from test_startup_queue import (FLAGS, IRQ, NativeQueue, PNG, RW, SEQ, bundle, expected_pixels,
                                neutral, snapshot, stock, v, verify_v33, words)

REQUEST, WORD = 0x12a, 0x147
VECTOR, LINE, LEVEL = 0x1a770, 0xd4011000, 0xd20b001c
INSTALL = [(0xfe54b63e, 0xfe54b64e), (0xfe323bb4, 0xfe323c30), (0xfe323930, 0xfe32397c),
           (0xfe3f4378, 0xfe3f437c), (0x1774, 0x17a2), (0x1d2c, 0x1d30),
           (0xfe2fbe18, 0xfe2fbe3a), (0xfe27d9f0, 0xfe27da06)]
DISPATCH = [(0x18, 0x1c), (0xfe0ee43c, 0xfe0ee4f0), (0xfe2fbd98, 0xfe2fbdf6),
            (0xfe27da3a, 0xfe27da4c), (0xfe3f3f8e, 0xfe3f3f98), (0x80000ad6, 0x80000b10),
            (LOG, LOG+4), (0x268, 0x27a), (0x330, 0x33a)]
RECEIVER = [(0xfe32397c, 0xfe323bb4), (0xfe4c3f60, 0xfe4c3f6e), (0xfe323dee, 0xfe323e5a),
            (0xfe54b552, 0xfe54b560), (0xfe54b5cc, 0xfe54b5d0), (0xfe54b5fa, 0xfe54b5fe),
            (0xfe54b60e, 0xfe54b618), (0xfe54b624, 0xfe54b63e), (0xfe465d3e, 0xfe465de0)]
TIMINGS = ("separate", "busy", "during")


class SerialStartup(NativeQueue):
    line = None

    def factory_steps(self, calls):
        self.copy(LISTENER, 0xfeeaa720+LISTENER-0x4000, 0x60)
        v.require(self.load(LISTENER) == 0xfe54b551, "listener already registered")
        self.code.append((0xfe54b804, 0xfe54b818))
        steps = super().factory_steps(calls)
        steps.remove((0xfe54b804, (0xfe465d3f, 0), 0))
        return steps

    def initial_steps(self):
        cpu = self.cpu
        v.require(self.load(LISTENER) == 0xfe465d3f, "missing constructor registration")
        for page in (0xd2090000, 0xd4013000, LINE, SIO):
            cpu.mem_map(page, 4096, RW)
        cpu.mem_map(0x1a000, 8192, RW)
        cpu.mem_map(RECORDS, 0xa000, RW)
        self.copy(RX, 0xfeeaa720+RX-0x4000, 56)
        self.copy(0x44b0, 0xfeeaa720+0x44b0-0x4000, 8)
        self.copy(0x549c, 0xfeeaa720+0x549c-0x4000, 4)
        v.require(not self.load(0x549c), "unexpected initialized logger")
        self.code.extend(INSTALL)
        steps = super().initial_steps()
        v.require(steps[1][0] == 0xfe54b63e, "wrong stage zero setup")
        allocations = []
        for i in range(80+50+5):
            addr = RECORDS+i*0x110
            allocations.extend([(0xfe3f4510, (261,), addr), (0xfe3f44f8, (addr+4, 256), 0)])
        steps[1:2] = [*allocations, (0x1d24, (REQUEST,), 0), (0x1d24, (WORD,), 0)]
        return steps

    def step(self, cpu, pc, size, data):
        if self.line in (REQUEST, WORD):
            v.require(cpu.reg_read(UC_ARM_REG_CPSR) & IRQ, f"unmasked IRQ at {pc:#x}")
            if pc in (MREQ-1, SIO3-1, 0xfe465d3e, 0xfe0fd02e, 0xfe0fd044,
                      0xfe0fd04e, 0xfe0fd062, 0xfe465d7c, 0xfe323b46):
                v.require(self.load(0x44d0) == self.load(CURRENT+4) == 1, "IRQ context")
                self.trace.append(pc)
            if pc == 0xfe0fd044:
                v.require(not self.load(GO) and not self.load(0x5118), "early clock or flag")
                if self.timing == "during":
                    # Only the external level changes here. A masked interrupt
                    # must wait for exception return before entering the vector.
                    self.store(LEVEL, 1 << 16)
                    self.raised = True
        super().step(cpu, pc, size, data)

    def irq(self, line, *services, interrupted=None, stack=STACK):
        cpu = self.cpu
        v.require(self.line is None and not self.load(0x44d0) and not self.load(CURRENT+4)
                  and not self.pending, "previous IRQ or service still active")
        self.pending = deque(services)
        self.store(LINE, line)
        self.store(LINE+16, 0)
        self.ops.clear()
        self.line = line
        # Supply exception entry state and interrupt ID. Let the vector
        # save/restore the interrupted SVC context and select the handler.
        if interrupted is None:
            cpu.reg_write(UC_ARM_REG_CPSR, 0x73)
            cpu.reg_write(UC_ARM_REG_SP, stack)
        resume = STOP if interrupted is None else interrupted
        psr, sp = cpu.reg_read(UC_ARM_REG_CPSR), cpu.reg_read(UC_ARM_REG_SP)
        v.require(psr & 0xbf == 0x33 and (interrupted is None or cpu.reg_read(UC_ARM_REG_PC) == resume),
                  "expected an interruptible Thumb supervisor context")
        cpu.reg_write(UC_ARM_REG_CPSR, 0xd2)
        cpu.reg_write(UC_ARM_REG_SPSR, psr)
        cpu.reg_write(UC_ARM_REG_LR, resume+4)
        with self.allow(*DISPATCH, *RECEIVER, *MASK):
            cpu.emu_start(0x19, resume, count=2500)
        self.line = None
        v.require(cpu.reg_read(UC_ARM_REG_PC) == resume and cpu.reg_read(UC_ARM_REG_CPSR) == psr
                  and cpu.reg_read(UC_ARM_REG_SP) == sp and not self.pending
                  and self.load(LINE+16) == line and not self.load(0x44d0)
                  and not self.load(CURRENT+4), "IRQ return")

    def output(self, cpu, access, addr, size, value, unused):
        v.require(size == 4 and addr in (BUSY, GO, OUT), "unexpected serial output")
        self.ops.append((addr, value))

    def request(self, busy, raised=False):
        if not raised:
            self.store(LEVEL, 0)
            self.store(LEVEL, 1 << 16)
        v.require(self.load(LEVEL) == 1 << 16, "no request level")
        self.store(BUSY, int(busy))
        self.irq(REQUEST)
        v.require(self.load(RX+24) == int(busy) and
                  self.ops == ([] if busy else [(OUT, 0), (GO, 1)]), "request handling")

    def message(self, slot, kind):
        pm = self.manager_addr
        packet = self.buffer+20*slot
        addr = self.load(BUFFERS+4*slot)
        message = bytes((6, 5, 2, kind, 0, 0))
        if not slot or self.timing != "busy":
            self.request(False, self.raised)
        for offset in (0, 2, 4):
            final = offset == 4
            defer = final and not slot and self.timing == "busy"
            v.require(self.load(GO) == 1 and self.load(RX+8) == offset, "unexpected clock")
            if defer:
                self.request(True)
            if final and self.timing == "during":
                self.store(LEVEL, 0)
            self.store(GO, 0)
            self.store(IN, int.from_bytes(message[offset:offset+2], "big"))
            steps = []
            if not offset:
                steps = [(0xfe52a4cc, (3,), 0)]
            if final:
                steps.append((0xfe3f4528, (MIRROR, addr+4, 6), self.copy))
                steps.extend([(STAGE, (PM_TASK, pm, 10, packet, 20), 0),
                              (0xfe52a552, (3,), 0)])
            self.irq(WORD, *steps)
            clocks = [(OUT, 0), (GO, 1)] if not final or defer else []
            v.require(self.ops == [(BUSY, 0), *clocks] and not self.load(RX+24) and
                  self.load(RX+4) == slot+final and self.load(pm+24) == slot+final,
                      "wrong clock or callback sequence")
        v.require(self.cpu.mem_read(MIRROR, 6) == message and self.load(0x5118) == 1
                  and self.cpu.mem_read(packet, 20) == words(2, kind, addr+8, 2, 0)
                  and self.load(pm+20) == slot+1 and not self.load(RX+8), "serial notice")

    def drain_notice(self, kind, slot):
        pm, packet = self.manager_addr, self.buffer+20*slot
        addr = self.load(BUFFERS+4*slot)
        service = {0: 0xfe34d8b2, 14: 0xfe34f0c4}[kind]
        self.call(0xfe465ab9, (pm, 10, packet, 20), self.machine_addr,
                  (service, (pm, addr+8, 0), 0), *LOCK)
        v.require(self.load(pm+24) == 1-slot, "pending notice")

    def other_completion(self):
        Ordered.signal(self, 0x200)

    def serial_posts(self):
        return self.notice_order != "first"

    def notify_manager(self):
        cpu = self.cpu
        for line, handler in ((REQUEST, MREQ), (WORD, SIO3)):
            v.require(cpu.mem_read(VECTOR+8*line, 8) == words(handler, 0), "handler installation")
        v.require(self.load(RX+40) == 0xfe54b553 and self.load(RX+48) == LEVEL and
                  self.load(RX+52) == 0xd4013048 and not self.load(0x5118)
                  and all(self.load(BUFFERS+i*4) == RECORDS+i*0x110 for i in range(135)),
                  "wrong receiver initialization")
        self.code.extend([(0xfe34fb02, 0xfe34fc78), (0xfe34fe80, 0xfe34fe98)])
        self.ops, self.trace, self.raised = [], [], False
        cpu.hook_add(UC_HOOK_MEM_WRITE, self.output, begin=SIO, end=SIO+4095)
        # The IRQ stack occupies the first half of the page below kernel code.
        kernel = bytes(cpu.mem_read(0x80000800, 2048))
        cpu.mem_protect(0x80000000, 4096, RW | UC_PROT_EXEC)
        first = self.notice_order == "first"
        if not first:
            self.other_completion()
        if self.priority is not None:
            self.wait_for_stage()
        self.message(0, self.event_kind)
        v.require(self.posts == ([] if first else [1]) and self.load(SEQ+32) == (0x200 if first else 0)
                  and self.raised == (self.timing == "during"), "first callback")
        self.message(1, 14-self.event_kind)
        # Two clocks precede each final word. A busy request enters the
        # handler once by vector and once inline after the callback returns.
        word = [SIO3-1, 0xfe323b46]
        busy = [MREQ-1] if self.timing == "busy" else []
        post = [0xfe0fd062] if self.serial_posts() else []
        v.require(self.trace == [MREQ-1, *word, *word, *busy, SIO3-1, 0xfe465d3e,
                                 0xfe0fd02e, 0xfe0fd044, 0xfe0fd04e, *post, 0xfe465d7c,
                                 0xfe323b46, MREQ-1, *word, *word, SIO3-1, 0xfe465d3e,
                                 0xfe323b46], "unexpected re-entry or callback order")
        cpu.mem_protect(0x80000000, 4096, UC_PROT_READ | UC_PROT_EXEC)
        self.drain_notice(self.event_kind, 0)
        self.drain_notice(14-self.event_kind, 1)
        v.require(cpu.mem_read(0x80000800, 2048) == kernel, "IRQ stack escaped")
        if first:
            self.other_completion()
        v.require(self.posts == [1] and self.sent == [0, 1] and not self.load(SEQ+32)
                  and self.startup[-2:] == [0xfe0f15bc]*2, "wrong notification count")
        self.startup.pop()


def check_frames(dest):
    names = {f"v36-{heap}-{timing}-{order}.png"
             for heap, timing, order in product(("nested", "fallback"), TIMINGS, ("last", "waiting"))}
    v.require({f.name for f in dest.iterdir()} == names, "V36 capture set")
    for name in names:
        v.require(sha256((dest/name).read_bytes()).hexdigest() == PNG, "changed frame " + name)


def main(out, rom, dest=None):
    if dest:
        v.require(not dest.exists(), "choose a fresh capture directory")
        neutral()
    data = bundle(out, rom, verify_v33)
    pixels, packets = expected_pixels(*data[1:3]), stock(data[0])
    runs = 0
    for pool, thumb, ten, kind, timing in product(FLAGS, FLAGS, FLAGS, (0, 14), TIMINGS):
        for order in ("first", "last", "waiting"):
            class Probe(SerialStartup):
                priority = 0x14 if order == "waiting" else None

            Probe.timing = timing
            r = Probe(data, packets, thumb, pool, ten, kind, order)
            r.finish_start(pixels)
            runs += 1
            if dest and not thumb and ten and kind == 14 and order != "first":
                heap = "nested" if pool else "fallback"
                name = f"{heap}-{timing}-{order}"
                snapshot(r, pixels, dest, name, "v36")
        print("PASS:", pool, thumb, ten, kind, timing, "buffered both orders and direct")
    if dest:
        check_frames(dest)
    v.require(runs == 144, "serial coverage")
    print("PASS: 144 serial pairs, one stage-one delivery per pair")
    print("LIMIT: synthetic peer, IRQ arrival, services and tasks. No hardware timing claim.")


if __name__ == "__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))
