# SPDX-License-Identifier: GPL-2.0-or-later
"""V82. Schedule the diagnostic worker while the USB setup caller is parked."""
from collections import deque

from unicorn.arm_const import UC_ARM_REG_CPSR, UC_ARM_REG_LR, UC_ARM_REG_SP

from test_services import REGS, Replay, STACK
from test_startup_clocked import TIMER
from test_startup_diagnostic_dispatch import CODE, FSM, RING, SLEEP
from test_startup_queue import RECV, RUN, words
from test_startup_usb_diagnostic_sleep import (POST_SLEEP, RECEIVE, exercise, finish,
                                                outputs, populate)
from test_startup_usb_recovery_review import (CURRENT, DONE, ENVELOPE, IDLE, MUTEX, OBJECT,
                                              POSTER, QUEUE, RESULT, ROOT, SENDER, STOP,
                                              SWITCH, TASK, TIMERS, Review)
from test_usb_replay import run, v

LOGGER = SENDER+84
PRIORITY = 12
WAKE = 0x800018c7


class Timed(Review):
    prior_wake = False
    wake_at_49 = False
    sending_output = False

    def step(self, cpu, pc, size, data):
        if self.sending_output and self.pending and pc == self.pending[0][0]:
            original = self.code
            try:
                self.code = []
                return Replay.step(self, cpu, pc, size, data)
            finally:
                self.code = original
        super().step(cpu, pc, size, data)

    def check_suspension(self):
        self.recovery_checks += 1
        if self.recovery_checks == 1:
            self.run_logger()
        else:
            for delta in (1000, 15000, 180000):
                self.now += delta
                self.tick()
                self.inject(0x80000a97)
                self.parked_usb()
                v.require(self.load(OBJECT+16) == 0x4000a and self.receipts == [(4, None)],
                          "four deferred messages")

    def parked_usb(self):
        v.require(not self.load(TIMERS) and self.load(CURRENT) == IDLE
                  and self.load(QUEUE) == LOGGER and self.load(QUEUE+16) == 1
                  and not self.load(self.row) and not self.load(MUTEX+8)
                  and self.load(DONE+8) == 1 and not self.returns and not self.callbacks
                  and all(self.cpu.mem_read(t+73, 1) == bytes([2]) for t in (SENDER, POSTER)),
                  "logger blocked, setup still suspended")

    def select_logger(self):
        self.store(CURRENT+4, 0)
        self.inject(0x80000a97)
        v.require(self.load(CURRENT) == LOGGER, "diagnostic task selected")

    def run_logger(self):
        cpu = self.cpu
        self.code.extend([*TIMER, *CODE, *POST_SLEEP, (0x800018c6, 0x80001900)])
        # The V78 priority service and property post are still boundaries.
        # Use a dedicated task record at the requested priority for the
        # diagnostic receiver. Preserve the suspended sender and its stack.
        v.require(not any(cpu.mem_read(LOGGER, 84)) and not self.load(RUN+8*PRIORITY)
                  and self.load(CURRENT) == IDLE and not self.load(TIMERS), "logger slot")
        self.store(0x46b0, 6)
        self.store(LOGGER+64, 6)
        cpu.mem_write(LOGGER+60, bytes((128, 1)))
        row = self.set_ready(LOGGER, PRIORITY)
        self.store(CURRENT+12, row)
        self.store(TASK+8, 1)
        self.store(TASK+20, 0x39)
        self.store(ROOT+8, FSM)
        self.store(ROOT+16, RING)
        self.store(0xb06c, FSM)
        cpu.mem_write(FSM, words(self.load(0x35b4), 0, 0, 0x2357, 0x35c0, 18, 2, 0))
        self.select_logger()
        handle = self.load(TASK+16)
        v.require(self.inject(self.load(RECV+4), handle, RESULT, 0) == STOP
                  and self.load(RESULT) == ENVELOPE and self.load(QUEUE+16) == 1,
                  "actual diagnostic envelope")
        if self.prior_wake:
            v.require(self.inject(WAKE, LOGGER) == STOP and (self.load(LOGGER+76) & 255) == 1,
                      "one pending wake")

        def received(queue, dest, timeout):
            self.store(dest, self.load(RESULT))
            return 0

        cpu.reg_write(UC_ARM_REG_CPSR, 0x73)
        cpu.reg_write(UC_ARM_REG_SP, STACK)
        cpu.reg_write(REGS[0], TASK)
        self.sending_output = True
        self.pending = deque([(0x304c, (handle, None, 0), received), (0x1284, (ENVELOPE,), 0)])
        self.slice(0x24db, SLEEP)
        v.require(cpu.reg_read(REGS[0]) == 50, "sleep request")
        start = self.now
        if self.prior_wake:
            self.slice(SLEEP+1, 0x2ae6)
            v.require(self.now == start and not self.load(TIMERS)
                      and (self.load(LOGGER+76) & 255) == 0, "wake consumed")
        else:
            self.slice(SLEEP+1, SWITCH)
            sleeping = cpu.context_save()
            resume = cpu.reg_read(UC_ARM_REG_LR)
            due = self.load(LOGGER+52)*1000+self.load(LOGGER+56)//1000000
            v.require(self.load(CURRENT) == IDLE and due == start+50
                      and self.load(TIMERS) == LOGGER+40 and not self.load(row), "live sleep")
            self.now += 49
            self.tick()
            v.require(not self.load(row) and self.load(TIMERS) == LOGGER+40, "49 ms")
            if self.wake_at_49:
                self.store(CURRENT+4, 1)
                self.inject(WAKE, LOGGER)
                self.store(CURRENT+4, 0)
                v.require(self.load(row) == LOGGER, "supplied wake at 49 ms")
            else:
                self.now += 1
                self.tick()
                v.require(self.load(row) == LOGGER and not self.load(TIMERS), "50 ms")
            self.select_logger()
            cpu.context_restore(sleeping)
            self.slice(resume, 0x2ae6)
            v.require(not self.load(TIMERS) and self.now-start == (49 if self.wake_at_49 else 50),
                      "sleep returned and timer retired")
        populate(self, [[2, 7], [4, 8]], 9)
        expected = (2, 4, 7, 8)
        steps, seen = outputs(self, expected, 0)
        self.pending = deque(steps)
        self.slice(0x2ae7, RECEIVE)
        finish(self, 0, expected, seen)
        self.sending_output = False
        v.require(self.inject(self.load(RECV+4), handle, RESULT, 0) == SWITCH, "next receive")
        self.parked_usb()


class Credit(Timed):
    prior_wake = True


class Interrupted(Timed):
    wake_at_49 = True


if __name__ == "__main__":
    run("v82", exercise, [Timed, Credit, Interrupted],
        "4 expirations, 4 pending wakes, 4 early wakes and 12 returns without USB recovery")
