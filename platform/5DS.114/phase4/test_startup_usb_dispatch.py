# SPDX-License-Identifier: GPL-2.0-or-later
"""V64. Follow the USB30Drv dispatch loop from two work messages to task exit."""
from gc import collect
from pathlib import Path
import sys

from unicorn.arm_const import UC_ARM_REG_CPSR, UC_ARM_REG_LR, UC_ARM_REG_PC, UC_ARM_REG_SP

from test_startup_signal_callers import (CASES, COUNT, CURRENT, HELD, PREPARE, REGS, SLEEP,
                                         SP, STATUS, WORK, Callers, bundle, run_pair, stock,
                                         v, verify_v33)

DRIVER, MSG = 0xa94c, 0x380000
RECEIVE, FREE, GIVE, SIGNAL, DELETE = 0xfe3f4498, 0xfe3f4520, 0xfe3f4124, 0xfe3f4480, 0xfe3f4468
QUEUE, DONE, EXTRA = 0x210, 0x212, 0x214
EXIT, NEXT = 0xfe49d5ac, 0xfe49d59a


class Dispatch(Callers):
    # Explicit stops also cover loop blocks translated on the preceding message.
    boundary = None

    def step(self, cpu, pc, size, data):
        if pc == self.boundary:
            cpu.emu_stop()
            return
        if self.pairing and pc in (RECEIVE, FREE, GIVE, SIGNAL, DELETE):
            arg = cpu.reg_read(REGS[0])
            if pc == RECEIVE:
                v.require(not self.services and cpu.reg_read(REGS[1]) == SP-32 and not cpu.reg_read(REGS[2]),
                          "receive arguments")
                self.store(SP-32, MSG)
            self.services.append((pc, arg, len(self.posts16)))
            cpu.reg_write(REGS[0], 0)
            cpu.reg_write(UC_ARM_REG_PC, cpu.reg_read(UC_ARM_REG_LR))
            return
        super().step(cpu, pc, size, data)

    def pair(self, mode):
        # Paired provides three idle boundaries, one per supplied message.
        if mode == 1:
            self.cpu.mem_map(MSG, 4096)
            if not any(lo <= DRIVER <= hi for lo, hi, _ in self.cpu.mem_regions()):
                self.cpu.mem_map(0xa000, 4096)
            self.store(DRIVER+16, EXTRA)
            self.store(DRIVER+20, DONE)
            self.store(DRIVER+24, QUEUE)
            self.store(DRIVER+48, MSG+1024)
            self.code.extend([(0xfe49d34a, 0xfe49d5b0), (0xfe49cdfa, 0xfe49cebc)])
        item = {1: 2, 2: 24, None: 28}[mode]
        active = item != 28
        count = self.load(COUNT)
        before, timers, calls = len(self.counts), len(self.timers), len(self.calls)
        self.posts16, self.worker, self.services, self.steps, self.logs = [], [], [], [], []
        self.retry = False
        self.now += 1
        self.store(CURRENT+4, 1)
        self.store(MSG, item)
        if mode == 1:
            self.cpu.reg_write(UC_ARM_REG_CPSR, 0x73)
            self.cpu.reg_write(UC_ARM_REG_SP, SP)
            start = 0xfe49d34b
        else:
            self.cpu.context_restore(self.driver)
            self.cpu.mem_write(SP-32, self.frame)
            self.boundary = 0xfe49d358
            v.require(self.execute_slice(NEXT | 1, 0xfe49d358) == 0xfe49d358, "loop back")
            start = 0xfe49d359
        stop = NEXT if active else EXIT
        self.boundary = stop
        v.require(self.execute_slice(start, stop) == stop, "dispatch boundary")
        self.boundary = None
        if active:
            self.driver = self.cpu.context_save()
            self.frame = bytes(self.cpu.mem_read(SP-32, 32))
        else:
            v.require(self.cpu.reg_read(UC_ARM_REG_SP) == SP, "task stack")
        self.check_dispatch(item, active)
        self.check_release(active, count, before, timers, calls)

    def check_dispatch(self, item, active):
        expected = [(RECEIVE, QUEUE, 0), (FREE, MSG, 0)]
        if active:
            expected.append((GIVE, DONE, 1))
            if item == 24:
                expected.append((SIGNAL, EXTRA, 1))
        else:
            expected.append((DELETE, QUEUE, 0))
        v.require(self.services == expected and not self.logs, "completion and delete order")
        work = [(PREPARE, None, 0, 0), (WORK, None, 1, 0), (SLEEP, 20, 0, 1), (STATUS, None, 0, 1)]
        v.require(self.steps == (work if active else []) and not self.load(HELD), "pair selection")


def main(out, rom):
    data = bundle(out, rom, verify_v33)
    packets = stock(data[0])
    runs = 0
    for name, times in CASES.items():
        for r in run_pair(Dispatch, data, packets, name, times):
            runs += 1
        print("PASS:", name, "2 starts, final activity", r.load(COUNT))
        del r
        collect()
    v.require(runs == 4, "dispatch coverage")
    print("PASS: 4 starts, 12 messages, 8 signals and 4 queue deletion calls")
    print("LIMIT: supplied queue traffic and service results. Stops before task retirement.")


if __name__ == "__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))
