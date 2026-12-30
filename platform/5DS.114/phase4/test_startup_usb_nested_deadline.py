# SPDX-License-Identifier: GPL-2.0-or-later
"""V77. Advance the pending setup timer at individual USB access boundaries."""
from unicorn.arm_const import UC_ARM_REG_CPSR, UC_ARM_REG_LR, UC_ARM_REG_SP

from test_services import Replay
from test_startup_usb_bus_worker import sample
from test_startup_usb_channel_schedule import (CURRENT, DONE, DRAIN, IDLE, MUTEX, NEXT, REGS,
                                               RESUME, SENDER, STOP, SWITCH, TIMERS, TWO,
                                               WORK_SP, Waiting, v)
from test_startup_usb_status import ACCESS, PIN
from test_usb_replay import run


def exercise(r):
    # Control with no status retry. The nominal controller interval is
    # below one second even at the slowest point in this sweep.
    trace = sample(r, (2,))
    v.require(len(trace) == 12 and len(trace)*999 == 11988, "single pass bound")


class Deadline(Waiting):
    words = (0x10001, 2)
    misses = 0
    service_ms = 624
    expected_ms = 14976
    give_first = False
    after_suspend = False
    tokens_left = 0

    def run_driver(self):
        cpu = self.cpu
        # Run the queued bus in an isolated address space. Replay its results
        # in order, checking the actual operation and arguments on every call.
        bus = Replay(bytes(cpu.mem_read(0xfe000000, 0x2000000)))
        trace = sample(bus, self.words, self.misses)
        calls = [(PIN, (0xd20b0028,), 1)]
        calls.extend((ACCESS, (op, index, value), result) for op, index, value, result in trace)
        self.inputs = iter(calls)
        cpu.reg_write(UC_ARM_REG_CPSR, 0x73)
        cpu.reg_write(UC_ARM_REG_SP, WORK_SP)
        start, origin = 0xfe49d34b, self.now
        for i in range(len(trace)):
            self.slice(start, ACCESS)
            saved = cpu.context_save()
            blocked = self.load(CURRENT+4)
            self.now += self.service_ms
            if not (self.give_first and i+1 == len(trace)):
                self.tick()
            expired = self.now >= self.due and not self.give_first
            v.require(self.load(TIMERS) == (0 if expired else SENDER+40)
                      and self.load(self.row) == (SENDER if expired else 0)
                      and self.load(DONE) == (0 if expired else SENDER)
                      and self.load(CURRENT) == IDLE and not self.callbacks, "timer at access")
            self.store(CURRENT+4, blocked)
            cpu.context_restore(saved)
            target = cpu.reg_read(UC_ARM_REG_LR)
            self.slice(ACCESS+1, target & ~1)
            start = target
        self.slice(start, NEXT)
        if self.give_first:
            v.require(self.now == self.due, "same time")
            self.tick()
        v.require(self.now-origin == self.expected_ms and next(self.inputs, None) is None
                  and self.load(TIMERS) == (SENDER+40 if self.now < self.due else 0)
                  and self.load(self.row) == SENDER
                  and self.load(DONE+8) == self.tokens_left, "completion at deadline")
        self.store(CURRENT+4, 0)
        self.inject(0x80000a97)
        v.require(self.load(CURRENT) == TWO, "DMA selected")
        self.slice(self.start_task(TWO), SWITCH)
        self.save_worker()
        v.require(self.load(CURRENT) == SENDER, "setup caller selected")

    def release_sender(self):
        self.run_driver()
        if self.tokens_left:
            self.suspend()
            self.check_suspension()
            self.channel_pair()
            self.check_suspension()
            v.require(not self.load(MUTEX+8), "manager still locked")
            # Positive control only, after all observations of suspension.
            self.store(CURRENT+4, 1)
            v.require(self.inject(RESUME, 10) == STOP and not self.cpu.reg_read(REGS[0]), "resume")
            self.store(CURRENT+4, 0)
            self.inject(0x80000a97)
            v.require(self.load(CURRENT) == SENDER, "resumed sender")
            self.slice(self.start_task(SENDER), DRAIN)
            v.require(self.returns == [0x800009ec, 0xfe0ef036, 0xfe49d930], "resume path")
        else:
            self.slice(self.start_task(SENDER), DRAIN)
            v.require(self.results == [(0xfe49d91e, 0, 0)] and not self.path, "direct return")
            if self.now < self.due:
                self.now = self.due
                self.tick()
                v.require(not self.load(TIMERS) and not self.load(DONE+8), "retired timer")
            self.channel_pair()


class Single(Deadline):
    words = (2,)
    service_ms, expected_ms = 999, 11988


class GiveFirst(Deadline):
    service_ms, expected_ms = 625, 15000
    give_first = True


class TimerFirst(Deadline):
    service_ms, expected_ms = 625, 15000
    tokens_left = 1


class Later(TimerFirst):
    service_ms, expected_ms = 626, 15024


class Polling(TimerFirst):
    words, misses = (2,), 146
    service_ms, expected_ms = 50, 15200


if __name__ == "__main__":
    run("v77", exercise, [Single, Deadline, GiveFirst, TimerFirst, Later, Polling],
        "24 timed setups, 12 direct returns and 12 suspensions with explicit resume controls")
