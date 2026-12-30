# SPDX-License-Identifier: GPL-2.0-or-later
"""V66. Follow the registered USB diagnostic and an explicit resume to cleanup."""
from gc import collect
from pathlib import Path
import sys

from unicorn.arm_const import UC_ARM_REG_CPSR, UC_ARM_REG_LR, UC_ARM_REG_SP

from test_startup_report import HANDLER
from test_startup_resume_control import CONTROL, RESUME
from test_startup_usb_exchange import ARM_TIMER, CANCEL, SEND_RETURN, SIGNAL, WATCH
from test_startup_usb_pending import (CASES, COUNT, CURRENT, DONE, DRIVER, FLAG, HEAD, IDLE, LOCK,
                                      MODE, MSG, NEXT, Pending, QUEUE, REGS, RING, STOP, SWITCH,
                                      TIMER, TOP, TWO, WORK_SP, bundle, run_pair, services, stock,
                                      v, verify_v33)
from test_startup_worker_events import CLEAR, WAIT, WAKE
from test_startup_workers import POSTER

SENDER = TWO+84
REPORT, SUSPEND = 0xfe54d084, 0xfe3f4200


class Late(Pending):
    def step(self, cpu, pc, size, data):
        if not self.linking:
            return super().step(cpu, pc, size, data)
        if pc == SIGNAL and cpu.reg_read(REGS[0]) == self.done:
            self.signals.append((self.load(DONE+8), self.load(MODE)))
        if self.reporting:
            if pc in (REPORT, 0xfe0eef6a, 0xfe0eef80, 0xfe465ce2, 0xfe0ef026, SUSPEND):
                self.path.append((pc, self.load(CURRENT), self.load(0x4548)))
            if pc == SUSPEND:
                v.require(cpu.reg_read(REGS[0]) == 10, "sender handle")
        if pc in (0xfe0ef036, 0xfe49d930, 0x800009ec):
            self.returns.append(pc)
        super().step(cpu, pc, size, data)

    def pair(self, mode):
        if mode != 1:
            return
        self.actions, self.other, self.posts16, self.worker = [], [], [], []
        self.logs, self.steps, self.frees, self.callbacks, self.results = [], [], [], [], []
        self.path, self.returns, self.signals = [], [], []
        self.inputs = iter(services((2,)))
        self.linking = True
        self.setup_driver()
        self.code.extend([*HANDLER, *CONTROL, (0x80001976, 0x8000197a)])
        self.before = self.load(COUNT)
        self.begin_wait()
        if not self.after_suspend:
            self.complete()
        self.suspend()
        if self.after_suspend:
            self.complete()
        self.check_suspension()
        self.resume()
        self.close()
        self.check_end()
        self.linking = False

    def begin_wait(self):
        cpu = self.cpu
        # V65's sender now occupies the next spare task record so that
        # native suspend and resume can resolve its handle in the task table.
        v.require(self.load(0x46b0) == 4 and self.load(0x467c)+4*84 == SENDER
                  and not any(cpu.mem_read(SENDER, 84)), "fifth record")
        self.store(0x46b0, 5)
        self.store(SENDER+64, 5)
        self.store(CURRENT, SENDER)
        self.row = self.set_ready(SENDER, 24)
        cpu.mem_write(SENDER+60, bytes((128, 1)))
        cpu.reg_write(UC_ARM_REG_CPSR, 0x73)
        cpu.reg_write(UC_ARM_REG_SP, TOP)
        cpu.reg_write(UC_ARM_REG_LR, STOP | 1)
        self.store(MODE, 0)
        self.slice(0xfe2db0a7, SWITCH)
        due = self.load(SENDER+52)*1000 + self.load(SENDER+56)//1000000
        v.require(due == self.now+15000 and self.load(HEAD) == SENDER+40 and not self.load(self.row)
                  and self.load(DONE) == self.load(DONE+4) == SENDER and self.load(DONE+8) == 0xffffffff
                  and self.load(RING) == MSG and self.load(MSG) == 24, "waiting for 24")
        self.task_contexts[SENDER] = cpu.context_save(), cpu.reg_read(UC_ARM_REG_LR)
        self.now = due
        self.tick()
        v.require(self.load(self.row) == SENDER and not self.load(HEAD)
                  and not self.load(DONE) and not self.load(DONE+8), "wait expired")

    def complete(self):
        cpu = self.cpu
        cpu.reg_write(UC_ARM_REG_CPSR, 0x73)
        cpu.reg_write(UC_ARM_REG_SP, WORK_SP)
        self.slice(0xfe49d34b, NEXT)
        self.driver = cpu.context_save()
        self.store(CURRENT+4, 0)
        self.inject(0x80000a97)
        v.require(self.load(CURRENT) == TWO, "DMA turn")
        self.slice(self.start_task(TWO), SWITCH)
        self.save_worker()
        v.require(self.load(CURRENT) == (IDLE if self.after_suspend else SENDER)
                  and self.load(DONE+8) == 1 and self.load(LOCK+8) == 1, "late completion")

    def suspend(self):
        if self.after_suspend:
            self.inject(0x80000a97)
        v.require(self.load(CURRENT) == SENDER and self.load(0x5c78) == 0xfe0eef6b
                  and self.load(0x4548) == 1, "registered repeat report")
        self.slice(self.start_task(SENDER), REPORT)
        cpu = self.cpu
        v.require(cpu.reg_read(REGS[2]) == 0x20c and cpu.reg_read(UC_ARM_REG_LR) == 0xfe49d931,
                  "timeout diagnostic")
        self.reporting = True
        self.slice(REPORT | 1, SWITCH)
        self.reporting = False
        self.task_contexts[SENDER] = cpu.context_save(), cpu.reg_read(UC_ARM_REG_LR)
        pending = int(not self.after_suspend)
        v.require(self.results == [(0xfe49d91e, 9, pending)] and self.load(DONE+8) == pending
                  and self.load(CURRENT) == IDLE and not self.load(self.row), "time of suspension")

    def check_suspension(self):
        v.require(self.path == [(pc, SENDER, 1) for pc in (REPORT, 0xfe0eef6a, 0xfe0ef026, SUSPEND)]
                  and self.cpu.mem_read(SENDER+73, 1) == b"\x02" and not self.returns
                  and not self.load(self.row) and not self.load(HEAD) and self.load(CURRENT) == IDLE,
                  "suspended sender")
        v.require(not self.callbacks and self.frees == [24] and not self.load(MODE)
                  and self.load(DRIVER+28) == 2 and self.load(FLAG) == 1 and self.load(DONE+8) == 1
                  and self.worker == [WAKE, CLEAR, WAIT] and self.load(COUNT) == self.before,
                  "no automatic consumption")

    def resume(self):
        # Explicit comparison only. No source of this resume is assumed.
        self.store(CURRENT+4, 1)
        v.require(self.inject(RESUME, 10) == STOP and not self.cpu.reg_read(REGS[0]), "resume")
        self.store(CURRENT+4, 0)
        self.inject(0x80000a97)
        v.require(self.load(CURRENT) == SENDER, "dispatch sender")
        self.slice(self.start_task(SENDER), STOP)
        v.require(self.returns == [0x800009ec, 0xfe0ef036, 0xfe49d930] and self.load(MODE) == 2
                  and self.load(WATCH) == 59 and self.callbacks == [(ARM_TIMER, 2)]
                  and self.load(DONE+8) == 1 and self.load(LOCK+8) == 1, "resumed sender")

    def turn(self):
        cpu = self.cpu
        saved = cpu.context_save()
        cpu.context_restore(self.driver)
        self.slice(NEXT | 1, 0xfe49d358)
        self.slice(0xfe49d359, NEXT)
        cpu.context_restore(saved)

    def close(self):
        self.enter(0xfe2db1e9, 1)
        v.require(self.load(MSG) == 25 and self.load(RING+4) == MSG
                  and self.load(QUEUE+16) == 0x1000a and self.load(DONE+8) == 1, "waiting cleanup")
        if self.worker_first:
            self.turn()
        v.require(self.load(DONE+8) == 1, "one token before cleanup take")
        self.slice(SEND_RETURN | 1, STOP)
        v.require(self.frees == ([24, 25] if self.worker_first else [24])
                  and self.load(QUEUE+16) >> 16 == int(not self.worker_first)
                  and not self.load(DONE+8) and not self.load(MODE), "cleanup return")
        if not self.worker_first:
            self.turn()

    def check_end(self):
        v.require(self.signals == [(int(self.worker_first), 2 if self.worker_first else 0)]
                  and self.load(DONE+8) == int(not self.worker_first) and not self.load(DONE)
                  and self.results == [(0xfe49d91e, 9, int(not self.after_suspend)),
                                       (0xfe49dc70, 0, 0)], "completion order")
        v.require(self.callbacks == [(ARM_TIMER, 2), (CANCEL, 2)] and self.frees == [24, 25]
                  and self.load(LOCK+8) == 1 and self.load(QUEUE+16) == 10
                  and not any(self.load(p) for p in (MODE, DRIVER, DRIVER+56, FLAG, HEAD))
                  and self.load(COUNT) == self.before and self.load(TIMER) == 0xffffffff
                  and self.load(CURRENT) == SENDER and self.cpu.mem_read(POSTER+73, 1) == b"\x02",
                  "cleanup aftermath")


def main(out, rom):
    data = bundle(out, rom, verify_v33)
    packets = stock(data[0])
    runs = 0
    for after in (False, True):
        for early in (False, True):
            class Probe(Late):
                after_suspend, worker_first = after, early

            for name, times in CASES.items():
                for r in run_pair(Probe, data, packets, name, times):
                    runs += 1
                print("PASS:", name, "24 after suspension", after, "25 before take", early,
                      "completion left", r.load(DONE+8))
                del r
                collect()
    v.require(runs == 16, "late coverage")
    print("PASS: 16 starts, 16 suspensions, 16 explicit resumes and 8 pending completions after cleanup")
    print("LIMIT: controlled schedule and sender. No independent resume source supplied.")


if __name__ == "__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))
