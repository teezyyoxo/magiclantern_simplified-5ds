# SPDX-License-Identifier: GPL-2.0-or-later
"""V91. Run the caller on the expiry tick while setup is still in WORK."""
from unicorn.arm_const import UC_ARM_REG_CPSR, UC_ARM_REG_SP

from test_startup_signal_callers import HELD, PREPARE, REGS, SLEEP, WORK
from test_startup_usb_channel_schedule import (CURRENT, DONE, DRAIN, IDLE, MUTEX, NEXT, OBJECT,
                                               RESUME, SENDER, STOP, SWITCH, TIMERS, TWO, WORK_SP)
from test_startup_usb_dispatch import DRIVER
from test_startup_usb_setup_chain import exercise
from test_startup_usb_setup_recovery import OneWait
from test_usb_replay import run, v


class Immediate(OneWait):
    tokens_left = 1
    after_suspend = True

    def expire_sender(self):
        # Fixed V89/V90 trace. Preparation, 500 header sleeps, then
        # 249 receive sleeps. USB work is paused at its service boundary.
        self.crossings = 0
        cpu = self.cpu
        cpu.reg_write(UC_ARM_REG_CPSR, 0x73)
        cpu.reg_write(UC_ARM_REG_SP, WORK_SP)
        self.slice(0xfe49d34b, PREPARE)
        self.apply_sleeps((20,))
        self.slice(PREPARE+1, WORK)
        self.apply_sleeps((20,)*749)
        v.require(self.now == self.due and self.crossings == 1 and self.load(HELD)
                  and self.load(DRIVER+28) == 7 and not self.load(DONE+8)
                  and not self.load(MUTEX+8), "expiry inside work")
        self.usb_paused = cpu.context_save(), self.load(CURRENT+4)
        self.store(CURRENT+4, 0)
        self.suspend()
        v.require(not self.load(TIMERS) and not self.returns and not self.callbacks
                  and self.load(HELD) and self.frees == [24], "caller stopped during work")

    def finish_work(self):
        for _ in range(251):
            self.now += 20
            self.tick()
            v.require(not self.load(self.row) and not self.load(DONE+8)
                      and not self.load(TIMERS), "remaining channel waits")
        context, blocked = self.usb_paused
        self.cpu.context_restore(context)
        self.store(CURRENT+4, blocked)
        self.slice(WORK+1, SLEEP)
        returning = self.cpu.context_save()
        blocked = self.load(CURRENT+4)
        self.now += 20
        self.tick()
        self.store(CURRENT+4, blocked)
        self.cpu.context_restore(returning)
        self.slice(SLEEP, NEXT)
        v.require(self.now == self.due+5040 and not self.load(HELD)
                  and self.load(DRIVER+28) == 2 and self.load(DONE+8) == 1
                  and next(self.inputs, None) is None, "late signal")
        self.driver = self.cpu.context_save()
        self.store(CURRENT+4, 0)
        self.inject(0x80000a97)
        v.require(self.load(CURRENT) == TWO, "DMA selected")
        self.slice(self.start_task(TWO), SWITCH)
        self.save_worker()
        v.require(self.load(CURRENT) == IDLE, "DMA returned")

    def observe_late(self):
        self.check_suspension()
        self.channel_pair()
        for delta in (1000, 15000, 180000):
            self.now += delta
            self.tick()
            self.inject(0x80000a97)
            self.check_suspension()
            v.require(not self.load(MUTEX+8) and self.load(OBJECT+16) == 0x4000a,
                      "queued channel notifications")

    def resume_control(self):
        # Positive control only, after all independent observations.
        self.store(CURRENT+4, 1)
        v.require(self.inject(RESUME, 10) == STOP and not self.cpu.reg_read(REGS[0]), "resume")
        self.store(CURRENT+4, 0)
        self.inject(0x80000a97)
        v.require(self.load(CURRENT) == SENDER, "caller scheduled")
        self.slice(self.start_task(SENDER), DRAIN)
        v.require(self.returns == [0x800009ec, 0xfe0ef036, 0xfe49d930], "continuation")

    def release_sender(self):
        self.expire_sender()
        self.finish_work()
        self.observe_late()
        self.resume_control()


if __name__ == "__main__":
    run("v91", exercise, [Immediate], "4 immediate reports before the late setup signal")
