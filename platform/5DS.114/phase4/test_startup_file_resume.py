# SPDX-License-Identifier: GPL-2.0-or-later
"""V61. Run FileMgr to the empty receive while the last sweep is pending."""
from collections import deque
from pathlib import Path
import sys

from unicorn.arm_const import UC_ARM_REG_LR, UC_ARM_REG_PC

from test_startup_defaults import FM, SET
from test_startup_natural import REGISTER as DRIVE_REG
from test_startup_outstanding import (ARM_TIMER, CASES, END, TIMER, Outstanding, bundle,
                                      run_pair, stock, v, verify_v33)
from test_startup_presence import DEVICE, NODE, ROOT, ROUTE, SLOT as DRIVE_SLOT, TYPES, Presence
from test_startup_queued_report import Watch
from test_startup_traffic import FQUEUE
from test_startup_workers import (BASE, COUNT, CURRENT, EVENT, FILE_THREAD, HEAD, IDLE, INIT,
                                  REGS, RETURN, SECOND, STOP, SWITCH, TWO)


class Resume(Watch, Outstanding):
    finishing = False

    def verify_stop(self):
        super().verify_stop()
        self.old_event = self.load(BASE+24)

    def step(self, cpu, pc, size, data):
        if self.tail_started and pc == DRIVE_REG:
            v.require(self.native and self.in_handler and self.load(CURRENT) == FILE_THREAD
                      and self.pending[0][0] == DRIVE_REG, "FileMgr dispatch")
            self.file_tail = list(self.pending)[1:]
            self.file_code = list(self.code)
        if self.finishing:
            if pc == SET:
                self.updates.append(cpu.reg_read(REGS[0]))
            if pc in (0x250a, 0x24e2, SWITCH):
                self.returns.append((pc, self.load(CURRENT), self.load(COUNT)))
            if pc == SWITCH:
                cpu.emu_stop()
                return
        super().step(cpu, pc, size, data)

    def finish_services(self):
        # Complete V47's two-device setup, with the same one-page
        # relocation used by V58 before entering the first device.
        steps = Presence.setup(self)
        begin = next(i+1 for i, step in enumerate(steps) if step[0] == INIT)

        def shifted(n):
            return n+4096 if isinstance(n, int) and DRIVE_SLOT <= n < DRIVE_SLOT+4096 else n

        for entry, args, result in steps[begin:]:
            yield entry, tuple(shifted(n) for n in args), shifted(result)
        yield from self.file_tail

    def at_return(self):
        cpu = self.cpu
        combined = self.profile == "combined"
        count = 2 if combined else 1
        v.require(self.sampling and self.samples == (18 if combined else 0)
                  and self.now == (1142 if combined else 6506) and self.load(COUNT) == count
                  and self.load(BASE+24) != self.old_event and self.load(EVENT+32) == 32,
                  "pending sweep at constructor return")
        self.updates, self.returns = [], []
        self.finishing = True
        self.running_dma = False
        # V46 normally pauses before the receive. Let it block this time.
        self.loop = False
        self.pending = deque(self.finish_services())
        self.code = [*self.file_code, *ROUTE, *TYPES]
        cpu.emu_start(RETURN | 1, STOP, count=50000)
        v.require(cpu.reg_read(UC_ARM_REG_PC) == SWITCH and not self.pending
                  and self.returns == [(0x250a, FILE_THREAD, count), (0x24e2, FILE_THREAD, count),
                                       (SWITCH, IDLE, count)], "file return and wait")
        self.task_contexts[FILE_THREAD] = (cpu.context_save(), cpu.reg_read(UC_ARM_REG_LR))
        v.require(self.updates == [0x80000020, 0x80000021] and self.load(self.file+28) == 2
                  and self.load(FM+64) == 0x2000 and self.load(ROOT) == NODE+4096
                  and self.load(NODE+4096+16) == DEVICE+4096 and self.load(ROOT+4) == DRIVE_SLOT+4096
                  and self.load(DEVICE+4096+124) == 3 and self.load(DEVICE+4096+192+124) == 1,
                  "two devices and FileMgr state")
        self.finishing = False
        self.running_dma = True
        self.code = self.device_code
        for _ in range(1050):
            v.require(self.load(CURRENT) == IDLE and self.load(FQUEUE) == FILE_THREAD
                      and self.load(FQUEUE+16) == 2000 and self.load(HEAD) == TWO+40,
                      "empty file receive")
            self.advance_clock()
            v.require(self.load(CURRENT) == TWO, "unexpected worker")
            pc = self.execute_slice(self.start_task(TWO), END)
            if pc == END:
                self.after = True
                v.require(self.execute_slice(END | 1) == SWITCH, "worker sleep")
                self.save_worker()
                return
            v.require(pc == SWITCH, "sampling wait")
            self.save_worker()
        raise AssertionError("sweep limit")

    def check_result(self):
        combined = self.profile == "combined"
        endings = [(2623, 0, 1, 38)] if combined else [(5722, 4, 1, 20), (11114, 0, 0, 38)]
        v.require(self.endings == endings and self.now == endings[-1][0] and len(self.posts) == 2
                  and self.load(COUNT) == int(combined) and self.load(TIMER) == (0xffffffff if combined else 49)
                  and [t for pc, t in self.timers if pc == ARM_TIMER and t >= self.posts[-1][0]]
                  == ([] if combined else [11114]), "activity at idle")
        v.require(self.load(CURRENT) == IDLE and not self.load(HEAD) and self.next_irq is None
                  and self.load(FQUEUE) == FILE_THREAD and self.load(FQUEUE+16) == 2000
                  and self.load(EVENT+24) == TWO and not self.load(EVENT+32)
                  and self.load(SECOND+16) == 32 and self.load(SECOND+60) == 32+(32 << 16),
                  "three blocked tasks")
        self.check_original()


def main(out, rom):
    data = bundle(out, rom, verify_v33)
    packets = stock(data[0])
    runs = 0
    for name, times in CASES.items():
        for r in run_pair(Resume, data, packets, name, times):
            runs += 1
        print("PASS:", name, "2 starts, file receive ms", r.posts[-1][0], "idle ms", r.now,
              "count", r.load(COUNT))
    v.require(runs == 4, "file coverage")
    print("PASS: 4 starts, 8 device records, 4 empty receives and 6 complete sweeps")
    print("LIMIT: supplied device and property services, timing and block data. No physical media.")


if __name__ == "__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))
