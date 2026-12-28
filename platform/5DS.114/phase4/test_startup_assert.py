# SPDX-License-Identifier: GPL-2.0-or-later
"""V34. Follow V32's two stage-zero assertions through the registered handler."""
from itertools import product
from pathlib import Path
import sys

from unicorn import UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_PC, UC_ARM_REG_R2

from test_manager_failure import (ASSERT, Beyond, Boundary, FAULTS, FLAGS, LOG, PM,
                                  PM_TASK, SEQ, STAGE, bundle, stock, v)
from test_v10 import RW, words
import verify_v33

TASK = 0x140  # the sequencer task handle supplied by Ordered
DIAGNOSTIC = PM+0x900


class RegisteredAssertion(Beyond):
    def signal(self, mask):
        if mask == 0x110:
            cpu = self.cpu
            # The slot starts empty. Execute the registration just after
            # Canon creates the startup sequencer, before the constructor.
            cpu.mem_map(0xb000, 4096, RW)
            for addr in (0x44d0, 0x5c78, 0xbcd0):
                self.copy(addr, 0xfeeaa720+addr-0x4000, 4)
                v.require(not self.load(addr), "unexpected initialized context")
            self.code.extend([(0xfe0efa06, 0xfe0efa0c), (0xfe54d0a4, 0xfe54d0aa)])
            cpu.emu_start(0xfe0efa07, 0xfe0efa0c, count=20)
            v.require(cpu.reg_read(UC_ARM_REG_PC) == 0xfe0efa0c and
                      self.load(0x5c78) == 0xfe0eef6b and not self.load(0x4548),
                      "missing assertion handler")
            self.lines = []
            cpu.hook_add(UC_HOOK_CODE, self.observe_assert, begin=ASSERT, end=ASSERT)
        return super().signal(mask)

    def observe_assert(self, cpu, pc, size, unused):
        self.lines.append(cpu.reg_read(UC_ARM_REG_R2))

    def stop_task(self, index):
        v.require(index == TASK >> 1 and self.load(0x4548) == 1 and
                  self.load(SEQ+32) == 0x208 and not self.posts,
                  "unexpected task or startup progress during assertion")
        raise Boundary

    def initial_steps(self, *, accepted=False):
        steps = super().initial_steps()
        v.require(steps.pop()[0] == ASSERT, "missing original assertion")
        self.code.extend([(ASSERT, 0xfe54d092), (0xfe0eef6a, 0xfe0eefe6),
                          (0xfe0ef026, 0xfe0ef03a), (0xfe465ce2, 0xfe465d3e),
                          (0xfe3f4164, 0xfe3f4168), (0x1876, 0x1886),
                          (0xfe3f4200, 0xfe3f4204), (0x20ec, 0x2120),
                          (0x1c78, 0x1c7c)])
        # Model task-name lookup and logging only. The diagnostic property
        # submission is stock. Stop at the kernel entry, before scheduling.
        def name(task, ptr):
            self.store(ptr, self.load(0xfe741e48))
            return 0

        steps += [(0xfe3f4430, (), TASK), (0xfe3f4438, (TASK, None), name),
                  (0xfe465788, (), 0), *[(LOG, (0x8b, 6), 0)]*3,
                  (0xfe3f4510, (16,), DIAGNOSTIC)]
        if self.failure != "manager":
            handle = 0 if self.clear else 5 if self.failure == "task" else PM_TASK
            steps += [(0xfe3f4528, (DIAGNOSTIC+12, None, 4), self.copy),
                      (STAGE, (handle, PM, 6, DIAGNOSTIC, 16), 5)]
        return [*steps, (0xfe3f4430, (), TASK), (0x1c80, (), TASK >> 1),
                (0x80000d58, (TASK >> 1,), self.stop_task)]


def main(out, rom):
    data = bundle(out, rom, verify_v33)
    packets = stock(data[0])
    runs = 0
    for fault, thumb, ten in product(FAULTS, FLAGS, FLAGS):
        for zero in ((False,) if fault == "manager" else FLAGS):
            class Probe(RegisteredAssertion):
                failure, ten_first, clear = fault, ten, zero

            r = Probe.__new__(Probe)
            try:
                r.__init__(data, packets, thumb, 0, True)
            except Boundary:
                if fault == "manager":
                    v.require(r.lines == [0x2da, 0x1f2], "unexpected null-manager assertion")
                else:
                    v.require(r.lines == [0x38, 0x38] and
                              r.cpu.mem_read(DIAGNOSTIC, 16) == words(1, 0x80030002, 4, 29),
                              "unexpected failed diagnostic send")
                print("OBSERVED:", fault, thumb, ten, zero, [hex(x) for x in r.lines])
                runs += 1
            else:
                raise AssertionError("missing nested assertion")
    v.require(runs == 20, "incomplete assertion replay")
    print("PASS: 20 nested assertions stopped at the kernel task operation")
    print("LIMIT: failed services, diagnostic allocation and task identity modeled. No recovery claim.")


if __name__ == "__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))
