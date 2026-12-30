# SPDX-License-Identifier: GPL-2.0-or-later
"""V126. Run command 22 after the client consumed the late setup signal."""
from unicorn.arm_const import UC_ARM_REG_LR, UC_ARM_REG_PC

from test_startup_usb_delayed_client import Returned
from test_startup_usb_enable_scan import ACCESS, ARM, INIT, ISR, SCAN, scan
from test_startup_usb_exchange import DONE, DRIVER, GIVE, MSG, QUEUE, REGS, RING
from test_startup_usb_scan_reply import exercise
from test_usb_replay import run, v


class Enable(Returned):
    scanning = False
    final_sample = 0

    def step(self, cpu, pc, size, data):
        if self.scanning and pc in (0xfe52a4cc, 0xfe3f4440, 0xfe3f4448, ARM):
            if pc == ARM:
                v.require([cpu.reg_read(reg) for reg in REGS[1:]] == [170, ISR+1, 0], "registration")
            self.setup_calls.append(pc)
            cpu.reg_write(REGS[0], 0)
            cpu.reg_write(UC_ARM_REG_PC, cpu.reg_read(UC_ARM_REG_LR))
            return
        super().step(cpu, pc, size, data)

    def drain_one(self, command, samples):
        v.require(self.load(QUEUE+16) == 0x1000a and self.load(MSG) == command, "one queued")
        earlier, self.frees = self.frees, []
        self.inputs = iter(samples)
        self.turn()
        released, self.frees = self.frees, earlier
        v.require(released == [command] and next(self.inputs, None) is None, "one worker turn")

    def enable_turn(self):
        for page in (0xd2050000, 0xd4013000):
            if not any(lo <= page <= hi for lo, hi, _ in self.cpu.mem_regions()):
                self.cpu.mem_map(page, 4096)
        self.code.extend([(INIT, 0xfe49ddf0), (SCAN, 0xfe49de54)])
        before, after = scan(0, self.final_sample)
        self.scanning, self.setup_calls = True, []
        prior = len(self.actions)
        self.drain_one(22, [item for item in before if item[0] == ACCESS])
        self.scanning = False
        v.require(self.setup_calls == [pc for pc, _, _ in before+after if pc not in (ACCESS, 0xfe3f4530, GIVE)]
                  and self.actions[prior:].count((GIVE, self.done, None)) == 1
                  and self.load(DONE+8) == self.load(DRIVER+8) == 1, "new completion")
        self.tokens_left = 1

    def consume_pair(self):
        super().consume_pair()
        self.enable_turn()
        if self.final_sample:
            v.require(self.load(QUEUE+16) == 0x1000a and self.load(RING+8) == MSG
                      and self.load(MSG) == 21, "notice queued")
        else:
            v.require(self.load(QUEUE+16) == 10 and self.client_posts == [3, 2, 2], "drained")


if __name__ == "__main__":
    run("v126", exercise, [Enable], "4 enables consumed setup signals and left 4 new completions")
