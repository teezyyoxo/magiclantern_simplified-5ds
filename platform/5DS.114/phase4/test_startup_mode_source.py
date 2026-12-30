# SPDX-License-Identifier: GPL-2.0-or-later
"""V64. Check the USB30 request builder and the mode selected before a conditional pair."""
from gc import collect
from pathlib import Path
import sys

from unicorn.arm_const import UC_ARM_REG_CPSR, UC_ARM_REG_LR, UC_ARM_REG_PC, UC_ARM_REG_SP

from test_startup_signal_callers import (ARM_TIMER, CANCEL, CASES, COUNT, CURRENT, MODE, REGS,
                                         RESPONSES, SP, STOP, TIMER,
                                         Callers, bundle, run_pair, stock, v, verify_v33)
from test_startup_usb_dispatch import DONE, DRIVER, EXTRA, GIVE, MSG, QUEUE, SIGNAL

TAKE, SEND, ALLOC, FINISH = 0xfe3f44e0, 0xfe3f4490, 0xfe3f4508, 0xfe49ddf0
SELECT, FLAG = MODE-4, 0x5bac
# Entry gate, busy word, request gate and driver status. The status is
# supplied and remains fixed across all modeled semaphore operations.
CASES_BY_MODE = {
    1: [(0, 0, 1, 2)],
    2: [(1, 1, 1, 2), (1, 0, 0, 2)],
    None: [(1, 0, 1, 1), (1, 0, 1, 2)],
}


class Source(Callers):
    selecting = False

    def step(self, cpu, pc, size, data):
        if self.selecting:
            if pc in (0xfe310f24, 0xfe310f34):
                cpu.emu_stop()
                return
            if pc in (TAKE, SEND, ALLOC, SIGNAL, FINISH, GIVE):
                arg, other = (cpu.reg_read(r) for r in REGS[:2])
                if pc == SEND:
                    v.require(other == MSG and not self.load(MSG+4) and not self.load(MSG+8),
                              "message arguments")
                    other = self.load(MSG)
                    self.cpu.mem_write(MSG, bytes([0xa5])*12)
                if pc == FINISH:
                    arg = self.load(DRIVER)
                self.trace.append((pc, arg, other if pc in (TAKE, SEND) else None))
                cpu.reg_write(REGS[0], MSG if pc == ALLOC else 0)
                cpu.reg_write(UC_ARM_REG_PC, cpu.reg_read(UC_ARM_REG_LR))
                return
        super().step(cpu, pc, size, data)

    def pair(self, mode):
        if mode == 1:
            self.stage = 0
            self.cpu.mem_map(MSG, 4096)
            if not any(lo <= DRIVER <= hi for lo, hi, _ in self.cpu.mem_regions()):
                self.cpu.mem_map(0xa000, 4096)
            self.code.extend([(0xfe310f88, 0xfe310fa8), (0xfe49dc4c, 0xfe49dc9a),
                              (0xfe49cdfa, 0xfe49ce86), (0xfe310efa, 0xfe310f34), (0xfe3dd880, 0xfe3dd88e),
                              (0xfe49d8e4, 0xfe49d98c), (0xfe49dcc8, 0xfe49dcce),
                              (0xfe49d088, 0xfe49d0c4), (0xfe49cebc, 0xfe49cf16),
                              (0xfe2b6eea, 0xfe2b6ff2)])
        for gate, busy, available, status in CASES_BY_MODE[mode]:
            self.select_mode(gate, busy, available, status)
            # Enter the separate conditional caller explicitly with the stored mode.
            self.response, self.reply = RESPONSES[0], 0
            self.run_caller(self.load(MODE))
            self.stage += 1
        if mode is None:
            self.clear_mode()
            self.retry = False
            self.run_caller(None)

    def timer_effect(self, active, count):
        # With a retained count no pair crosses zero. Otherwise the first
        # active pair cancels the existing timer. Only the final control
        # crosses zero after the driver has cleared the inhibit flag.
        v.require(active == (self.stage in (1, 2, 4, 5)), "pair schedule")
        if count:
            return [], 0xffffffff
        calls = {1: [(CANCEL, self.now)], 5: [(ARM_TIMER, self.now)]}
        return calls.get(self.stage, []), 49 if self.stage in (0, 5) else 0xffffffff

    def clear_mode(self):
        self.trace, self.posts16, self.worker = [], [], []
        before = len(self.counts), len(self.timers), self.load(COUNT)
        self.store(SELECT+12, 0)
        self.store(CURRENT+4, 1)
        self.selecting = True
        v.require(self.load(SELECT+8) == 2 and self.load(FLAG) == 1
                  and self.inject(0xfe310f89) == STOP, "driver clear")
        self.selecting = False
        self.store(CURRENT+4, 0)
        v.require(self.trace == [(TAKE, EXTRA, 180000), (ALLOC, 12, None), (SEND, QUEUE, 25),
                                 (TAKE, DONE, 10000), (FINISH, 0, None), (GIVE, EXTRA, None)]
                  and not self.load(FLAG) and not self.load(MODE) and not self.load(DRIVER),
                  "clear message and flags")
        v.require(before == (len(self.counts), len(self.timers), self.load(COUNT))
                  and self.load(TIMER) == 0xffffffff and not self.posts16 and not self.worker,
                  "no immediate rearm")

    def select_mode(self, gate, busy, available, status):
        cpu = self.cpu
        self.trace, self.posts16, self.worker = [], [], []
        before = len(self.counts), len(self.timers), self.load(COUNT)
        for offset, word in ((0, busy), (12, 1), (16, EXTRA), (20, DONE), (24, QUEUE),
                             (28, status), (44, 0), (56, available)):
            self.store(DRIVER+offset, word)
        self.store(SELECT+16, gate)
        self.cpu.mem_write(MSG, bytes([0xa5])*12)
        self.store(SELECT, 0)
        self.store(MODE, 0)
        self.store(FLAG, 0)
        self.store(CURRENT+4, 1)
        self.selecting = True
        cpu.reg_write(UC_ARM_REG_CPSR, 0x73)
        cpu.reg_write(UC_ARM_REG_SP, SP)
        chosen = status if gate else 1
        end = 0xfe310f24 if chosen == 2 else 0xfe310f34
        v.require(self.execute_slice(0xfe310efb, end) == end, "mode branch")
        self.selecting = False
        self.store(CURRENT+4, 0)
        self.check_mode(gate, busy, available, chosen, before)

    def check_mode(self, gate, busy, available, chosen, before):
        expected = []
        request = gate and not busy and available
        if gate:
            expected.append((TAKE, EXTRA, 180000))
            if request:
                for item in ([24, 27] if chosen == 1 else [24]):
                    expected.extend([(ALLOC, 12, None), (SEND, QUEUE, item), (TAKE, DONE, 15000)])
                if chosen == 2:
                    expected.append((FINISH, 1, None))
            expected.append((SIGNAL, EXTRA, None))
        v.require(self.trace == expected and self.load(DRIVER) == (busy or (request and chosen == 2)),
                  "driver messages and waits")
        v.require(self.load(FLAG) == gate and self.load(MODE) == self.load(SELECT) == chosen,
                  "selected mode")
        v.require(before == (len(self.counts), len(self.timers), self.load(COUNT))
                  and not self.worker and not self.posts16, "independent activity")


def main(out, rom):
    data = bundle(out, rom, verify_v33)
    packets = stock(data[0])
    runs = 0
    for name, times in CASES.items():
        for r in run_pair(Source, data, packets, name, times):
            runs += 1
        print("PASS:", name, "2 starts, final activity", r.load(COUNT))
        del r
        collect()
    v.require(runs == 4, "mode coverage")
    print("PASS: 4 starts, 20 selections, 16 messages, 12 conditional signals and 4 clears")
    print("LIMIT: supplied driver state, queue success and lock results. Explicit subsequent call.")


if __name__ == "__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))
