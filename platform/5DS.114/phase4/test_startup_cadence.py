# SPDX-License-Identifier: GPL-2.0-or-later
"""V60. Test the GPIO delay and coincident deadlines with both controller setups."""
from pathlib import Path
import sys

from unicorn import UC_HOOK_MEM_WRITE
from unicorn.arm_const import UC_ARM_REG_PC

from test_services import REGS, STOP
from test_startup_fpga import GPIO
from test_startup_workers import (BASE, CURRENT, EVENT, EXTRA, FILE_THREAD, FLAG,
                                  FOLLOW, HEAD, IDLE, INIT, MORE, ONE, PORT, POSTER, RETURN,
                                  SEM, SLOT, SWITCH, TWO, Workers, bundle, run_pair, stock, v, verify_v33)

PINS, ENGINE = 0xfe3ddcc2, 0xfe3ddd88
# Identical controller latency for the complete schedule. Only the
# supplied GPIO reading or service order at a tie changes within a pair.
CASES = {"immediate": 39, "midpoint": 39, "timer": 45, "irq": 45}


class Cadence(Workers):
    def init_objects(self):
        super().init_objects()
        self.code.extend([(PINS, 0xfe3dde32), (0xfe4c3f5c, 0xfe4c3f60)])
        del self.supplied[PINS], self.supplied[ENGINE]
        self.store(GPIO, 0)
        self.reads, self.sleeps, self.engines, self.ties = [], [], [], []
        self.settings = None
        self.observer = self.cpu.hook_add(UC_HOOK_MEM_WRITE, self.record_setting, begin=PORT, end=PORT+255)

    def record_setting(self, cpu, kind, addr, size, value, data):
        if self.settings is not None:
            self.settings.append((addr-PORT, size, value))

    def execute_slice(self, entry, stop=STOP):
        if entry == 0xfe0ee853 and self.profile == "midpoint":
            self.cpu.emu_start(entry, stop, count=600000)
            pc = self.cpu.reg_read(UC_ARM_REG_PC)
            v.require(pc == SWITCH and not self.pending, "midpoint sleep")
            return pc
        return super().execute_slice(entry, stop)

    def step(self, cpu, pc, size, data):
        if self.running_dma and not self.reporting:
            if pc == INIT:
                self.reads.append(0)
            if pc == 0xfe4c3f60 and cpu.reg_read(REGS[0]) == GPIO:
                self.reads[-1] += 1
                if self.later or self.profile != "midpoint" or self.reads[-1] == 20000:
                    self.store(GPIO, 1 << 16)
            if pc == 0xfe3e05f0:
                self.sleeps.append((self.now, self.reads[-1], cpu.reg_read(REGS[0])))
            if pc == ENGINE:
                self.settings = []
            if pc == 0xfe3e0646:
                self.engines.append((self.now, self.settings))
                self.settings = None
            if pc == FOLLOW and not self.later:
                self.sweeps.append((self.now, self.load(CURRENT)))
                return
        super().step(cpu, pc, size, data)

    def advance_clock(self):
        if not self.later or self.profile not in ("timer", "irq"):
            return super().advance_clock()
        head = self.load(HEAD)
        due = self.load(head+12)*1000 + self.load(head+16)//1000000
        self.ties.append((self.now, due, self.next_irq))
        v.require(head == POSTER+40 and due == 1045 and len(self.ties) <= 2, "timer order")
        self.now = 1045
        # Let the scheduler run between these two same-time inputs.
        if len(self.ties) == 1 and self.profile == "irq":
            self.next_irq = None
            self.store(PORT+16, 1)
            self.interrupt(270)
            self.interrupts += 1
        else:
            self.inject(0x80001bbf, 1, 45000000)
        self.inject(0x80000a97)

    def verify_stop(self):
        start = 100 if self.profile == "midpoint" else 0
        ms = self.latencies[0]
        v.require(self.finishes == [start+i*ms for i in range(3, 22)]
                  and self.interrupts == 21 and self.reads == [20000 if start else 1]
                  and self.sleeps == ([(0, 20000, 100)] if start else []), "readiness timing")
        if self.profile == "immediate":
            v.require((self.now, self.take, self.wait, self.next_irq) == (919, 9, 0, 958)
                      and self.sweeps == [(919, ONE)], "early completion")
        else:
            v.require((self.now, self.take, self.wait, self.next_irq) == (1000, None, 9, None)
                      and self.load(SLOT+72) == POSTER and self.load(EVENT) == ONE, "late completion")
        self.device_code = [*self.code, *EXTRA, *MORE]

    def check_waiters(self):
        midpoint = self.profile == "midpoint"
        read = self.profile == "irq"
        t = 1019 if midpoint else 1045
        first = (1045, 0xb000001) if read else (1000, 0xa011101)
        due = 1039 if midpoint else 1090 if read else 1045
        ties = [] if midpoint else [(1000, 1045, 1045)]
        if read:
            ties.append((1045, 1045, 1090))
        handle = self.load(BASE+4)
        v.require(self.ties == ties and self.joint == due and self.now == t
                  and self.calls[-2:] == [(first[0], FILE_THREAD, first[1], handle),
                                         (t, TWO, 0x7000101, handle)]
                  and self.sweeps == [(t, 19, 1)] and self.reads[-1] == 1, "overlapping starts")
        v.require(self.load(CURRENT) == IDLE and self.load(SEM) == FILE_THREAD
                  and self.load(SEM+4) == TWO and self.load(EVENT) == ONE, "queued waiters")
        self.check_registration()

    def proceed(self):
        v.require(self.cpu.reg_read(UC_ARM_REG_PC) == INIT and self.load(CURRENT) == FILE_THREAD
                  and not self.pending, "drive entry")
        self.in_constructor = False
        self.running_dma = self.later = True
        self.code = self.device_code
        early = self.profile == "immediate"
        if early:
            v.require(self.execute_slice(INIT | 1, RETURN) == RETURN and self.load(FLAG)
                      and self.reads == [1, 0] and self.starts == [ONE], "skip second setup")
            self.check_lines(1)
        else:
            self.schedule()
            v.require(self.joint is not None, "missing joint wait")
        self.cpu.hook_del(self.observer)
        v.require(self.guard == [(0, POSTER, 0), (919 if early else 1000, FILE_THREAD, int(early))],
                  "guard timing")
        start, settings = self.engines[0]
        v.require(start == (100 if self.profile == "midpoint" else 0)
                  and len(settings) == 21 and settings[:3] == [(0, 4, 0), (4, 4, 1), (8, 4, 241)]
                  and self.engines == ([(start, settings)] if early else [(start, settings), (1000, settings)]),
                  "controller programming")


def main(out, rom):
    data = bundle(out, rom, verify_v33)
    packets = stock(data[0])
    starts = setups = joint = 0
    for name, ms in CASES.items():
        for r in run_pair(Cadence, data, packets, name, (ms, 0, ms, ms)):
            starts += 1
            setups += len(r.engines)
            joint += int(r.joint is not None)
        print("PASS:", name, "2 starts, GPIO reads", r.reads, "cleanup", r.guard[1][0],
              "first sampling ms", r.sweeps[0][0], "joint wait", r.joint)
    v.require((starts, setups, joint) == (8, 14, 6), "cadence coverage")
    print("PASS: 8 starts, 14 controller setups, 6 joint waits and 2 skipped setups")
    print("LIMIT: supplied readiness, controller latency and same-time ordering. No physical clock.")


if __name__ == "__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))
