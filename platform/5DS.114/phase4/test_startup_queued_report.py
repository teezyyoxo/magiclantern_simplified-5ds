# SPDX-License-Identifier: GPL-2.0-or-later
"""V61. Follow the queued request timeout through its eventual completion."""
from pathlib import Path
import sys

from unicorn import UC_HOOK_MEM_WRITE
from unicorn.arm_const import UC_ARM_REG_LR, UC_ARM_REG_PC, UC_ARM_REG_SP

from test_services import REGS
from test_startup_report import HANDLER
from test_startup_resample import AFTER, ARM_TIMER, TIMER
from test_startup_workers import (CASES, COUNT, CURRENT, DEC, EVENT, FILE_THREAD, HEAD,
                                  IDLE, ONE, POSTER, SECOND, SLOT, SWITCH, TWO, Workers,
                                  bundle, run_pair, stock, v, verify_v33)

REPORT, GIVE = 0xfe54d084, 0xfe3f4124
CALLBACK = 0xfe3dd5d4
REQUEST_SEM = SLOT+13*24


class Watch:
    def verify_stop(self):
        super().verify_stop()
        self.original = self.task_contexts[ONE]
        self.event_writes = []
        self.watch = self.cpu.hook_add(UC_HOOK_MEM_WRITE, self.record_event,
                                       begin=EVENT, end=EVENT+23)

    def record_event(self, cpu, access, addr, size, value, data):
        self.event_writes.append((self.now, addr, value))

    def check_original(self):
        self.cpu.hook_del(self.watch)
        v.require(self.task_contexts[ONE] is self.original and not self.event_writes
                  and self.load(EVENT) == self.load(EVENT+4) == ONE and not self.load(EVENT+8),
                  "original worker or event changed")


class Queued(Watch, Workers):
    continuing = False

    def step(self, cpu, pc, size, data):
        if self.continuing:
            if self.reporting and pc in (0xfe0eef6a, 0xfe0ef026, 0xfe3f4200, 0xfe0eef80, 0xfe465ce2):
                self.path.append((pc, self.load(CURRENT), self.load(0x4548)))
                if pc == 0xfe3f4200:
                    v.require(cpu.reg_read(REGS[0]) == self.load(FILE_THREAD+64)*2,
                              "diagnostic task identity")
            if pc == AFTER:
                v.require(self.load(CURRENT) == TWO and self.samples == 512 and self.sampling,
                          "completed sweep")
                self.sampling = False
                self.samples = 0
            if pc in (AFTER, 0xfe3df90c, CALLBACK) or (pc == GIVE and cpu.reg_read(REGS[0]) == self.handle):
                self.actions.append((self.now, pc, self.load(CURRENT), self.load(COUNT),
                                     self.load(EVENT+32)))
                if pc == CALLBACK:
                    v.require(cpu.reg_read(REGS[1]) == self.result and not cpu.reg_read(REGS[0]),
                              "callback result address")
            if pc == 0xfe3de29c:
                raise AssertionError("FileMgr resumed after diagnostic")
        super().step(cpu, pc, size, data)

    def check_result(self):
        super().check_result()
        cpu = self.cpu
        self.continuing = self.reporting = True
        self.path, self.actions = [], []
        self.result = cpu.reg_read(UC_ARM_REG_SP)+4
        self.handle = self.load(self.result+4)
        v.require(cpu.reg_read(UC_ARM_REG_PC) == REPORT and self.handle == 0x66001c
                  and not self.load(REQUEST_SEM) and not self.load(REQUEST_SEM+8)
                  and self.load(0x4548) == 1, "timed out wrapper")
        with self.allow(*HANDLER):
            v.require(self.execute_slice(REPORT | 1) == SWITCH and not self.pending,
                      "registered diagnostic")
        self.reporting = False
        v.require(self.path == [(pc, FILE_THREAD, 1) for pc in (0xfe0eef6a, 0xfe0ef026, 0xfe3f4200)]
                  and self.load(CURRENT) == IDLE and self.load(HEAD) == TWO+40,
                  "repeat report skips publication")
        # No resume service or second FileMgr entry is supplied. Continue
        # the original 38 ms reply schedule and one-ms block completions.
        for _ in range(800):
            if not self.load(HEAD):
                break
            v.require(self.load(CURRENT) == IDLE, "extra runnable task")
            self.advance_clock()
            v.require(self.load(CURRENT) == TWO and self.execute_slice(self.start_task(TWO)) == SWITCH,
                      "new worker continuation")
            self.task_contexts[TWO] = (cpu.context_save(), cpu.reg_read(UC_ARM_REG_LR))
        self.check_original()
        v.require(self.actions == [(21082, AFTER, TWO, 1, 4), (21082, 0xfe3df90c, TWO, 1, 4),
                                   (21120, CALLBACK, TWO, 1, 4), (21120, GIVE, TWO, 1, 4)],
                  "late completion order")
        v.require(self.now == 21120 and self.next_irq is None and self.load(CURRENT) == IDLE
                  and not self.load(HEAD) and self.load(EVENT+24) == TWO and not self.load(EVENT+32)
                  and self.load(SECOND+16) == 32 and self.load(SECOND+60) == 32+(32 << 16)
                  and len(self.requests_seen) == 21 and len(self.finishes) == 20,
                  "worker and queue state")
        v.require(all(cpu.mem_read(t+73, 1) == b"\x02" for t in (POSTER, FILE_THREAD))
                  and self.load(self.result+4) == self.handle and not self.load(self.result) & 65535
                  and self.load(REQUEST_SEM) == self.load(REQUEST_SEM+4) == 0
                  and self.load(REQUEST_SEM+8) == 1, "posted token and suspended callers")
        v.require(self.counts[-2:] == [(21082, DEC, 2), (21120, DEC, 1)] and not self.load(COUNT)
                  and self.timers[-1] == (ARM_TIMER, 21120) and self.load(TIMER) == 49, "idle activity")


def main(out, rom):
    data = bundle(out, rom, verify_v33)
    runs = 0
    for r in run_pair(Queued, data, stock(data[0]), "queued", CASES["queued"]):
        runs += 1
        print("PASS: report ms", r.diagnostic[-1], "late give ms", r.now, "count", r.load(COUNT))
    v.require(runs == 2, "queued coverage")
    print("PASS: 2 starts, 2 suspended FileMgr callers and 2 late completions")
    print("LIMIT: supplied clock, service boundaries and replies. No independent task resume.")


if __name__ == "__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))
