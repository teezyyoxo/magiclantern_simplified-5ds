# SPDX-License-Identifier: GPL-2.0-or-later
"""V74. Run the Ceres completion into the live replay of the USB manager."""
from unicorn.arm_const import UC_ARM_REG_CPSR, UC_ARM_REG_LR, UC_ARM_REG_PC, UC_ARM_REG_SP

from test_startup_usb_channels import (CHANGE, COUNT, DATA, DEPTH, DRAIN, EXTRA, FIRST,
                                       LOCK, MODE, MSG, MUTEX, OBJECT, ON, PACKET, REGS,
                                       ROUTE, SECOND, SEND_RETURN, TASK, WORK, WORKER, Channels,
                                       services, v)
from test_startup_usb_exchange import ALLOC, STOP
from test_startup_usb_ceres_job import CLIENT, COMPLETE, HEAD, JOB, REGIONS, STATE
from test_startup_usb_record_owners import BASE, CLEAR, TABLE, record
from test_usb_replay import run
from test_startup_usb_property_delivery import exercise as packets
from test_startup_usb_ceres_job import exercise as jobs
from test_startup_usb_late import (ARM_TIMER, CONTROL, CURRENT, DONE, HANDLER, IDLE, Late, NEXT,
                                  POSTER, RESUME, SENDER, SWITCH, TWO, WATCH, WORK_SP)
from test_startup_usb_late import HEAD as TIMERS

PAIR = [(2, 1), (2, 0), (1, 1), (1, 0)]
AFTER_SLEEP = 0xfe418b3a


def exercise(r):
    packets(r)
    jobs(r)


class Backlog(Channels, Late):
    run_between = False
    after_suspend = True
    tokens_left = 0

    def step(self, cpu, pc, size, data):
        if self.managing:
            # Keep separate payloads for setup and all four channel packets.
            # Clearing the job scratch area is the only extra memory service.
            arg = cpu.reg_read(REGS[0])
            if pc == CLEAR and cpu.reg_read(REGS[1]) == 152:
                cpu.mem_write(arg, bytes(152))
                cpu.reg_write(UC_ARM_REG_PC, cpu.reg_read(UC_ARM_REG_LR))
                return
            if pc == ALLOC and arg == 24:
                v.require(self.n < 8, "payload capacity")
                cpu.reg_write(REGS[0], DATA+32*self.n)
                self.n += 1
                cpu.reg_write(UC_ARM_REG_PC, cpu.reg_read(UC_ARM_REG_LR))
                return
            if pc == 0xfe3f4510:
                v.require(arg == 16 and 1 <= self.n <= 8, "packet capacity")
                cpu.reg_write(REGS[0], PACKET+16*(self.n-1))
                cpu.reg_write(UC_ARM_REG_PC, cpu.reg_read(UC_ARM_REG_LR))
                return
        super().step(cpu, pc, size, data)

    def pair(self, mode):
        if mode != 1:
            return
        self.path, self.returns, self.signals = [], [], []
        self.init_manager()
        self.code.extend(EXTRA+REGIONS)
        self.receipts, self.close_calls = [], []
        self.slice(0xfe416f11, 0xfe416f16)
        self.inputs = iter(services((2,)))
        self.before = self.load(COUNT)
        self.publish(ROUTE, 1, [(4, 0)])
        self.slice(WORK | 1, CHANGE)
        self.slice(self.answer(ON), SEND_RETURN)
        v.require(not self.load(MUTEX+8) and self.load(DEPTH) == 1 and self.load(MSG) == 24,
                  "setup holds manager lock")
        self.manager_schedule()
        expected = [p for i in range(5) for p in (PACKET+16*i, DATA+32*i)]
        v.require(self.receipts == [(4, None), *PAIR] and self.releases == expected
                  and self.load(OBJECT+16) == 10 and self.commands == [ON] and self.waits == [0]
                  and self.sleeps == [1000] and self.frees == [24] and self.load(COUNT) == self.before
                  and self.callbacks == [(ARM_TIMER, 2)] and self.load(WATCH) == 59
                  and self.load(DONE+8) == self.tokens_left and self.load(LOCK+8) == 1
                  and self.cpu.mem_read(POSTER+73, 1) == b"\x02", "manager and driver outcome")
        self.linking = self.firing = self.active = self.managing = False
        self.checked = True

    def manager_schedule(self):
        self.dispatch(24, DRAIN)
        self.check_selection()
        self.channel_pair()
        self.drain_manager(2 if self.run_between else 4)

    def channel_pair(self):
        # One explicitly supplied linked job and a first-slot match. Give the
        # completion its own stack and retain the manager's CPU context.
        cpu = self.cpu
        original = cpu.context_save()
        for page in (BASE, 0x20000):
            if not any(lo <= page <= hi for lo, hi, _ in cpu.mem_regions()):
                cpu.mem_map(page, 4096)
        self.store(TABLE, record(0))
        self.store(record(0)+4, 16)
        self.store(CLIENT+12, 42)
        self.store(STATE, 46)
        for offset in (0, 4):
            self.store(HEAD+offset, JOB+4)
            self.store(JOB+4+offset, HEAD)
        self.store(JOB+12, 31)
        cpu.reg_write(UC_ARM_REG_CPSR, 0x73)
        cpu.reg_write(UC_ARM_REG_SP, BASE+4096)
        cpu.reg_write(UC_ARM_REG_LR, STOP | 1)
        cpu.reg_write(REGS[0], CLIENT)
        cpu.reg_write(REGS[1], JOB)
        self.slice(COMPLETE, AFTER_SLEEP)
        v.require(self.n == 3 and self.load(OBJECT+16) == 0x2000a and self.sleeps == [1000]
                  and self.load(HEAD) == self.load(HEAD+4) == HEAD, "first two messages")
        if self.run_between:
            saved = cpu.context_save()
            cpu.context_restore(original)
            self.drain_manager(2)
            original = cpu.context_save()
            cpu.context_restore(saved)
        self.now += 1000
        self.slice(AFTER_SLEEP | 1, STOP)
        cpu.context_restore(original)
        v.require(self.n == 5 and self.load(OBJECT+16) >> 16 == (2 if self.run_between else 4),
                  "second pair posted")

    def drain_manager(self, count):
        for i in range(count):
            index = len(self.receipts)-1
            self.slice(DRAIN | 1, WORK)
            self.slice(WORK | 1, DRAIN)
            self.check_turn(index, count-i-1)

    def check_turn(self, index, remaining):
        v.require(self.receipts[-1] == PAIR[index] and self.load(MODE) == self.load(FIRST) == 2
                  and self.load(SECOND) == int(index >= 2) and self.load(DEPTH) == (1, 2, 2, 1)[index]
                  and self.load(MUTEX+8) == 1 and self.load(OBJECT+16) >> 16 == remaining,
                  "channel transition")


class Between(Backlog):
    run_between = True


class Waiting(Backlog):
    def manager_schedule(self):
        # Bind the setup caller to V66's spare task record at the send return.
        cpu = self.cpu
        self.code.extend([*HANDLER, *CONTROL, (0x80001976, 0x8000197a)])
        v.require(self.load(0x46b0) == 4 and self.load(0x467c)+4*84 == SENDER
                  and not any(cpu.mem_read(SENDER, 84)), "sender slot")
        self.store(0x46b0, 5)
        self.store(SENDER+64, 5)
        self.store(CURRENT, SENDER)
        self.row = self.set_ready(SENDER, 24)
        cpu.mem_write(SENDER+60, bytes((128, 1)))
        self.slice(SEND_RETURN | 1, SWITCH)
        self.task_contexts[SENDER] = cpu.context_save(), cpu.reg_read(UC_ARM_REG_LR)
        self.due = self.load(SENDER+52)*1000 + self.load(SENDER+56)//1000000
        v.require(self.due == self.now+15000 and self.load(CURRENT) == IDLE
                  and self.load(TIMERS) == SENDER+40 and self.load(DONE) == SENDER
                  and self.load(DONE+8) == 0xffffffff and not self.load(MUTEX+8), "live wait")
        self.release_sender()
        v.require(self.load(CURRENT) == SENDER and self.load(MUTEX+8) == 1
                  and self.load(DONE+8) == self.tokens_left and self.load(OBJECT+16) == 0x4000a
                  and self.load(MODE) == 2 and self.releases == [PACKET, DATA], "setup returned")
        self.drain_manager(4)

    def release_sender(self):
        self.now = self.due-1001
        self.channel_pair()
        self.tick()
        v.require(self.now == self.due-1 and self.load(TIMERS) == SENDER+40
                  and self.load(DONE) == SENDER and self.load(CURRENT) == IDLE
                  and not self.load(MUTEX+8) and not self.callbacks, "still waiting after posts")
        cpu = self.cpu
        cpu.reg_write(UC_ARM_REG_CPSR, 0x73)
        cpu.reg_write(UC_ARM_REG_SP, WORK_SP)
        self.slice(0xfe49d34b, NEXT)
        self.store(CURRENT+4, 0)
        self.inject(0x80000a97)
        v.require(self.load(CURRENT) == TWO, "DMA selected")
        self.slice(self.start_task(TWO), SWITCH)
        self.save_worker()
        self.slice(self.start_task(SENDER), DRAIN)
        v.require(self.results == [(0xfe49d91e, 0, 0)] and not self.load(TIMERS),
                  "completion before deadline")


class Suspended(Waiting):
    tokens_left = 1

    def release_sender(self):
        self.now = self.due
        self.tick()
        self.suspend()
        self.complete()
        self.check_suspension()
        self.channel_pair()
        for elapsed in (1000, 15000, 180000):
            self.now = self.due+elapsed
            self.tick()
            self.inject(0x80000a97)
            self.check_suspension()
            v.require(not self.load(MUTEX+8) and self.load(OBJECT+16) == 0x4000a
                      and self.receipts == [(4, None)] and self.releases == [PACKET],
                      "channel messages pending during suspension")
        # Explicit positive control only. The manager resumes inside setup.
        self.store(CURRENT+4, 1)
        v.require(self.inject(RESUME, 10) == STOP and not self.cpu.reg_read(REGS[0]), "resume")
        self.store(CURRENT+4, 0)
        self.inject(0x80000a97)
        v.require(self.load(CURRENT) == SENDER, "sender selected")
        self.slice(self.start_task(SENDER), DRAIN)
        v.require(self.returns == [0x800009ec, 0xfe0ef036, 0xfe49d930], "resume continuation")


if __name__ == "__main__":
    run("v74", exercise, [Backlog, Between, Waiting, Suspended],
        "16 manager setups, 64 channel messages, 4 normal wait returns and 4 explicit resumes")
