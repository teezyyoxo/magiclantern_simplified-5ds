# SPDX-License-Identifier: GPL-2.0-or-later
"""V48. Carry synthetic group-zero records through the IPC word receiver."""
from itertools import product
from pathlib import Path
import sys

from unicorn import UC_PROT_EXEC, UC_PROT_READ
from unicorn.arm_const import UC_ARM_REG_CPSR

from test_services import REGS
from test_startup_heap import PM_TASK
from test_startup_request import ALLOC, CTX, DRIVER, HOLD, INFO, INIT, LINK, PORT, RECEIVE, RX, VECTOR
from test_startup_resource import RPC
from test_startup_selection import (FIRST, FLAGS, PROVIDER, REGISTRY, RW, SEQ, STAGE,
                                    Measured, Selection, bundle, expected_pixels, stock, v, verify_v33)
from test_startup_serial import INSTALL, LINE, SerialStartup

JOB = PROVIDER+0x300


class Incoming(Selection):
    line = None
    irq = SerialStartup.irq

    def attach(self):
        # Start from the receive side of the V40 configuration. Use its
        # vector, listener and router, with no outbound transfer in progress.
        cpu = self.cpu
        saved = cpu.context_save()
        for page in (CTX, PORT, LINE, 0x1a000, 0xd2090000, 0xd4013000):
            cpu.mem_map(page, 4096, RW)
        self.ops, self.inputs, self.words_received = [], [], 0
        self.store(0x5490, CTX)
        self.store(CTX+12, self.load(0xfe0efb34))
        self.store(LINK+28, self.load(0x800040e4))
        with self.allow(*INIT, *INSTALL):
            self.call(0x80006071, (0,), None, DRIVER)
            self.call(0x80008891, (0, self.load(0x800040ec)), 0, (0x1d24, (RX,), 0))
        v.require(self.load(VECTOR+8*RX) == 0x80008859 and self.load(0xb060) == 0x800060bb
                  and self.load(LINK+28) == 0x80003cb3 and self.load(LINK+60) == 0xd20b0868, "IPC vector")
        previous = self.load(0x53b8), self.load(0x53c4)
        self.store(0x53b8, 1)
        self.store(0x53c4, REGISTRY)
        v.require(self.load(CTX+12) == 0x80003639, "dispatcher")
        cpu.mem_protect(0x80000000, 4096, RW | UC_PROT_EXEC)
        kernel = bytes(cpu.mem_read(0x80000800, 2048))
        with self.allow(*RECEIVE, *RPC):
            super().attach()
        cpu.mem_protect(0x80000000, 4096, UC_PROT_READ | UC_PROT_EXEC)
        entries = [0xfe0ef660, 0xfe0ef24c]
        if self.scenario == "reverse":
            entries.reverse()
        v.require(cpu.mem_read(0x80000800, 2048) == kernel and [x[0] for x in self.inputs] == entries
                  and self.words_received == (54 if self.scenario == "second" else 76), "IPC history")
        self.store(0x53b8, previous[0])
        self.store(0x53c4, previous[1])
        cpu.context_restore(saved)

    def step(self, cpu, pc, size, data):
        if self.line == RX and pc in (0xfe0ef660, 0xfe0ef24c):
            self.inputs.append((pc, *(cpu.reg_read(r) for r in REGS[:3])))
            v.require(self.load(0x44d0) == 1 and cpu.reg_read(UC_ARM_REG_CPSR) & 128, "outside interrupt")
        super().step(cpu, pc, size, data)

    def call(self, name, args, expected, *calls, **opts):
        if name not in (0xfe0ef661, 0xfe0ef24d):
            return super().call(name, args, expected, *calls, **opts)
        page, length = args
        key = 0x4006 if page == FIRST else 0x4007
        # Reuse only V47 synthetic data. Clear both header and body before delivery.
        body = bytes(self.cpu.mem_read(page, length))
        self.cpu.mem_write(page, bytes(length))
        data = [0x2000000 | key, 0x4000000 | length]
        data.extend(0x8000000 | int.from_bytes(body[i:i+2], "little") for i in range(0, length, 2))
        count = len(self.inputs)
        if key == 0x4007:
            calls = (*calls[:-1], (0xfe3f4510, (4,), JOB), (STAGE, (PM_TASK, self.manager_addr, 26, JOB, 4), 0))
        # The IRQ replay uses the ROM mask and disabled logger paths.
        calls = [step for step in calls if step[0] not in (0xfe3f4440, 0xfe3f4448, 0xfe3f4530)]
        for n, word in enumerate(data):
            self.store(PORT+0x48, word)
            final = n+1 == len(data)
            steps = [HOLD] if not n else [(ALLOC, (length,), page), DRIVER] if n == 1 else []
            if final:
                steps.extend([(0x80006fc4, (0x3e,), 0), INFO, (0x8000702c, (64, 1, None, key, length), 0), *calls])
            self.words_received += 1
            with self.allow((0xfe466466, 0xfe4664ac)):
                self.irq(RX, DRIVER, DRIVER, *steps)
            v.require(len(self.inputs) == count+int(final), "premature callback")
        v.require(self.inputs[-1] == (name-1, page, length, 0) and self.cpu.mem_read(page, length) == body
                  and not any(self.load(a) for a in (LINK, LINK+32, LINK+36)), "receive result")
        if key == 0x4007:
            v.require(self.load(JOB) == 0xfe0fe459, "manager job")
            # Schedule the captured job after IRQ return. Bound its two downstream services.
            with self.allow((0xfe351414, 0xfe35143a), (0xfe0fe458, 0xfe0fe462), (0xfe120bc4, 0xfe120bd2)):
                self.call(0xfe465ab9, (self.manager_addr, 26, JOB, 4), self.machine_addr,
                          (0xfe120dfe, (), 0), (0xfe11f1b4, (), 0), (0xfe3f4520, (JOB,), 0))


def main(out, rom):
    data = bundle(out, rom, verify_v33)
    pixels, packets = expected_pixels(*data[1:3]), stock(data[0])
    complete = held = 0
    for name, when in product(("first", "second", "reverse"), ("early", "late")):
        class Probe(Incoming):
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
        print("PASS:", name, when, "16 starts, IPC and manager dispatch")
    v.require((complete, held) == (48, 48), "IPC coverage")
    print("PASS: 96 starts, 48 verified menus and 48 pending 0x80")
    print("LIMIT: synthetic words, supplied IPC context, allocator, services and schedules. No live peer.")


if __name__ == "__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))
