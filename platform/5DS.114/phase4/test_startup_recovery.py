# SPDX-License-Identifier: GPL-2.0-or-later
"""V36. Follow external resume controls past the nested 5DS.114 assertion."""
from collections import deque
from itertools import product
from pathlib import Path
import sys

from unicorn.arm_const import (UC_ARM_REG_LR, UC_ARM_REG_PC, UC_ARM_REG_R0, UC_ARM_REG_R1,
                               UC_ARM_REG_SP)

from test_services import STACK, STOP
from test_startup_assert import LOG, PM, PM_TASK, STAGE
from test_startup_suspend import (Boundary, CURRENT, DIAGNOSTIC, FAULTS, FIRST, FLAGS, OTHER,
                                  OWNER, RETURN, SECOND, SEQ, Suspended, TASK, TOP, bundle,
                                  stock, v, verify_v33, words)

ACTIVATE = 0xfe3f41f8
MISSING = 0xfe465d36


class Recovery(Suspended):
    def parked(self):
        cpu = self.cpu
        saved = self.load(OWNER+80)
        v.require(not self.pending and cpu.reg_read(UC_ARM_REG_SP) == TOP and
                  self.load(CURRENT) == OTHER and self.load(CURRENT+12) == SECOND and
                  cpu.mem_read(FIRST, 8) == bytes(8) and self.load(SECOND) == OTHER and
                  cpu.mem_read(OWNER+73, 1) == b"\x02" and STACK-0x2800 <= saved < STACK-64
                  and self.load(saved+56) == 0xfe27d9c4, "sequencer did not stay suspended")
        self.no_progress()

    def no_progress(self):
        v.require(self.load(0x4548) == 1 and not self.posts and self.load(SEQ+28) == 1 and
                  self.load(SEQ+32) == 0x208 and not self.load(0x4914) and not self.load(0x4934)
                  and not self.load(0x4bb0) and not self.load(self.s["lifecycle"]),
                  "unexpected recovery")

    def other_task(self):
        # Keep the sequencer's actual stack untouched. Activate only the
        # currently running task via its even task handle (index one).
        cpu = self.cpu
        self.parked()
        saved = self.load(OWNER+80)
        frame = bytes(cpu.mem_read(saved, STACK-saved))
        cpu.reg_write(UC_ARM_REG_R0, 2)
        cpu.reg_write(UC_ARM_REG_LR, STOP | 1)
        cpu.emu_start(ACTIVATE, STOP, count=1000)
        v.require(cpu.reg_read(UC_ARM_REG_PC) == STOP and not cpu.reg_read(UC_ARM_REG_R0)
                  and self.load(OWNER+80) == saved and cpu.mem_read(saved, STACK-saved) == frame,
                  "unrelated activation affected sequencer")
        self.parked()

    def continue_handler(self, *services, stop=STOP):
        # The same handler epilogue can already be translated after the
        # first activation. Also stop on its instruction hook on re-entry.
        self.stop_at = RETURN
        self.resume_control(ACTIVATE, TASK)
        self.stop_at = None
        self.pending = deque(services)
        self.cpu.emu_start(RETURN | 1, stop, count=2500)
        v.require(self.cpu.reg_read(UC_ARM_REG_PC) == stop and not self.pending,
                  "wrong handler exit")
        if stop == STOP:
            # The caller's activation returns only after the sequencer
            # suspends itself again and DryOS restores the other task.
            v.require(not self.cpu.reg_read(UC_ARM_REG_R0), "activation status")
            self.parked()

    def follow(self):
        self.code.extend([(ACTIVATE, ACTIVATE+4), (0x2138, 0x2164), (0x1c90, 0x1c94),
                          (0xfe0eefe6, 0xfe0ef026)])
        self.other_task()
        if self.failure == "manager":
            self.continue_handler((0xfe3f4528, (DIAGNOSTIC+12, None, 4), self.copy), stop=MISSING)
            # Never treat the vector page as a manager object.
            v.require(self.lines == [0x2da, 0x1f2] and not self.load(0x511c) and
                      not self.cpu.reg_read(UC_ARM_REG_R1) and self.load(CURRENT) == OWNER and
                      self.cpu.mem_read(DIAGNOSTIC, 16) == words(1, 0x80030002, 4, 29),
                      "missing manager boundary")
            self.no_progress()
            return

        # Timestamp, formatting, log and diagnostic output are service
        # boundaries. No persistent operation is performed.
        self.continue_handler((0xfe52ba7a, (None,), 0), (0xfe595676, (None, None), 0),
                              (LOG, (0x8b, 6), 0), (0xfe3f4130, (12, 0xfdfa0000, 2, 0x20000), 0))
        v.require(self.lines == [0x38]*2, "outer suspension was a new assertion")
        self.other_task()
        # A second targeted activation returns to stage zero. Keep the
        # original manager send failure when it tries its next message.
        handle = 0 if self.clear else 5 if self.failure == "task" else PM_TASK
        packet = PM+0x800
        self.continue_handler((0xfe3f4510, (32,), packet),
                              (0xfe3f4528, (packet+28, 0x4530, 4), self.copy),
                              (STAGE, (handle, PM, 0, packet, 32), 5))
        v.require(self.lines == [0x38]*3 and self.load(packet) == 0x80030002,
                  "missing subsequent manager assertion")


def main(out, rom):
    data = bundle(out, rom, verify_v33)
    packets = stock(data[0])
    missing = repeated = 0
    for fault, thumb, ten in product(FAULTS, FLAGS, FLAGS):
        for zero in ((False,) if fault == "manager" else FLAGS):
            class Probe(Recovery):
                failure, ten_first, clear = fault, ten, zero

            r = Probe.__new__(Probe)
            try:
                r.__init__(data, packets, thumb, 0, True)
            except Boundary:
                r.follow()
            else:
                raise AssertionError("missing nested suspension")
            missing += fault == "manager"
            repeated += fault != "manager"
            print("PASS:", fault, thumb, ten, zero, "stopped before read" if fault == "manager"
                  else "suspended twice more")
    v.require((missing, repeated) == (4, 16), "recovery coverage")
    print("PASS: 4 missing managers, 16 outer suspensions, 16 more after the next failed send")
    print("LIMIT: forced activations, synthetic tasks and persistent failure. No automatic wake shown.")


if __name__ == "__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))
