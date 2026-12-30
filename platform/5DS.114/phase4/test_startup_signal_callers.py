# SPDX-License-Identifier: GPL-2.0-or-later
"""V64. Follow both callers of the bit-16 pairs through supplied service outcomes."""
from gc import collect
from pathlib import Path
import sys

from unicorn.arm_const import UC_ARM_REG_CPSR, UC_ARM_REG_LR, UC_ARM_REG_PC, UC_ARM_REG_SP

from test_startup_paired_signal import (ARM_TIMER, CANCEL, CASES, CLEAR, COUNT, CURRENT, DEC,
                                        EVENT, FILE_THREAD, FQUEUE, HEAD, HELD, IDLE, INC, MODE,
                                        REGS, SAVED, STACK, STOP, SWITCH, TIMER, TWO, WAIT, WAKE,
                                        Paired, bundle, run_pair, stock, v, verify_v33)

OPERATION, SHORT, LONG = 0xfe2b34c6, 0xfe40d8bc, 0xfe40d9f0
PREPARE, WORK, SLEEP, STATUS = 0xfe49cdc4, 0xfe49cc24, 0xfe3f4500, 0xfe49c6fa
CHECK, READY, AGAIN = 0xfe310cac, 0xfe4c3f60, 0xfe49c8da
# Supplied operation status, observed response helper, response code and payload words.
RESPONSES = [(0, SHORT, 0x2001, 2, 0), (5, LONG, 0x2001, 2, 1),
             (0x19, LONG, 0xa102, 0, 0), (0x11, SHORT, 0xa102, 0, 0),
             (0x1b, LONG, 0x2019, 0, 0), (3, LONG, 0xa104, 0, 0),
             (6, LONG, 0x2002, 0, 0)]
SP = STACK-16384


class Callers(Paired):
    def step(self, cpu, pc, size, data):
        # Supply the service results without dispatching another task until
        # the caller has released the flags. Sleep arguments do not advance time.
        if self.pairing:
            arg = cpu.reg_read(REGS[0])
            second = cpu.reg_read(REGS[1])
            result = 0
            if pc == 0xfe3f4518:
                v.require(second == 36 and arg == SP-68, "response buffer")
                cpu.mem_write(arg, bytes(second))
            elif pc == 0xfe4172a0:
                result = 9
            elif pc == OPERATION:
                v.require((arg, second) == (9, 7), "operation arguments")
                self.operations.append((self.load(SAVED), self.load(HELD)))
                result = self.response[0]
            elif pc in (SHORT, LONG):
                if pc == LONG:
                    second = self.load(cpu.reg_read(UC_ARM_REG_SP)+8)
                v.require(arg == 7 and second == SP-68, "response arguments")
                self.answers.append((pc, self.load(second) & 65535, self.load(second+12),
                                     self.load(second+16), self.load(SAVED), self.load(HELD)))
                result = self.reply
            elif pc in (PREPARE, WORK, SLEEP, STATUS, CHECK, READY, AGAIN):
                self.steps.append((pc, arg if pc == SLEEP else None,
                                   self.load(HELD), len(self.posts16)))
                if pc == STATUS:
                    result = int(self.retry and len(self.steps) == 4)
                elif pc == READY:
                    result = 1
            elif pc == 0xfe3f4530:
                self.logs.append((arg, second, cpu.reg_read(REGS[3])))
            else:
                return super().step(cpu, pc, size, data)
            cpu.reg_write(REGS[0], result)
            cpu.reg_write(UC_ARM_REG_PC, cpu.reg_read(UC_ARM_REG_LR))
            return
        super().step(cpu, pc, size, data)

    def pair(self, mode):
        if mode == 1:
            self.code.extend([(0xfe2b6eea, 0xfe2b6ff2), (0xfe49cdfa, 0xfe49ce86)])
        if mode is not None:
            self.store(MODE, mode)
            for self.response in RESPONSES:
                for self.reply in (0, 1):
                    self.run_caller(mode)
        else:
            for self.retry in (False, True):
                self.run_caller(mode)

    def run_caller(self, mode):
        active = mode != 1
        count = self.load(COUNT)
        before, timers, calls = len(self.counts), len(self.timers), len(self.calls)
        self.posts16, self.worker = [], []
        self.operations, self.answers, self.steps, self.logs = [], [], [], []
        self.now += 1
        self.store(CURRENT+4, 1)
        if mode is None:
            # Stop before the final handle load and tail call.
            self.cpu.reg_write(UC_ARM_REG_CPSR, 0x73)
            self.cpu.reg_write(UC_ARM_REG_SP, SP)
            v.require(self.execute_slice(0xfe49cdfb, 0xfe49ce86) == 0xfe49ce86, "tail")
            expected = [(PREPARE, None, 0, 0), (WORK, None, 1, 0),
                        (SLEEP, 20, 0, 1), (STATUS, None, 0, 1)]
            if self.retry:
                expected.extend((pc, delay, 0, 1) for pc, delay in (
                    (CHECK, None), (READY, None), (AGAIN, None), (SLEEP, 10),
                    (PREPARE, None), (WORK, None), (SLEEP, 20), (STATUS, None)))
            v.require(self.steps == expected and not self.logs, "second operation order")
        else:
            self.cpu.mem_write(SP, bytes(16))
            v.require(self.inject(0xfe2b6eeb, 8, 7, 0, 0) == STOP
                      and self.cpu.reg_read(REGS[0]) == self.reply, "caller result")
            v.require(self.operations == [(active, active)]
                      and self.answers == [(*self.response[1:], active, active)]
                      and self.logs == ([(0x33, 6, 1)] if self.reply else []), "response path")
        self.check_release(active, count, before, timers, calls)

    def timer_effect(self, active, count):
        calls = [(CANCEL, self.now), (ARM_TIMER, self.now)] if active and not count else []
        return calls, 0xffffffff if count else 49

    def check_release(self, active, count, before, timers, calls):
        v.require(not self.load(SAVED) and not self.load(HELD), "released flags")
        expected = [(self.now, INC, count), (self.now, DEC, count+1)] if active else []
        timer_calls, handle = self.timer_effect(active, count)
        v.require(self.counts[before:] == expected and self.timers[timers:] == timer_calls
                  and self.posts16 == ([(self.live, 16, count+1, 0)] if active else [])
                  and self.load(EVENT+32) == 16*active, "signal and activity")
        self.store(CURRENT+4, 0)
        self.inject(0x80000a97)
        if active:
            v.require(self.load(CURRENT) == TWO and self.execute_slice(self.start_task(TWO)) == SWITCH,
                      "worker selection")
            self.save_worker()
        v.require(self.worker == ([WAKE, CLEAR, WAIT] if active else [])
                  and self.load(CURRENT) == IDLE and self.load(FQUEUE) == FILE_THREAD
                  and self.load(EVENT+24) == self.load(EVENT+28) == TWO and not self.load(EVENT+32)
                  and len(self.calls) == calls and not self.load(HEAD) and self.next_irq is None
                  and self.load(TIMER) == handle
                  and self.load(COUNT) == count, "unchanged waits and count")


def main(out, rom):
    data = bundle(out, rom, verify_v33)
    packets = stock(data[0])
    runs = 0
    for name, times in CASES.items():
        for r in run_pair(Callers, data, packets, name, times):
            runs += 1
        print("PASS:", name, "2 starts, final activity", r.load(COUNT))
        del r
        collect()
    v.require(runs == 4, "pair coverage")
    print("PASS: 4 starts, 112 responses, 8 unconditional calls, 64 signals and 64 clears")
    print("LIMIT: explicit entries, supplied service outcomes and deferred dispatch at idle.")


if __name__ == "__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))
