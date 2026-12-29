# SPDX-License-Identifier: GPL-2.0-or-later
"""V63. Follow the same publications and their output through both serial interrupts."""
from gc import collect
from pathlib import Path
import sys

from unicorn import UC_HOOK_MEM_WRITE, UC_PROT_EXEC, UC_PROT_READ

from test_startup_publish_drive import (ALLOC, COPY, CURRENT, LISTEN, REGS, RUN, SENDER, THREAD,
                                        Publisher, Replay, bundle, expected_pixels, stock, v, verify_v33)
from test_startup_serial import (BUFFERS, BUSY, GO, IN, INSTALL, LEVEL, LISTENER, MIRROR, MREQ, OUT,
                                 RECORDS, REQUEST, RW, RX, SIO, SIO3, VECTOR, WORD, SerialStartup)

ENTER, LEAVE = (0xfe52a4cc, (3,), 0), (0xfe52a552, (3,), 0)
PAGE = 0x80000000


class SerialReports(Publisher):
    profile_name = "ready"
    sender_priority = 19
    line = None
    serial_output = SerialStartup.output

    def step(self, cpu, pc, size, data):
        if pc == 0xfe54b63e:
            self.serial_args = tuple(cpu.reg_read(r) for r in REGS)
        if self.line and pc in (MREQ-1, SIO3-1, LISTEN-1):
            v.require(self.load(CURRENT+4) == self.load(0x44d0) == 1, "IRQ context")
            self.entries.append(pc)
        super().step(cpu, pc, size, data)

    def setup_reports(self):
        super().setup_reports()
        # Recreate the serial installation after the menu using the captured arguments.
        cpu = self.cpu
        cpu.mem_map(SIO, 4096, RW)
        cpu.mem_map(RECORDS, 0xa000, RW)
        self.copy(RX, 0xfeeaa720+RX-0x4000, 56)
        self.routing_reports = False
        with self.allow(*INSTALL, (0xfe54b804, 0xfe54b818)):
            steps = []
            for i in range(135):
                addr = RECORDS+i*0x110
                steps.extend([(ALLOC, (261,), addr), (0xfe3f44f8, (addr+4, 256), 0)])
            Replay.call(self, 0xfe54b805, (LISTEN, 0), None)
            Replay.call(self, 0xfe54b63f, self.serial_args, 0, *steps, (0x1d24, (REQUEST,), 0),
                        (0x1d24, (WORD,), 0), limit=30000)
        v.require(self.load(LISTENER) == LISTEN and self.load(VECTOR+8*WORD) == SIO3
                  and self.load(VECTOR+8*REQUEST) == MREQ, "serial registration")
        self.routing_reports = True
        self.code.append((0xfe54b5fe, 0xfe54b60e))
        self.ops, self.entries, self.transfers = [], [], []
        cpu.hook_add(UC_HOOK_MEM_WRITE, self.serial_output, begin=SIO, end=SIO+4095)
        # IRQ stack and code share one page in this model.
        self.original = cpu.mem_read(PAGE+2048, 2048)
        cpu.mem_protect(PAGE, 4096, RW | UC_PROT_EXEC)

    def receive_publication(self, group, item, body, flag, tracked, change, slot):
        cpu = self.cpu
        frame = bytes((4+len(body), 3+len(body), group, item))+body
        n = self.load(RX+4)
        addr = self.load(BUFFERS+4*n)+4
        self.store(LEVEL, 1 << 16)
        self.store(BUSY, 0)
        SerialStartup.irq(self, REQUEST)
        v.require(self.ops == [(OUT, 0), (GO, 1)], "request clock")
        for i in range(0, len(frame), 2):
            final = i+2 == len(frame)
            v.require(self.load(GO) == 1 and self.load(RX+8) == i, "incoming word clock")
            self.store(GO, 0)
            self.store(IN, int.from_bytes(frame[i:i+2], "big"))
            services = [] if i else [ENTER]
            if final:
                services.extend([(COPY, (MIRROR, addr, len(frame)), self.copy), LEAVE])
            SerialStartup.irq(self, WORD, *services)
            clocks = [] if final else [(OUT, 0), (GO, 1)]
            v.require(self.ops == [(BUSY, 0), *clocks] and self.load(RX+4) == n+final,
                      "receive cursor")
        v.require(cpu.mem_read(MIRROR, len(frame)) == frame and self.entries[-1] == LISTEN-1
                  and len(self.sent) == self.load(self.manager_addr+24) == 1 and not self.arrivals
                  and self.load(RUN+20*8) == THREAD and self.load(CURRENT) == SENDER,
                  "notice queued before dispatch")
        # Yield only the fixture sender. Leave both waiting workers at stock priority.
        cpu.mem_write(RUN+19*8, bytes(8))
        self.set_ready(SENDER, 26)
        self.store(CURRENT+12, RUN+20*8)
        Replay.call(self, 0x80000a97, (), None,
                    *self.report_steps(addr+4, group, tracked, change, slot), limit=60000)
        cpu.mem_write(RUN+26*8, bytes(8))
        self.store(CURRENT+12, self.set_ready(SENDER, 19))
        return addr+4

    def check_outgoing(self, slot, frames):
        super().check_outgoing(slot, frames)
        for index, frame in enumerate(frames, slot):
            v.require(self.load(RX+16) == index, "output cursor")
            self.store(LEVEL, 0)
            self.store(IN, 0)
            self.store(GO, 0)
            SerialStartup.irq(self, REQUEST, ENTER)
            result = bytearray()
            for i in range(0, len(frame), 2):
                v.require(self.ops == [(OUT, self.load(OUT)), (GO, 1)] and self.load(RX+20) == i+2,
                          "transmit clock")
                result.extend(self.load(OUT).to_bytes(2, "big"))
                self.store(GO, 0)
                SerialStartup.irq(self, WORD, *([LEAVE] if i+2 == len(frame) else []))
                v.require(self.ops.pop(0) == (BUSY, 0), "word completion")
            v.require(result == frame and not self.ops and self.load(RX+16) == index+1
                      and self.cpu.mem_read(self.transmit(index)+2, 1) == bytes(1), "serial transfer")
            self.transfers.append(bytes(result))

    def exercise(self):
        super().exercise()
        self.cpu.mem_protect(PAGE, 4096, UC_PROT_READ | UC_PROT_EXEC)
        v.require(self.cpu.mem_read(PAGE+2048, 2048) == self.original
                  and self.entries.count(MREQ-1) == 11 and self.entries.count(SIO3-1) == 73
                  and self.entries.count(LISTEN-1) == 6 and len(self.transfers) == 5,
                  "serial interrupt coverage")


def main(out, rom):
    data = bundle(out, rom, verify_v33)
    packets, pixels = stock(data[0]), expected_pixels(*data[1:3])
    for copies in (1, 2):
        for pool in (False, True):
            r = SerialReports(data, packets, False, pool, True, 14, "last")
            r.check_path()
            r.check_lines(1)
            r.finish_start(pixels)
            r.copies = copies
            r.exercise()
            print("PASS: drive nodes", copies, "pool", pool, "output", [b.hex() for b in r.transfers])
            del r
            collect()
    print("PASS: 4 starts, 24 incoming frames, 20 outgoing frames and 336 serial interrupts")
    print("LIMIT: supplied input, clock, dispatch boundary and peer silence during output.")


if __name__ == "__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))
