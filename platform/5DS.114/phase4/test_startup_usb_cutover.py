# SPDX-License-Identifier: GPL-2.0-or-later
"""V100. Queue a USB notice while the setup caller is already suspended."""
from unicorn.arm_const import UC_ARM_REG_LR, UC_ARM_REG_PC

from test_startup_usb_exchange import CURRENT, DONE, DRIVER, MSG, PIN, QUEUE, REGS, RING, STOP
from test_startup_usb_flag_timing import ISR, REPLY
from test_startup_usb_immediate import Immediate
from test_startup_usb_inflight import reply
from test_startup_usb_reschedule import exercise
from test_startup_usb_resume_sources import CALLBACKS, RECORD
from test_startup_usb_setup_inputs import REGISTERED
from test_startup_usb_setup_poll import LINE
from test_startup_usb_setup_send import read
from test_usb_replay import run, v


class Notice(Immediate):
    available = True
    posting = False
    reading = False

    def step(self, cpu, pc, size, data):
        if self.posting and pc in (0xfe3f4440, 0xfe3f3daa):
            if pc == 0xfe3f3daa:
                v.require(cpu.reg_read(REGS[0]) == 7, "interrupt state")
            self.irq.append(pc)
            result = 7 if pc == 0xfe3f4440 else 0
        elif self.reading and pc == LINE:
            result = REGISTERED
        else:
            return super().step(cpu, pc, size, data)
        cpu.reg_write(REGS[0], result)
        cpu.reg_write(UC_ARM_REG_PC, cpu.reg_read(UC_ARM_REG_LR))

    def finish_work(self):
        self.code.extend([(ISR, 0xfe49d236), (0xfe572108, 0xfe57211a)])
        # Use the callback and context observed at registration in V98.
        self.store(DRIVER+80, CALLBACKS[2])
        self.store(DRIVER+84, CALLBACKS[3])
        self.store(RECORD+60, 7)
        self.store(RECORD+44, 9)
        self.posting, self.irq = True, []
        v.require(self.inject(ISR+1) == STOP and self.irq == [0xfe3f4440, 0xfe3f3daa], "notice")
        self.posting = False
        v.require(self.load(QUEUE+16) == 0x1000a and self.load(RING+4) == MSG
                  and [self.load(MSG+i) for i in (0, 4, 8)] == [21, 0, 0]
                  and not self.load(self.row) and not self.load(DONE+8), "notice queued")
        super().finish_work()
        self.check_suspension()
        calls = [read(24, REPLY if self.available else 0)]
        if self.available:
            calls.extend([(PIN, (REGISTERED,), 1), read(24, REPLY), *reply((13, 0, 0, 0))])
        self.inputs = iter([*calls, read(29, 0)])
        self.reading = True
        # Keep the inherited setup release history separate from message 21.
        setup_releases, self.frees = self.frees, []
        self.turn()
        self.notice_releases, self.frees = self.frees, setup_releases
        self.reading = False
        v.require(self.load(QUEUE+16) == 10 and self.notice_releases == [21]
                  and next(self.inputs, None) is None, "notice consumed")
        expected = (0, 0) if self.available else (7, 9)
        v.require((self.load(RECORD+60), self.load(RECORD+44)) == expected
                  and not self.load(CURRENT+4), "callback effects")
        self.check_suspension()


class Withdrawn(Notice):
    available = False


if __name__ == "__main__":
    run("v100", exercise, [Notice, Withdrawn],
        "8 queued notices, 4 callback resets and 8 suspensions until explicit resume")
