# SPDX-License-Identifier: GPL-2.0-or-later
"""V62. Continue the repeated controller wait with both callers runnable."""
from gc import collect
from pathlib import Path
import sys

from test_startup_waiter import (BASE, BLOCK, COUNT, CURRENT, EVENT, FILE_THREAD, FIXED, FORMAT,
                                 HEAD, IDLE, LOG, PORT, REGS, SAMPLE, SEM, TAKEN, TWO, Waiter,
                                 Watch, bundle, run_pair, stock, v, verify_v33)
from test_startup_workers import Diagnostic, SECOND


class NextWait(Waiter):
    wait_mode = "resume"
    observing_pair = False

    def check_original(self):
        # Keep the V61 write hook through the extra schedule.
        pass

    def step(self, cpu, pc, size, data):
        if self.observing_pair:
            if pc == TAKEN:
                self.takes.append((self.now, self.load(CURRENT), cpu.reg_read(REGS[0])))
            if pc == 0xfe3dde7c:
                self.reads.append(cpu.reg_read(REGS[0]))
        super().step(cpu, pc, size, data)

    def complete_take(self, at, value, task):
        if self.outcome == "expiry":
            self.expire(at)
        else:
            v.require(self.now < at, "completion order")
            self.now = at
            self.store(PORT+16, 1)
            self.store(PORT+52, value << 8)
            self.interrupt(270)
            self.inject(0x80000a97)
        self.run_until_wait(task, self.start_task(task))

    def follow_queue(self, start):
        for _ in range(300):
            self.advance_clock()
            task = self.load(CURRENT)
            v.require(task in (FILE_THREAD, TWO), "queued wake")
            try:
                self.run_until_wait(task, self.start_task(task))
            except Diagnostic:
                v.require(task == FILE_THREAD and self.now == start+5000 and
                          self.diagnostic == (0xfe54d084, 0xfe3de29d, 0x451, self.now)
                          and self.load(COUNT) == 2 and self.load(EVENT+32) == 36
                          and self.load(SECOND+16) == 32+(1 << 16)
                          and len(self.requests_seen) == 19 and self.samples ==
                          {43: 115, 44: 112, 46: 108, 47: 105}[self.sample_ms], "queued deadline")
                return
        raise AssertionError("missing deadline")

    def check_result(self):
        super().check_result()
        self.takes, self.reads = [], []
        self.observing_pair = True
        ready = self.outcome == "ready"
        timeout = self.outcome == "expiry"
        ms = self.sample_ms
        first = self.calls[-2][0]+(1000 if timeout else ms)
        second = self.now+(1000 if timeout else ms)
        v.require(self.joint == self.calls[-2][0]+ms and self.now < first < second,
                  "initial deadlines")
        self.joint = self.next_irq = None
        value = 17 if ready else 0
        if timeout:
            value = self.load(PORT+52) >> 8 & 65535
        self.complete_take(first, value, FILE_THREAD)
        v.require(self.reads == [value] and (not timeout or value == (0xb0b if ms < 45 else 0))
                  and self.load(SEM) == self.load(SEM+4) == TWO and self.load(CURRENT) == IDLE
                  and self.load(SECOND+16) == 32+(ready << 16), "direct read result")
        retry = not ready and first+10 < second
        if retry:
            self.expire(first+10)
            self.run_until_wait(FILE_THREAD, self.start_task(FILE_THREAD))
            v.require(self.calls[-1] == (first+10, FILE_THREAD, 0xb000001, self.load(BASE+4))
                      and self.load(SEM) == TWO and self.load(SEM+4) == FILE_THREAD
                      and self.load(HEAD) == TWO+40 and self.next_irq == first+10+ms, "read retry")
        self.complete_take(second, 0, TWO)
        rc = 9 if timeout else 0
        v.require(self.takes == [(first, FILE_THREAD, rc), (second, TWO, rc)]
                  and self.errors == ([*FORMAT, LOG] if timeout else [])
                  and self.load(BLOCK) == SAMPLE and self.load(SEM+24) == TWO
                  and self.load(SEM) == (FILE_THREAD if retry else 0), "both takes")
        self.now += 1
        self.interrupt(222)
        self.inject(0x80000a97)
        self.run_until_wait(TWO, self.start_task(TWO))
        v.require(self.samples == 2 and self.calls[-1] == (self.now, TWO, 0x7000101, self.load(BASE+4))
                  and self.load(SEM+4) == TWO and self.load(SEM) == (FILE_THREAD if retry else TWO)
                  and self.joint == (first+10+ms if retry else None)
                  and self.load(COUNT) == 1+ready and self.load(EVENT+32) == 32+4*ready
                  and self.load(CURRENT) == IDLE, "next sample")
        self.observing_pair = False
        if ready:
            self.follow_queue(first)
        Watch.check_original(self)


def main(out, rom):
    data = bundle(out, rom, verify_v33)
    packets = stock(data[0])
    runs = 0
    for outcome in ("ready", "zero", "expiry"):
        class Probe(NextWait):
            pass

        Probe.outcome = outcome
        for name, times in FIXED.items():
            for r in run_pair(Probe, data, packets, name, times):
                runs += 1
            print("PASS:", outcome, name, "takes", r.takes, "stop ms", r.now, "samples", r.samples)
            del r
            collect()
    v.require(runs == 24, "pair coverage")
    print("PASS: 24 pairs with 32 replies and 16 expirations, then 8 queued deadlines")
    print("LIMIT: two supplied replies or neither. Physical arbitration and data validity remain open.")


if __name__ == "__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))
