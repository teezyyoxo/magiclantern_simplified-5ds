# SPDX-License-Identifier: GPL-2.0-or-later
"""V60. Follow the installed drive callback and its activity pair after sampling."""
from pathlib import Path
import sys

from unicorn.arm_const import (UC_ARM_REG_CPSR, UC_ARM_REG_LR, UC_ARM_REG_PC,
                               UC_ARM_REG_R5, UC_ARM_REG_R6, UC_ARM_REG_SP)

from test_services import REGS, STACK, STOP, Replay
from test_startup_outstanding import (ARM_TIMER, CANCEL, CASES, COUNT, CURRENT, DEC, EVENT,
                                     FILE_THREAD, INC, SWITCH, TIMER, TWO, Outstanding,
                                     bundle, run_pair, stock, v, verify_v33)
from test_startup_workers import BASE, words

SLOT, SETTER, DISPATCH, HOOK = 0xa9fc, 0xfe516b2a, 0xfe516b30, 0xfe3ddc85
REG, SEND = 0xfe465c12, 0xfe3f4418
KEYS = (0x8000001d, 0x8000002a, 0x80050022, 0x80050011)
INDEX, TABLE, DRIVE = 0x365000, 0x365100, 0x365200
CALL, BACK = 0xfe493596, 0xfe4935a8
CODE = [(SETTER, DISPATCH+6), (HOOK-1, 0xfe3ddcc2), (REG, 0xfe465c76),
        (0xfe465a94, 0xfe465ab8), (CALL, BACK), (0xfe3f5118, 0xfe3f5154),
        (0xfe36348a, 0xfe3634fa), (0xfe36357e, 0xfe3635c8), (0xfe3627b8, 0xfe3627de),
        (0xfe4656d4, 0xfe465714), (0xfe46ebce, 0xfe46ebde)]


class DriveCallback(Outstanding):
    invoking = False

    def init_objects(self):
        super().init_objects()
        self.code = [(a, b) for a, b in self.code if not a <= SEND < b] + CODE
        del self.supplied[SETTER], self.supplied[REG]
        self.copy(SLOT, 0xfeeaa720+SLOT-0x4000, 4)
        self.setters, self.drive_packets, self.callback_trace = [], [], []

    def step(self, cpu, pc, size, data):
        if self.running_dma and not self.reporting:
            if pc == SEND:
                # Check the complete registration packet at the property
                # manager boundary. The host accepts it without dispatch.
                manager = self.load(0x511c)
                ptr = cpu.reg_read(REGS[3])
                expected = words(0xfe3e02af, 0, 0xfe3e02a7, 4, *KEYS)
                v.require(manager and cpu.mem_read(ptr, 32) == expected, "registration packet")
                self.drive_packets.append(ptr)
                self.pending.append((pc, (self.load(manager+4), manager, 3, ptr, 32), 0))
                return Replay.step(self, cpu, pc, size, data)
            if pc == SETTER:
                self.setters.append((self.load(SLOT), cpu.reg_read(REGS[0])))
            if self.invoking:
                if pc == BACK:
                    cpu.emu_stop()
                    return
                if pc in (DISPATCH, HOOK-1, 0xfe3ddc94, 0xfe3df886, 0xfe3ddc9c):
                    self.callback_trace.append((pc, cpu.reg_read(REGS[0]), self.load(COUNT),
                                                self.load(EVENT+32)))
                lr = cpu.reg_read(UC_ARM_REG_LR)
                if pc in (0xfe3f44e0, 0xfe3f4480) and 0xfe36348a <= lr < 0xfe3634fa:
                    # Only the fixture drive's lock is supplied. Use the
                    # native event, scheduler and task in the callback.
                    self.locks.append((pc, cpu.reg_read(REGS[0])))
                    cpu.reg_write(REGS[0], 0)
                    cpu.reg_write(UC_ARM_REG_PC, lr)
                    return
        super().step(cpu, pc, size, data)

    def check_drive(self):
        v.require(self.setters == [(0xfe516b29, HOOK), (HOOK, HOOK)] and self.load(SLOT) == HOOK,
                  "drive hook installation")
        v.require(len(set(self.drive_packets)) == len(self.drive_packets) == 2, "distinct packets")

    def check_result(self):
        super().check_result()
        self.check_drive()
        self.save_worker()
        cpu = self.cpu
        self.invoking = True
        # Enter the existing lookup and dispatch fragment with a supplied
        # file key, record and cleared output. Stop at its first return.
        cpu.mem_map(INDEX, 4096)
        self.store(0xa160, TABLE)
        self.store(TABLE, DRIVE)
        self.store(DRIVE, self.load(0xfe9f9f98))
        self.store(DRIVE+24, 0x852)
        cpu.mem_write(DRIVE+6, b"A\0")
        self.invoke(0)
        self.invoke(1 << 30)

    def invoke(self, key):
        cpu = self.cpu
        self.store(INDEX, key)
        cpu.reg_write(UC_ARM_REG_CPSR, 0x73)
        cpu.reg_write(UC_ARM_REG_SP, STACK-16384)
        cpu.reg_write(UC_ARM_REG_R5, 0)
        cpu.reg_write(UC_ARM_REG_R6, INDEX)
        self.store(STACK-16384+12, 0)
        self.callback_trace, self.locks = [], []
        n, j = len(self.counts), len(self.timers)
        before, timer = self.load(COUNT), self.load(TIMER)
        pc = self.execute_slice(CALL | 1, BACK)
        if key:
            v.require(pc == SWITCH and self.load(CURRENT) == TWO, "event wake")
            self.task_contexts[FILE_THREAD] = (cpu.context_save(), cpu.reg_read(UC_ARM_REG_LR))
            v.require(self.execute_slice(self.start_task(TWO)) == SWITCH
                      and self.load(CURRENT) == FILE_THREAD, "worker return")
            self.save_worker()
            pc = self.execute_slice(self.start_task(FILE_THREAD), BACK)
        self.check_sleep()
        v.require(pc == BACK and self.load(TIMER) == timer and self.load(COUNT) == before,
                  "callback return")
        letter = 65 if key else 0
        calls = [(DISPATCH, letter, before, 0), (HOOK-1, letter, before, 0)]
        locks, changes, timers = [], [], []
        if key:
            handle = self.load(BASE+24)
            calls.extend([(0xfe3ddc94, handle, before+1, 0), (0xfe3df886, handle, before+1, 16),
                          (0xfe3ddc9c, 0, before+1, 0)])
            locks = [(0xfe3f44e0, 0x852), (0xfe3f4480, 0x852)]
            changes = [(self.now, INC, before), (self.now, DEC, before+1)]
            if not before:
                timers = [(CANCEL, self.now), (ARM_TIMER, self.now)]
        v.require(self.callback_trace == calls and self.locks == locks, "drive delivery")
        v.require(self.counts[n:] == changes and self.timers[j:] == timers, "drive balance")


def main(out, rom):
    data = bundle(out, rom, verify_v33)
    packets = stock(data[0])
    runs = 0
    for name, times in CASES.items():
        for r in run_pair(DriveCallback, data, packets, name, times):
            runs += 1
        print("PASS:", name, "2 starts, count after drive A", r.load(COUNT))
    v.require(runs == 4, "drive coverage")
    print("PASS: 4 starts, 8 registration packets, 4 drive wakes and 4 empty lookups")
    print("LIMIT: supplied record, key, arrival and drive lock. Property sends end at acceptance.")


if __name__ == "__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))
