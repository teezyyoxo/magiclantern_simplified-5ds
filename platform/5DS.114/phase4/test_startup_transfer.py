# SPDX-License-Identifier: GPL-2.0-or-later
"""V40. Separate completion of the ring transfer from the resource notification."""
from itertools import product
from pathlib import Path
import sys

from unicorn.arm_const import UC_ARM_REG_R0

from test_startup_request import (ACK_SEM, CTX, CURRENT, DRIVER, ENVELOPE, EVENT, FIELD, FLAGS, HOLD, INBOX,
                                  INFO, JOB, MACHINE, OWNER, PAGE, PORT, RECEIVE, RW, RX, SEND,
                                  SEQ, SYNC, THREAD, VECTOR, WIRE, Request, SerialStartup, bundle,
                                  expected_pixels, stock, v, verify_v33)

DMA, CHANNEL, SIGNAL = 0x102, 0xd0030900, 0xc0002
ACK, END = 0xfff3, 0xfff4
TRACE = (0x8000702c, (0x3f, 5), 0)
SETUP = (0x8000702c, (0, 2), 0)
RELEASE = (0x80006fc4, (0x3e,), 0)
TRANSFER = [(0x80003bc4, 0x80003c24), (0x80008034, 0x80008094), (0x800080bc, 0x800081a8),
            (0x800090d6, 0x80009176), (0x80008bd2, 0x80008c2a), (0x80006d38, 0x80006d42)]


class Transfer(Request):
    source_order = "after"
    schedule = "blocked"
    finishing = False
    ack_first = False

    def step(self, cpu, pc, size, data):
        if self.finishing and pc == 0x8000700c and cpu.reg_read(UC_ARM_REG_R0) == SIGNAL:
            return
        super().step(cpu, pc, size, data)

    def transfer_boundary(self):
        """V40 runs after stage zero, with an idle interrupt return frame."""
        return None

    def control(self, command, *services):
        resume = self.transfer_boundary()
        self.store(PORT+0x48, 0x1000000 | command)
        SerialStartup.irq(self, RX, DRIVER, DRIVER, INFO, *services, interrupted=resume)

    def pending_resource(self):
        v.require(self.load(CURRENT) == OWNER and self.load(INBOX) == THREAD
                  and self.load(SEQ+32) == 0x200 and self.load(FIELD) and not self.depth()
                  and not self.replies and not self.posts and self.transmit == WIRE,
                  "transport advanced resource startup")

    def client(self):
        self.process()
        self.pending_resource()
        self.finish_transfer()
        with self.ticking():
            for _ in range(110):
                self.pulse()
                self.pending_resource()
        # Positive control after the silent interval.
        self.incoming(self.posted)
        self.events_in.append(EVENT)
        self.posted += 1
        self.process()
        v.require(self.gates == [1] and self.replies == 1 and not self.load(FIELD)
                  and self.posts == [1], "positive notification control")

    def finish_transfer(self):
        """Drive the four completion interrupts, checking state after each."""
        self.cpu.mem_map(0xd0030000, 4096, RW)
        self.cpu.mem_map(0xd0005000, 4096, RW)
        # Header of the allocation modeled in Request. The release wrapper
        # should recover its original address exactly once.
        self.store(JOB-4, JOB-32)
        v.require(self.load(VECTOR+8*DMA) == 0x80003bc5 and self.load(CTX+20) == SIGNAL,
                  "DMA vector or acknowledgement semaphore")
        watching = self.watching
        self.watching = self.finishing = True
        post = [(0x10ea, (16,), ENVELOPE), (0x1284, (ENVELOPE,), 0)]
        irq = [(0x8000702c, (0x3f, 2), 0), *post]
        # Drive the installed vectors. These interrupts describe the two
        # possible acknowledgement orders. The mapped ports perform no I/O.
        with self.allow(*SYNC, *SEND, *RECEIVE, *TRANSFER), self.ticking():
            self.control(ACK, *post, TRACE, HOLD, *[SETUP]*4)
            self.pending_resource()
            v.require(self.load(CHANNEL) == 1 and self.load(CHANNEL+8) == PAGE
                      and self.load(CHANNEL+16) == 0xf0100 and self.load(0xd0005414) == 13
                      and self.transport == [1, 3, 5], "first DMA configuration")
            SerialStartup.irq(self, DMA, *irq, INFO, *[SETUP]*4, interrupted=self.transfer_boundary())
            self.pending_resource()
            v.require(self.load(CHANNEL) == 1 and self.load(CHANNEL+8) == PAGE
                      and self.load(CHANNEL+16) == 4 and self.transport == [1, 3, 5, 6],
                      "second DMA configuration")
            finish = [RELEASE, RELEASE, (0x1284, (JOB-32,), 0)]
            if self.ack_first:
                self.control(END, TRACE)
                v.require(self.load(ACK_SEM+8) == 1, "transfer acknowledgement")
                self.pending_resource()
                SerialStartup.irq(self, DMA, *irq, TRACE, *finish, interrupted=self.transfer_boundary())
            else:
                SerialStartup.irq(self, DMA, *irq, TRACE, interrupted=self.transfer_boundary())
                v.require(self.load(ACK_SEM) == THREAD and self.load(ACK_SEM+8) == 0xffffffff
                          and self.load(CURRENT) == OWNER and not self.load(INBOX+12)
                          and self.load(CTX+28) == JOB and not self.depth() and not self.replies,
                          "expected IPC to wait for the acknowledgement")
                self.control(END, TRACE, *finish)
        self.finishing, self.watching = False, watching
        self.pending_resource()
        v.require(self.transport == [1, 3, 5, 6, 8] and not self.load(MACHINE+28)
                  and not self.load(CTX+28) and not self.load(ACK_SEM+8)
                  and self.load(CTX+40) == self.load(CTX+44) == CTX+40,
                  "job still active")

    def revisit(self):
        self.expire(False)
        v.require(self.ticks == 121 and self.transmit == WIRE and not self.depth(),
                  "unexpected follow-up")


def main(out, rom):
    data = bundle(out, rom, verify_v33)
    pixels, packets = expected_pixels(*data[1:3]), stock(data[0])
    runs = 0
    for pool, thumb, ten, kind, early in product(FLAGS, FLAGS, FLAGS, (0, 14), FLAGS):
        class Probe(Transfer):
            ack_first = early

        r = Probe(data, packets, thumb, pool, ten, kind, "first")
        r.finish_start(pixels)
        runs += 1
        print("PASS:", pool, thumb, ten, kind, "ack before last DMA" if early else "ack after last DMA")
    v.require(runs == 32, "transfer coverage")
    print("PASS: 32 transfer completions, 3520 quiet ticks, 32 separate notifications")
    print("LIMIT: peer words and DMA interrupts supplied. No device or data transfer.")


if __name__ == "__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))
