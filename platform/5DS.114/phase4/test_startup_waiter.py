# SPDX-License-Identifier: GPL-2.0-or-later
"""V61. Resume the second take with a completion or a real kernel timeout."""
from gc import collect
from pathlib import Path
import sys

from unicorn.arm_const import UC_ARM_REG_LR

from test_startup_queued_report import Watch
from test_startup_workers import (BASE, BLOCK, COUNT, CURRENT, EVENT, FILE_THREAD, FIXED,
                                  HEAD, IDLE, PORT, REGS, SAMPLE, SEM, SWITCH, TWO, Workers,
                                  bundle, run_pair, stock, v, verify_v33)

TAKEN, LOG = 0xfe3dd97a, 0xfe3f4530
FORMAT = (0xfe46ebce, 0xfe465410)


class Waiter(Watch, Workers):
    following = False

    def step(self, cpu, pc, size, data):
        if self.following and self.load(CURRENT) == TWO:
            if pc == TAKEN:
                self.results.append((self.now, cpu.reg_read(REGS[0])))
            if pc in (*FORMAT, LOG):
                self.errors.append(pc)
        super().step(cpu, pc, size, data)

    def run_until_wait(self, task, entry):
        cpu = self.cpu
        v.require(self.load(CURRENT) == task and self.execute_slice(entry) == SWITCH, "wait transition")
        self.task_contexts[task] = (cpu.context_save(), cpu.reg_read(UC_ARM_REG_LR))

    def expire(self, due):
        head = self.load(HEAD)
        v.require(head and due == 1000*self.load(head+12)+self.load(head+16)//1000000 > self.now,
                  "kernel deadline")
        self.now = due
        self.inject(0x80001bbf, due//1000, due%1000*1000000)
        self.inject(0x80000a97)

    def run_file(self, ms):
        # Resume at the actual first take. The initial direct read (46/47)
        # sees the unchanged zero register and schedules its own 10 ms delay.
        self.run_until_wait(FILE_THREAD, TAKEN | 1)
        if ms > 45:
            v.require(self.load(HEAD) == FILE_THREAD+40 and self.next_irq is None
                      and not self.load(PORT+52), "delay after empty read")
            self.expire(self.now+10)
            self.run_until_wait(FILE_THREAD, self.start_task(FILE_THREAD))
        v.require(self.load(CURRENT) == IDLE and self.load(SEM) == TWO and self.load(SEM+4) == FILE_THREAD
                  and self.load(TWO+4) == FILE_THREAD and self.load(HEAD) == TWO+40
                  and self.calls[-1] == (self.now, FILE_THREAD, 0xb000001, self.load(BASE+4))
                  and self.next_irq == self.now+ms, "direct read behind sampling")

    def check_result(self):
        super().check_result()
        self.following = True
        self.results, self.errors = [], []
        ms = self.sample_ms
        started = self.calls[-1][0]
        # V60 consumed this first deadline and stopped at FileMgr's take.
        self.joint = self.next_irq = None
        self.code = [(a, b) for a, b in self.code if not any(a <= p < b for p in FORMAT)]
        for pc in FORMAT:
            self.supplied[pc] = ((), 0)
        running = self.wait_mode == "resume"
        timeout = self.wait_mode == "expiry"
        if running:
            self.run_file(ms)
        if timeout:
            self.expire(started+1000)
        else:
            v.require(self.now < started+ms and (not running or started+ms < self.next_irq),
                      "second reply interval")
            self.now = started+ms
            self.store(PORT+16, 1)
            self.interrupt(270)
            self.inject(0x80000a97)
        pending = FILE_THREAD if running else 0
        v.require(self.load(SEM) == self.load(SEM+4) == pending, "remaining controller list")
        self.run_until_wait(TWO, self.start_task(TWO))
        v.require(self.results == [(self.now, 9 if timeout else 0)]
                  and self.errors == ([*FORMAT, LOG] if timeout else [])
                  and not self.load(BASE+16) and not self.load(PORT+20), "controller result")
        v.require(self.load(SEM+24) == TWO and self.load(BLOCK) == SAMPLE and self.load(BLOCK+4) == 292
                  and not self.samples and self.load(CURRENT) == (IDLE if running else FILE_THREAD),
                  "block after controller")
        # One supplied block interrupt, with the original sample data.
        # Keep the direct-read deadline if FileMgr issued another start.
        self.now += 1
        self.interrupt(222)
        self.inject(0x80000a97)
        self.run_until_wait(TWO, self.start_task(TWO))
        v.require(self.samples == 1 and self.load(COUNT) == 1 and self.load(EVENT+32) == 32
                  and self.calls[-1] == (self.now, TWO, 0x7000101, self.load(BASE+4))
                  and self.load(SEM+4) == TWO and not self.load(SEM+24), "sampling continued")
        if running:
            v.require(self.load(SEM) == FILE_THREAD and self.load(FILE_THREAD+4) == TWO
                      and self.load(HEAD) == FILE_THREAD+40 and self.load(CURRENT) == IDLE
                      and self.joint == self.next_irq == self.calls[-2][0]+ms, "repeated joint wait")
        else:
            v.require(self.load(SEM) == TWO and self.load(HEAD) == TWO+40 and self.joint is None
                      and self.load(CURRENT) == FILE_THREAD and self.next_irq == self.now+ms,
                      "single waiter again")
        self.check_original()


def main(out, rom):
    data = bundle(out, rom, verify_v33)
    packets = stock(data[0])
    runs = 0
    for mode in ("reply", "expiry", "resume"):
        class Probe(Waiter):
            wait_mode = mode

        for name, times in FIXED.items():
            for r in run_pair(Probe, data, packets, name, times):
                runs += 1
            print("PASS:", mode, name, "2 starts, sampling take", r.results, "next start", r.now)
            del r
            collect()
    v.require(runs == 24, "waiter coverage")
    print("PASS: 24 starts, 16 additional replies, 8 expirations and 8 repeated joint waits")
    print("LIMIT: FileMgr held in reply and expiry controls. No transfer attribution or hardware timing.")


if __name__ == "__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))
