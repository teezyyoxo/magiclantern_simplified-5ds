# SPDX-License-Identifier: GPL-2.0-or-later
"""V78. Separate diagnostic queue progress from recovery of USB setup."""
from collections import deque

from unicorn.arm_const import UC_ARM_REG_LR

from test_services import Replay
from test_startup_queue import RECV, words
from test_startup_report import ERROR_KEY, LOG, PM_TASK, STAGE
from test_startup_usb_bus_worker import sample
from test_startup_usb_channel_schedule import OBJECT, PACKET, POSTER
from test_startup_usb_late import Late, REPORT, SUSPEND
from test_startup_usb_nested_deadline import (CURRENT, DONE, IDLE, MUTEX, REGS, SENDER, STOP,
                                              SWITCH, TIMERS, Later, v)
from test_usb_replay import run

FLAG, PANIC, LOGGER = 0x4548, 0x44c0, 0x549c
QUEUE = OBJECT+44
ROOT, TASK, PROPERTY, BODY, ENVELOPE, RING, RESULT = (0x39c000+i for i in
                                                     (0, 1024, 1088, 1120, 1152, 1184, 1200))
OUTPUT = 0xfe3f4130
CODE = [(OUTPUT, OUTPUT+4), (0xa3c, 0xa86), (0x26e2, 0x26f6), (0x21e0, 0x2222),
        (0x4e4, 0x51e), (0x2574, 0x25c6), (0x3122, 0x31a0),
        (0x800054fc, 0x800055e6)]


def exercise(r):
    # Check that a completed read can still carry retained port data.
    trace = sample(r, (0x20002, 1), fault_at=8, fault="missing")
    v.require(trace[7][3] == trace[8][3] == 2 and len(trace) == 24, "retained data")


class Review(Later):
    first = True
    full = False
    checking = False
    recovery_checks = 0

    def release_sender(self):
        super().release_sender()
        v.require(self.recovery_checks == 2 and self.load(FLAG) == 1, "report coverage")

    def step(self, cpu, pc, size, data):
        if self.checking and pc == 0xfe465ce2:
            # This is the error property, separate from the manager reply.
            return Late.step(self, cpu, pc, size, data)
        if self.checking and self.pending and pc == self.pending[0][0]:
            return Replay.step(self, cpu, pc, size, data)
        super().step(cpu, pc, size, data)

    def fixture(self):
        cpu = self.cpu
        cpu.mem_map(ROOT, 4096)
        v.require(not any(cpu.mem_read(QUEUE, 44)) and self.load(0x46bc) == 60,
                  "spare diagnostic queue")
        # Model the logger with its own task object and one-slot queue.
        # Priority setting and the property post remain service boundaries.
        self.store(0x46bc, 61)
        cpu.mem_write(QUEUE, bytes(cpu.mem_read(OBJECT, 44)))
        self.store(QUEUE+16, 1 | (int(self.full) << 16))
        self.store(QUEUE+20, RING)
        self.store(QUEUE+24, 0)
        if self.full:
            self.store(RING, ROOT+1280)
        self.store(LOGGER, ROOT)
        self.store(ROOT+4, TASK)
        self.store(TASK, self.load(0x35b8))
        self.store(TASK+12, 6)
        generation = self.load(QUEUE+36) >> 16
        self.store(TASK+16, ((generation << 16) | 61) << 1)
        self.code.extend(CODE)

        def name(handle, dest):
            self.store(dest, self.load(0xfe741e48))
            return 0

        return [(0xfe3f4438, (10, None), name), (0xfe465788, (), 0),
                *[(LOG, (0x8b, 6), 0)]*3, (0xfe3f4510, (16,), PROPERTY),
                (0xfe3f4528, (PROPERTY+12, None, 4), self.copy),
                (STAGE, (PM_TASK, self.manager_addr, 6, PROPERTY, 16), 0),
                (0xfe52ba7a, (None,), 0), (0xfe595676, (None, None), 0),
                (LOG, (0x8b, 6), 0), (0x10ea, (12,), BODY), (0x1c60, (3, 12), 0),
                (0x10ea, (16,), ENVELOPE)]

    def suspend(self):
        cpu = self.cpu
        v.require(self.load(FLAG) == 1 and self.load(0x5c78) == 0xfe0eef6b, "repeat state")
        if not self.first:
            return super().suspend()
        # Controlled first-report comparison. The earlier startup history
        # already set this flag. Do not infer a natural reset of the flag.
        self.store(FLAG, 0)
        self.slice(self.start_task(SENDER), REPORT)
        v.require(cpu.reg_read(REGS[2]) == 0x20c and cpu.reg_read(UC_ARM_REG_LR) == 0xfe49d931,
                  "USB diagnostic")
        self.pending = deque(self.fixture())
        original = self.code
        self.code = [(a, b) for a, b in original if not any(a <= p < b for p, _, _ in self.pending)]
        self.reporting = self.checking = True
        self.slice(REPORT | 1, SWITCH)
        self.code = original
        self.checking = False
        v.require(not self.pending and cpu.mem_read(PROPERTY, 16) == words(1, ERROR_KEY, 4, 29)
                  and cpu.mem_read(BODY, 12) == words(0xfdfa0000, 2, 0x20000)
                  and cpu.mem_read(ENVELOPE, 16) == words(ROOT, 14, BODY, 0)
                  and cpu.mem_read(ROOT+36, 768) == bytes([8, 0, 0])*256, "diagnostic records")
        if self.full:
            self.unblock()
        self.reporting = False
        self.task_contexts[SENDER] = cpu.context_save(), cpu.reg_read(UC_ARM_REG_LR)
        v.require(self.load(RING) == ENVELOPE and self.load(QUEUE+16) == 0x10001
                  and self.load(CURRENT) == IDLE and not self.load(self.row)
                  and self.load(FLAG) == 1 and self.results == [(0xfe49d91e, 9, 1)]
                  and self.path == [(REPORT, SENDER, 0), (0xfe0eef6a, SENDER, 0),
                                    (0xfe0eef80, SENDER, 0), (0xfe465ce2, SENDER, 1),
                                    (0xfe0ef026, SENDER, 1), (SUSPEND, SENDER, 1)],
                  "first report and suspension")

    def unblock(self):
        cpu = self.cpu
        waiting = cpu.context_save()
        resume = cpu.reg_read(UC_ARM_REG_LR)
        v.require(resume == 0x8000553b and self.load(QUEUE) == SENDER
                  and self.load(self.load(SENDER+24)) == ENVELOPE and self.load(CURRENT) == IDLE
                  and not self.load(TIMERS) and not self.load(self.row), "blocked diagnostic")
        self.now += 15000
        self.tick()
        v.require(self.load(QUEUE) == SENDER and not self.load(self.row), "still blocked")
        # One external receive. No logger task or storage device is run.
        v.require(self.inject(self.load(RECV+4), self.load(TASK+16), RESULT, 0) == SWITCH
                  and self.load(CURRENT) == SENDER and self.load(RING) == ENVELOPE
                  and self.load(RESULT) == ROOT+1280, "queue space releases send")
        cpu.context_restore(waiting)
        self.slice(resume, SWITCH)

    def check_suspension(self):
        self.recovery_checks += 1
        if not self.first:
            super().check_suspension()
        if self.recovery_checks != 2:
            return
        if self.first:
            # Consume the diagnostic envelope without dispatching its contents.
            v.require(self.inject(self.load(RECV+4), self.load(TASK+16), RESULT, 0) == STOP
                      and self.load(RESULT) == ENVELOPE and self.load(QUEUE+16) == 1,
                      "diagnostic drained")
        for delta in (1, 4000, 15000, 180000):
            self.now += delta
            self.tick()
            self.inject(0x80000a97)
            v.require(self.load(CURRENT) == IDLE and not self.load(TIMERS)
                      and not self.load(self.row) and self.load(DONE+8) == 1
                      and self.load(OBJECT+16) == 0x4000a and not self.load(MUTEX+8)
                      and self.load(FLAG) == 1 and not self.load(PANIC)
                      and not self.callbacks and not self.returns
                      and self.releases == [PACKET] and self.receipts == [(4, None)]
                      and all(self.cpu.mem_read(t+73, 1) == bytes([2]) for t in (SENDER, POSTER)),
                      "no independent setup recovery")


class Full(Review):
    full = True


class Repeat(Review):
    first = False


if __name__ == "__main__":
    run("v78", exercise, [Review, Full, Repeat],
        "8 first reports, 4 repeated reports, 4 queue releases and 48 recovery observations")
