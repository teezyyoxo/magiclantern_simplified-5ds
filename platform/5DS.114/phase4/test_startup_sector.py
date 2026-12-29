# SPDX-License-Identifier: GPL-2.0-or-later
"""V56. Run the complete sector caller and its mode 4 queue on the sampling clock."""
from pathlib import Path
import sys

from unicorn.arm_const import (UC_ARM_REG_CPSR, UC_ARM_REG_LR, UC_ARM_REG_PC,
                               UC_ARM_REG_SP)

from test_services import REGS, STACK, STOP
from test_startup_decisions import CODE, ENTRY, LOCK, POLL, ROW, SHORT
from test_startup_scheduling import (AFTER, BASE, BLOCK, COMMAND, CURRENT, DMA, EVENT, EXTRA,
                                     EXTRA_CODE, IDLE, MORE, OWNER, PORT, REFERENCE, RESERVE,
                                     ROW_BUFFER, ROW_STOP, SAMPLE, SIDE2, SLOT, SWITCH, VERDICT,
                                     Measured, Pipeline, Schedule, bundle, stock, v, verify_v33)

DEVICE = COMMAND+0xc00
# First ready reply in the five-poll check on re-entry (0 = clean
# control, None = never ready), expected final callback time.
CASES = {0: 1593, 1: 1616, 3: 1640, None: 1674}


class Sector(Schedule):
    def blocked(self):
        self.profile_name = "early"
        self.polling = self.tracking = False
        self.sample_index = self.retry_polls = 0
        self.retry_delays, self.readbacks = [], []
        self.submissions, self.services, self.callbacks, self.returns = [], [], [], []
        self.clears, self.restarts, self.prepared, self.locks = [], [], [], []
        with self.allow(*EXTRA, *MORE, *EXTRA_CODE, *CODE):
            Pipeline.blocked(self)

    def step(self, cpu, pc, size, data):
        if not self.tracking:
            return Pipeline.step(self, cpu, pc, size, data)
        if 0xfe3df12e <= pc < 0xfe3df148 or 0xfe3df1ea <= pc < 0xfe3df1f2:
            return
        if pc == VERDICT:
            v.require(not cpu.reg_read(REGS[0]) and self.load(EVENT+8) == 34, "pending mode 4")
            self.sample_index += 1
        if pc == AFTER and self.sample_index < 512:
            raise ValueError("early service")
        if pc == 0xfe3df8a6 and self.sample_index == 512:
            self.readbacks.append((self.now, cpu.reg_read(REGS[0])))
        if pc == 0xfe3dde78:
            self.retry_polls += 1
            self.polling = self.retry_polls == self.retry_ready
        if pc == 0xfe3dde7c:
            self.polling = False
        if pc == 0xfe3dde86:
            self.retry_delays.append(self.now)
        if pc == 0xfe3de0a6:
            self.polling = True
            self.restarts.append((self.now, self.load(BASE+20)))
        if pc == 0xfe3de13e:
            self.polling = False
        if pc == 0xfe3de3fa:
            self.clears.append((self.now, self.load(BASE+20)))
        if pc in (ROW, 0xfe3dfc4e):
            args = tuple(cpu.reg_read(r) for r in REGS)
            v.require(args == (ROW_BUFFER, 512, 1, 4), "mode 4 sector")
            if pc == ROW:
                self.submissions.append(self.now)
            else:
                v.require(self.sample_index == 512 and self.load(EVENT+8) == 2, "service event")
                self.services.append((self.now, self.load(BASE+20)))
        if pc in (ROW_STOP, 0xfe3dd5de):
            results = self.returns if pc == ROW_STOP else self.callbacks
            results.append((self.now, cpu.reg_read(REGS[0])))
        # Supply only the outer device lock and preparation services.
        # The row wrapper uses its own kernel semaphore and real task switch.
        lock = pc in (0xfe3f44e0, 0xfe3f4480) and cpu.reg_read(REGS[0]) == LOCK
        if lock or pc in (POLL, SHORT, 0xfe2bfb40, 0xfe2bfb5c, 0xfe2f0f20):
            v.require(self.load(CURRENT) == OWNER, "sector service owner")
            if lock:
                self.locks.append(pc)
            if pc == 0xfe2f0f20:
                self.prepared.append(tuple(cpu.reg_read(r) for r in REGS[:3]))
            cpu.reg_write(REGS[0], 0)
            cpu.reg_write(UC_ARM_REG_PC, cpu.reg_read(UC_ARM_REG_LR))
            return
        Pipeline.step(self, cpu, pc, size, data)

    def verify_stop(self):
        Pipeline.verify_stop(self)
        cpu = self.cpu
        if not any(lo <= 0xd4010000 <= hi for lo, hi, _ in cpu.mem_regions()):
            cpu.mem_map(0xd4010000, 4096)
        self.supplied[0xfe3f44c8] = ((SAMPLE,), 0)
        self.supplied[0xfe3f3e0c] = ((), 0)
        self.copy(SAMPLE, REFERENCE, 292)
        self.tracking = True
        cpu.mem_write(DEVICE, bytes(192))
        self.store(DEVICE+0x48, LOCK)
        cpu.reg_write(UC_ARM_REG_CPSR, 0x73)
        cpu.reg_write(UC_ARM_REG_SP, STACK-24576)
        cpu.reg_write(UC_ARM_REG_LR, STOP | 1)
        for reg, value in zip(REGS, (DEVICE, ROW_BUFFER, 12, 1)):
            cpu.reg_write(reg, value)
        v.require(self.load(CURRENT) == OWNER and self.now == 42, "caller entry")
        pc = self.execute_slice(ENTRY)
        task = OWNER
        for _ in range(1100):
            if pc == STOP:
                break
            v.require(pc == SWITCH, "sector switch")
            self.task_contexts[task] = (cpu.context_save(), cpu.reg_read(UC_ARM_REG_LR))
            task = self.load(CURRENT)
            if task == IDLE:
                if self.next_irq is not None:
                    self.store(PORT+52, (17 if self.polling else 0) << 8)
                    self.deliver(False)
                elif self.retry_delays and self.retry_delays[-1] == self.now:
                    self.advance_clock()
                    v.require(self.now == self.retry_delays[-1]+10, "retry delay")
                else:
                    v.require(self.load(SLOT+48) == DMA, "sector block wait")
                    self.deliver(True)
                task = self.load(CURRENT)
            v.require(task in (OWNER, DMA), "sector wake")
            pc = self.execute_slice(self.start_task(task))
        self.tracking = False
        v.require(task == OWNER and pc == STOP and cpu.reg_read(REGS[0]) == 1
                  and not self.load(DEVICE+0x54), "completed sector")
        self.check_sector()

    def check_sector(self):
        last = CASES[self.retry_ready]
        delays = 5 if self.retry_ready is None else max(0, self.retry_ready-1)
        times = [(1597, 1), (last, 0)] if self.residual else [(last, 0)]
        service = [(1582, 1), (last-13, 0)] if self.residual else [(1580, 0)]
        v.require(self.submissions == ([42, 1597] if self.residual else [42])
                  and self.prepared == [(12, 1, 32)]*len(times) and self.services == service
                  and self.callbacks == self.returns == times and self.locks == [0xfe3f44e0, 0xfe3f4480],
                  "sector return path")
        v.require(self.clears == ([(1595, 1)] if self.residual else [])
                  and self.restarts == ([(1578, 1), (1595, 0)] if self.residual else [])
                  and self.retry_polls == (5 if self.retry_ready is None else self.retry_ready)
                  and self.retry_delays == [1601+12*i for i in range(delays)]
                  and self.readbacks == ([(last-15, int(self.retry_ready is None))] if self.residual else []),
                  "sector restart path")
        v.require(not self.load(EVENT+8) and not self.load(BASE+20) and self.load(SIDE2+16) == 8
                  and self.load(RESERVE+16) == 8+(8 << 16), "sector queue returned")


def main(out, rom):
    data = bundle(out, rom, verify_v33)
    packets = stock(data[0])
    runs = requests = retries = 0
    for first in CASES:
        class Probe(Sector):
            residual = first != 0
            retry_ready = first

        for pool, thumb, ten, kind in ((True, False, True, 14), (False, True, False, 0)):
            r = Probe.__new__(Probe)
            try:
                r.__init__(data, packets, thumb, pool, ten, kind, "last")
            except Measured:
                v.require(r.sent == [0, 1] and not r.completions and len(r.capture) == 1,
                          "startup advanced")
                runs += 1
                requests += len(r.submissions)
                retries += len(r.clears)
            else:
                raise AssertionError("missing sector result")
        print("PASS:", first, "2 starts, posts", r.submissions, "row returns", r.returns,
              "readiness result", r.readbacks)
    v.require((runs, requests, retries) == (8, 14, 6), "sector schedules")
    print("PASS: 8 sector starts, 14 mode 4 requests, 6 retries and 8 completed counts")
    print("LIMIT: supplied caller entry, outer services, task contexts, time, interrupts and data.")


if __name__ == "__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))
