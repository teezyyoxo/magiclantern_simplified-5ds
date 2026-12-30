# SPDX-License-Identifier: GPL-2.0-or-later
"""V65. Connect USB sender and worker using the native queue and semaphore code."""
from gc import collect
from pathlib import Path
import sys

from unicorn.arm_const import (UC_ARM_REG_CPSR, UC_ARM_REG_LR, UC_ARM_REG_PC, UC_ARM_REG_R4,
                               UC_ARM_REG_SP)

from test_startup_concurrent import Q, SLOT
from test_startup_mode_source import ALLOC, FINISH, FLAG, SELECT, SEND, TAKE
from test_startup_signal_callers import (ARM_TIMER, CANCEL, CASES, COUNT, CURRENT, DEC, HELD, INC, MODE,
                                         PREPARE, REGS, SLEEP, SP, STOP, SWITCH, TIMER, WORK, Callers,
                                         bundle, run_pair, stock, v, verify_v33)
from test_startup_usb_dispatch import DRIVER, FREE, GIVE, MSG, NEXT, RECEIVE, SIGNAL
from test_startup_worker_events import CLEAR, HEAD, IDLE, TWO, WAIT, WAKE
from test_startup_usb_status import ACCESS, NATIVE, PIN, STATUS, services
from test_startup_workers import words

LOCK, DONE, QUEUE = SLOT+18*24, SLOT+19*24, Q+58*44
RING, WORK_SP = MSG+1024, MSG+8192
CREATE_SEM = 0xfe3f43f8
SEND_RETURN, WATCH = 0xfe49d0a4, 0x9e7c
CODE = [(0xfe2db0a6, 0xfe2db110), (0xfe2db1b6, 0xfe2db234), (0xfe49dd5c, 0xfe49dd62),
        (0xfe31162a, 0xfe31162e), (0xfe49d5f0, 0xfe49d60e), (0xfe310ec2, 0xfe310f3c),
        (0xfe3dd880, 0xfe3dd88e), (0xfe49d8e4, 0xfe49d98c),
        (0xfe49dcc8, 0xfe49dcce), (0xfe49d088, 0xfe49d0c4), (0xfe49cebc, 0xfe49cf16),
        (0xfe49d34a, 0xfe49d5b0), (0xfe49cdfa, 0xfe49cebc), (0xfe49c67c, STATUS),
        (0xfe310f88, 0xfe310fa8), (0xfe49dc4c, 0xfe49dc9a), (0x22d2, 0x22ec), *NATIVE,
        *((a, a+4) for a in (CREATE_SEM, SIGNAL, TAKE, RECEIVE))]


class Joined(Callers):
    boundary = None
    linking = False

    def step(self, cpu, pc, size, data):
        if self.linking:
            if pc == self.boundary:
                cpu.emu_stop()
                return
            arg, second, third = (cpu.reg_read(r) for r in REGS[:3])
            if pc == 0xfe49ce00:
                self.store(CURRENT+4, 1)
            if pc == STATUS:
                return
            if pc in (SEND, RECEIVE, SIGNAL, GIVE, TAKE):
                self.actions.append((pc, arg, second if pc == TAKE else None))
            if pc in (0xfe49d91e, 0xfe49d948, 0xfe49dc70):
                self.results.append((pc, arg, self.load(DONE+8)))
            if pc == ARM_TIMER and arg == 15000:
                v.require(second == third == 0xfe2db08f and not cpu.reg_read(REGS[3]), "callback")
                self.callbacks.append((pc, self.load(MODE)))
                result = 59
            elif pc == CANCEL and arg == 59:
                self.callbacks.append((pc, self.load(MODE)))
                result = 0
            elif pc in (0xfe4187e4, 0xfe39f326, 0xfe39f34a, 0xfe3f3e0c, 0xfe4172f4, 0xfe418044,
                        0xfe3d8626, 0xfe4c3f74, 0xfe4c3fc4, 0xfe323e6c, 0xfe3244e8, 0xfe324536):
                result = 0
            elif pc in (PIN, ACCESS):
                dest, args, result = next(self.inputs)
                v.require(pc == dest and (arg, second, third)[:len(args)] == args, "status services")
            elif pc == ALLOC:
                v.require(arg == 12, "message allocation")
                result = MSG
            elif pc == FREE:
                v.require(arg == MSG, "message release")
                self.frees.append(self.load(MSG))
                cpu.mem_write(MSG, bytes([0xa5])*12)
                result = 0
            elif pc == 0x1b90:
                v.require(arg == 40, "queue capacity")
                result = RING
            elif pc in (FINISH, 0xfe3f4370, 0xfe49c8da):
                self.other.append((pc, self.load(DRIVER)))
                result = 0
            else:
                return super().step(cpu, pc, size, data)
            cpu.reg_write(REGS[0], result)
            cpu.reg_write(UC_ARM_REG_PC, cpu.reg_read(UC_ARM_REG_LR))
            return
        super().step(cpu, pc, size, data)

    def setup_driver(self):
        self.code.extend(CODE)
        cpu = self.cpu
        cpu.mem_map(MSG, 8192)
        if not any(lo <= DRIVER <= hi for lo, hi, _ in cpu.mem_regions()):
            cpu.mem_map(0xa000, 4096)
        # Extend the sparse startup tables with unused records after both DMA groups.
        # No further allocation is expected from these two pools.
        for table, count, base, last, first, stride, mark in (
                (0x5d38, 0x46b4, SLOT, 20, LOCK, 24, 0xff0000),
                (0x5d50, 0x46bc, Q, 59, QUEUE, 44, 255)):
            v.require(self.load(table) == base, "object table")
            tail = base+(last-1)*stride
            v.require(not any(cpu.mem_read(first, tail+stride-first)), "free record space")
            self.store(count, last)
            cpu.mem_write(table+4, words(first, tail))
            for p in range(first, tail+1, stride):
                cpu.mem_write(p, words(0 if p == first else p-stride, 0 if p == tail else p+stride))
                self.store(p+stride-4, mark)
        cpu.reg_write(UC_ARM_REG_CPSR, 0x73)
        cpu.reg_write(UC_ARM_REG_SP, SP)
        cpu.reg_write(UC_ARM_REG_R4, DRIVER)
        self.slice(0xfe49d5f1, 0xfe49d60e)
        self.lock, self.done, self.queue = (self.load(DRIVER+i) for i in (16, 20, 24))
        v.require(self.load(LOCK+8) == 1 and not self.load(DONE+8)
                  and self.load(QUEUE+16) == 10, "created objects")
        for offset, word in ((0, 0), (12, 1), (28, 7), (44, 0), (48, RING), (56, 0), (68, 0)):
            self.store(DRIVER+offset, word)
        self.store(SELECT+16, 1)
        self.store(SELECT+12, 0)
        self.driver = None
        self.slot = 0

    def slice(self, start, end):
        self.boundary = end
        v.require(self.execute_slice(start, end) == end, "USB boundary")
        self.boundary = None

    def enter(self, entry, arg=0):
        cpu = self.cpu
        cpu.reg_write(UC_ARM_REG_CPSR, 0x73)
        cpu.reg_write(UC_ARM_REG_SP, SP)
        cpu.reg_write(UC_ARM_REG_LR, STOP | 1)
        cpu.reg_write(REGS[0], arg)
        self.slice(entry, SEND_RETURN)

    def dispatch(self, item, stop=STOP):
        cpu = self.cpu
        slot = self.slot % 10
        v.require(self.load(MSG) == item and not self.load(MSG+4) and not self.load(MSG+8)
                  and self.load(LOCK+8) == int(item == 27)
                  and not self.load(DONE+8) and self.load(QUEUE+16) == 0x1000a
                  and self.load(RING+slot*4) == MSG, "queued envelope")
        self.slot += 1
        # Explicit schedule. Switch stacks after the send, run one turn
        # of the worker and return before the sender takes the completion.
        saved = cpu.context_save()
        if self.driver is None:
            cpu.reg_write(UC_ARM_REG_SP, WORK_SP)
            start = 0xfe49d34b
        else:
            cpu.context_restore(self.driver)
            self.slice(NEXT | 1, 0xfe49d358)
            start = 0xfe49d359
        self.slice(start, NEXT)
        self.driver = cpu.context_save()
        v.require(self.load(QUEUE+16) == 10 and self.load(DONE+8) == 1
                  and self.load(LOCK+8) == int(item != 25), "worker completion")
        if item == 24:
            self.store(CURRENT+4, 0)
            self.inject(0x80000a97)
            v.require(self.load(CURRENT) == TWO and self.execute_slice(self.start_task(TWO)) == SWITCH,
                      "current DMA worker")
            self.save_worker()
        cpu.context_restore(saved)
        self.slice(SEND_RETURN | 1, 0xfe49d0c2)
        self.slice(0xfe49d0c3, stop)
        v.require(not self.load(DONE+8) and self.load(LOCK+8) == 1, "completion consumption")

    def pair(self, mode):
        self.actions, self.other, self.posts16, self.worker = [], [], [], []
        self.logs, self.steps, self.frees, self.callbacks, self.results = [], [], [], [], []
        self.linking = True
        if mode == 1:
            self.setup_driver()
        target = 1 if mode == 1 else 2
        replies = (0, 0, 0, 2) if mode is None else (target,)
        self.inputs = iter([*services(replies), *(services(()) if target == 1 else [])])
        self.now += 1
        count = self.load(COUNT)
        before, timers = len(self.counts), len(self.timers)
        self.was_armed = self.load(TIMER) != 0xffffffff
        self.enter(0xfe2db0a7)
        self.dispatch(24, SEND_RETURN if target == 1 else STOP)
        if target == 1:
            self.dispatch(27)
        v.require(self.load(DRIVER+56) == self.load(FLAG) == 1 and self.load(WATCH) == 59
                  and self.load(MODE) == self.load(DRIVER+28) == target, "mode and callback")
        self.enter(0xfe2db1e9, 1)
        self.dispatch(25)
        self.linking = False
        self.check_exchange(target, count, before, timers)

    def check_exchange(self, target, count, before, timers):
        waiting = (TAKE, self.lock, 180000)
        send = [(SEND, self.queue, None), (RECEIVE, self.queue, None)]
        complete = (GIVE, self.done, None)
        release = (SIGNAL, self.lock, None)
        take = (TAKE, self.done, 15000)
        expected = [waiting, *send, complete, release, take]
        items, returns = [24], [0xfe49d91e]
        if target == 1:
            items.append(27)
            returns.append(0xfe49d948)
            expected.extend([*send, complete, take])
        expected.extend([release, waiting, *send, (SIGNAL, self.done, None),
                         (TAKE, self.done, 10000), (GIVE, self.lock, None)])
        v.require(self.actions == expected and self.frees == items+[25]
                  and self.results == [(pc, 0, 0) for pc in returns+[0xfe49dc70]],
                  "queue and completion order")
        controls = [(0xfe3f4370, target-1), (0xfe49c8da, target-1)]
        v.require(self.other == (controls if target == 1 else [(FINISH, 1), *controls, (FINISH, 0)])
                  and self.callbacks == [(ARM_TIMER, target), (CANCEL, target)]
                  and not any(self.load(p) for p in (DRIVER, DRIVER+56, FLAG, MODE, HELD))
                  and next(self.inputs, None) is None, "mode cleanup")
        v.require(self.steps == [(PREPARE, None, 0, 0), (WORK, None, 1, 0), (SLEEP, 20, 0, 1)]
                  and self.posts16 == [(self.live, 16, count+1, 0)]
                  and self.worker == [WAKE, CLEAR, WAIT], "worker handoff")
        v.require(self.counts[before:] == [(self.now, INC, count), (self.now, DEC, count+1)]
                  and self.timers[timers:] == ([(CANCEL, self.now)] if self.was_armed else [])
                  and self.load(TIMER) == 0xffffffff and self.load(COUNT) == count
                  and not self.load(HEAD) and self.load(CURRENT) == IDLE, "idle after cleanup")


def main(out, rom):
    data = bundle(out, rom, verify_v33)
    packets = stock(data[0])
    runs = 0
    for name, times in CASES.items():
        for r in run_pair(Joined, data, packets, name, times):
            runs += 1
        print("PASS:", name, "2 starts, final activity", r.load(COUNT))
        del r
        collect()
    v.require(runs == 4, "exchange coverage")
    print("PASS: 4 starts, 12 selections, 12 cleanups, 28 messages and 28 completion takes")
    print("LIMIT: explicit order, supplied devices and timer services. No USB hardware involved.")


if __name__ == "__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))
