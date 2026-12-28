# SPDX-License-Identifier: GPL-2.0-or-later
"""V37. Test independent error paths with the 5DS.114 sequencer suspended."""
from collections import deque
from itertools import product
from pathlib import Path
import sys

from unicorn.arm_const import UC_ARM_REG_LR, UC_ARM_REG_PC, UC_ARM_REG_R0, UC_ARM_REG_SP

from test_startup_heap import StartupHeap
from test_startup_recovery import (Boundary, CURRENT, FAULTS, FIRST, FLAGS, LOG, OTHER, OWNER, PM,
                                   PM_TASK, Recovery, SECOND, SEQ, STACK, STAGE, STOP, TOP, bundle,
                                   stock, v, verify_v33, words)
from test_startup_suspend import RUN, RW

EXCEPTION, REBOOT = 0xfe25240a, 0xfe47f554
IDLE, THIRD, END = OTHER+84, RUN+8*0x1b, TOP+4096
WAIT, LOOP = 0xfe27da58, 0xfe252408
ERROR_KEY, ACTION_KEY = 0x80030002, 0x80030001
ACTIONS = ("reboot", "task", "irq")


class Stalled(Recovery):
    def initial_steps(self):
        steps = super().initial_steps()
        cpu = self.cpu
        # Run the registration that follows the assertion setup in ROM.
        # Preserve the initial panic handler slot.
        self.copy(0x44b8, 0xfeeaa720+0x44b8-0x4000, 12)
        v.require(cpu.mem_read(0x44b8, 12) == bytes(12), "unexpected initial panic route")
        self.code.extend([(0xfe0efa0c, 0xfe0efa12), (0xfe2523ce, 0xfe25244c),
                          (0xfe0ee872, 0xfe0eea2c), (0xfe0eeaf8, 0xfe0eeafa),
                          (0xfe0eef54, 0xfe0eef6a), (REBOOT, 0xfe47f570),
                          (0xfe3f4338, 0xfe3f433c), (0x80001434, 0x8000145a),
                          (0x80001548, 0x8000154c), (0x80006e2c, 0x80006e30),
                          (0xfe27da5a, 0xfe27da5c)])
        cpu.emu_start(0xfe0efa0d, 0xfe0efa12, count=20)
        v.require(cpu.reg_read(UC_ARM_REG_PC) == 0xfe0efa12 and
                  cpu.mem_read(0x44b8, 12) == words(0xfe2523cf, 0xfe0ee873, 0),
                  "wrong exception or panic callback")
        # A third runnable task can take over if the second one suspends.
        # Supply a saved frame at the DryOS idle tail after initialization.
        cpu.mem_map(TOP, 4096, RW)
        cpu.mem_map(0x1b000, 4096, RW)
        v.require(cpu.mem_read(0x800015d4, 5) == b"idle\0" and
                  self.load(0x800015cc) == 0x80001501, "idle task descriptor")
        cpu.mem_write(THIRD, words(IDLE, IDLE))
        self.store(IDLE+8, 0x1b)
        self.store(IDLE+48, IDLE)
        self.store(IDLE+64, 2)
        self.store(IDLE+80, END-64)
        cpu.mem_write(END-8, words(0x80001549, 0x73))
        self.requested, self.registered = [], False
        return steps

    def step(self, cpu, pc, size, data):
        if pc == 0xfe0eff64:
            self.registered = True
        if pc == 0xfe465ce2:
            self.requested.append(cpu.reg_read(UC_ARM_REG_R0))
        super().step(cpu, pc, size, data)

    def attempt(self, action):
        cpu = self.cpu
        self.parked()
        saved = self.load(OWNER+80)
        frame = bytes(cpu.mem_read(saved, STACK-saved))
        v.require(not self.registered and self.requested == [ERROR_KEY] and not self.load(0x4530),
                  "diagnostic owner already registered or called")
        # Each control runs separately on the other task's stack. Never
        # ask DryOS to resume the startup task or deliver a physical reset.
        irq = action == "irq"
        if action == "reboot":
            entry = REBOOT
            request = PM+0xa00
            steps = [(LOG, (0x83, 3, 0xfe47f790), 0), (0xfe3f4510, (16,), request)]
            if self.failure != "manager":
                handle = 0 if self.clear else 5 if self.failure == "task" else PM_TASK
                steps += [(0xfe3f4528, (request+12, None, 4), self.copy),
                          (STAGE, (handle, PM, 6, request, 16), 5)]
        else:
            entry = EXCEPTION
            # The exception record and task lookup are synthetic. Retain
            # the guard set by the original nested assertion.
            cpu.reg_write(UC_ARM_REG_R0, 1)
            if irq:
                self.store(0x44d0, 1)
                self.store(CURRENT+4, 1)
                steps = [(0xfe3f4308, (), 0xffffffff), (LOG, (0x8b, 0x16), 0),
                         *[(0x80002f3c, (0xfe0f7817, 0), 0)]*22,
                         (0x80002f3c, (0xfe0f7817, 0, 0xfe2525c0), 0)]
            else:
                steps = [(0xfe3f4308, (), 1), (0xfe3f4308, (), 1),
                         (0xfe3f4438, (2, None), 0), (LOG, (0x8b, 0x16), 0),
                         *[(0xfe465788, (), 0)]*22]
        self.pending = deque(steps)
        cpu.reg_write(UC_ARM_REG_LR, STOP | 1)
        cpu.emu_start(entry | 1, LOOP if irq else WAIT, count=6000)
        v.require(not self.pending and self.load(OWNER+80) == saved and
                  cpu.mem_read(saved, STACK-saved) == frame and cpu.mem_read(FIRST, 8) == bytes(8)
                  and cpu.mem_read(OWNER+73, 1) == b"\x02" and not self.registered,
                  "suspended task changed")
        self.no_progress()
        if irq:
            v.require(cpu.reg_read(UC_ARM_REG_PC) == LOOP and self.load(CURRENT) == OTHER
                      and not self.load(0x44c0), "expected default panic")
            cpu.emu_start(LOOP | 1, STOP, count=8)
            v.require(cpu.reg_read(UC_ARM_REG_PC) == LOOP, "panic fallthrough")
        else:
            v.require(cpu.reg_read(UC_ARM_REG_PC) == WAIT and self.load(CURRENT) == IDLE and
                      cpu.reg_read(UC_ARM_REG_SP) == END and self.load(CURRENT+12) == THIRD and
                      cpu.mem_read(SECOND, 8) == bytes(8) and cpu.mem_read(OTHER+73, 1) == b"\x02",
                      "second task did not suspend into idle")
            # Resume just after the wait as if an interrupt returned with
            # no new ready work. Do not simulate elapsed physical time.
            cpu.emu_start((WAIT+2) | 1, WAIT, count=5)
            v.require(cpu.reg_read(UC_ARM_REG_PC) == WAIT, "idle fallthrough")
        if action == "reboot":
            v.require(self.requested == [ERROR_KEY, 0x80010003] and
                      self.lines[-1] == (0x1f2 if self.failure == "manager" else 0x38)
                      and len(self.lines) == 3, "missing reboot request assertion")
        else:
            v.require(self.requested == [ERROR_KEY] and len(self.lines) == 2,
                      "unexpected exception diagnostic")


class Observed(Exception):
    pass


class Installed(StartupHeap):
    def notify_manager(self):
        # In a successful stage zero, use the registered error callback
        # from the property owner. Inject the diagnostic value directly.
        pm = self.manager_addr
        record = self.next_block-84
        owner = self.load(record+24)
        callback = self.load(owner+12)
        v.require(self.load(record) == ERROR_KEY and callback == 0xfe0efd21
                  and not self.load(0x4530), "missing error registration")
        self.code.extend([(0xfe0efd20, 0xfe0efdac), (0xfe0ef69e, 0xfe0ef6a0),
                          (0xfe0ef286, 0xfe0ef288), (0xfe465ce2, 0xfe465d3e)])
        value, request = PM+0x900, PM+0xa00
        self.store(value, 29)
        log = (LOG, (0x8b, 0x16), 0)
        v.require(self.cpu.mem_read(0xfe0f0120, 6) == b"ABORT\0", "startup error label")
        self.call(callback, (ERROR_KEY, value, 4), None, log,
                  (LOG, (0x8b, 0x16, 0xfe0f0134, 0x65, 0xfe0f0120), 0),
                  (0xfe3f4510, (14,), request), (0xfe3f4528, (request+12, None, 2), self.copy),
                  (STAGE, (PM_TASK, pm, 6, request, 14), 0))
        v.require(self.cpu.mem_read(request, 14) == words(1, ACTION_KEY, 2)+b"\x65\x01"
                  and self.load(0x4530) == 29, "wrong startup error translation")
        self.store(value, 5)
        self.call(callback, (ERROR_KEY, value, 4), None, log)
        v.require(self.load(0x4530) == 29 and not self.posts and self.load(SEQ+32) == 0x208,
                  "overwritten startup error")
        raise Observed


def main(out, rom):
    data = bundle(out, rom, verify_v33)
    packets = stock(data[0])
    runs = controls = 0
    for fault, thumb, ten, action in product(FAULTS, FLAGS, FLAGS, ACTIONS):
        for zero in ((False,) if fault == "manager" else FLAGS):
            class Probe(Stalled):
                failure, ten_first, clear = fault, ten, zero

            r = Probe.__new__(Probe)
            try:
                r.__init__(data, packets, thumb, 0, True)
            except Boundary:
                r.attempt(action)
            else:
                raise AssertionError("missing nested suspension")
            runs += 1
            print("PASS:", fault, thumb, ten, zero, action)
    for thumb, pool, ten in product(FLAGS, repeat=3):
        try:
            Installed(data, packets, thumb, pool, ten, 0, "last")
        except Observed:
            controls += 1
        else:
            raise AssertionError("missing registered control")
    v.require((runs, controls) == (60, 8), "reset coverage")
    print("PASS: 20 reboot requests, 20 task exceptions, 20 IRQ exceptions, 8 registered controls")
    print("LIMIT: supplied requests, tasks and exception state. No hardware watchdog or reset modeled.")


if __name__ == "__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))
