# SPDX-License-Identifier: GPL-2.0-or-later
"""V90. Apply the setup sleep trace to a pending USB caller and test wake delivery."""
from pathlib import Path
import sys

from unicorn.arm_const import UC_ARM_REG_CPSR, UC_ARM_REG_SP

from test_startup_signal_callers import PREPARE, REGS, SLEEP, WORK
from test_startup_usb_channel_schedule import (CURRENT, DONE, IDLE, MUTEX, NEXT, OBJECT,
                                               POSTER, SENDER, STOP, SWITCH, TIMERS, TWO, WORK_SP)
from test_startup_usb_dispatch import DRIVER
from test_startup_usb_nested_deadline import Deadline
from test_startup_usb_recovery_handoff import WAKE
from test_startup_usb_setup_deadline import exercise, trace
from test_usb_replay import bundle, run, v, verify_v33


class OneWait(Deadline):
    setup_delays = ()

    def step(self, cpu, pc, size, data):
        if self.linking and pc == 0xfe49ce08:
            # V89 followed the rejected reply. Carry that result over the
            # work-service boundary before the actual status check.
            cpu.reg_write(REGS[0], 1)
            self.store(DRIVER+28, 1)
        super().step(cpu, pc, size, data)

    def apply_sleeps(self, requests):
        saved = self.cpu.context_save()
        blocked = self.load(CURRENT+4)
        for ms in requests:
            self.now += ms
            self.tick()
            late = self.now >= self.due
            v.require(self.load(TIMERS) == (0 if late else SENDER+40)
                      and self.load(DONE) == (0 if late else SENDER)
                      and self.load(self.row) == (SENDER if late else 0)
                      and self.load(CURRENT) == IDLE and not self.callbacks, "timer at sleep")
            if self.now == self.due:
                self.crossings += 1
        self.store(CURRENT+4, blocked)
        self.cpu.context_restore(saved)

    def run_driver(self):
        # Apply only the sleep durations collected from V89. As in V77,
        # the sender is dispatched after the driver's completion.
        self.crossings = 0
        self.cpu.reg_write(UC_ARM_REG_CPSR, 0x73)
        self.cpu.reg_write(UC_ARM_REG_SP, WORK_SP)
        self.slice(0xfe49d34b, PREPARE)
        self.apply_sleeps(self.setup_delays[:1])
        self.slice(PREPARE+1, WORK)
        self.apply_sleeps(self.setup_delays[1:-1])
        self.slice(WORK+1, SLEEP)
        self.apply_sleeps(self.setup_delays[-1:])
        self.slice(SLEEP, NEXT)
        v.require(self.now == self.due+(5040 if self.tokens_left else -4960)
                  and self.crossings == self.tokens_left and self.load(self.row) == SENDER
                  and self.load(DRIVER+28) == 2 and self.load(DRIVER) == 1
                  and self.load(DONE+8) == self.tokens_left and next(self.inputs, None) is None,
                  "completion after setup delays")
        self.store(CURRENT+4, 0)
        self.inject(0x80000a97)
        v.require(self.load(CURRENT) == TWO, "DMA selected")
        self.slice(self.start_task(TWO), SWITCH)
        self.save_worker()
        v.require(self.load(CURRENT) == SENDER, "caller selected")


class TwoWaits(OneWait):
    tokens_left = 1
    checks = 0

    def check_suspension(self):
        super().check_suspension()
        self.checks += 1
        if self.checks == 1:
            return
        # A task wake and a resume are different kernel operations.
        self.code.append((0x800018c6, 0x80001900))
        for task in (SENDER, POSTER):
            v.require(self.cpu.mem_read(task+73, 1) == bytes([2])
                      and self.cpu.mem_read(task+76, 1) == bytes([0]), "suspended")
            v.require(self.inject(WAKE, task) == STOP, "wake call")
        for delta in (1, 15000, 180000):
            self.now += delta
            self.tick()
            self.inject(0x80000a97)
            super().check_suspension()
            v.require(not self.load(MUTEX+8) and self.load(OBJECT+16) == 0x4000a
                      and all(self.cpu.mem_read(t+73, 1) == bytes([2])
                              and self.cpu.mem_read(t+76, 1) == bytes([1])
                              for t in (SENDER, POSTER)), "wake credit without resumption")

    def release_sender(self):
        super().release_sender()
        v.require(self.checks == 2, "before and after channel posts")


if __name__ == "__main__":
    image = bundle(Path(sys.argv[1]), Path(sys.argv[2]), verify_v33)[0]
    OneWait.setup_delays = trace(image, False)
    TwoWaits.setup_delays = trace(image, True)
    run("v90", exercise, [OneWait, TwoWaits],
        "4 direct returns and 4 suspensions with pending wake credits before explicit resume")
