# SPDX-License-Identifier: GPL-2.0-or-later
"""V58. Execute the named registration and dispatch path around a sampling sweep."""
from pathlib import Path
import sys

from unicorn.arm_const import UC_ARM_REG_LR

from test_services import REGS
from test_startup_resample import (CASES, COUNT, EVENT, FLAG, REGISTER, TRIGGER,
                                   Measured, Repeat, bundle, stock, v, verify_v33)

NAME, DISPATCH = 0xfe3e0558, 0xfe4658af
REGISTRY, TABLE = 0x5394, 0x351000
# Execute registration, lookup, insertion, name operations and indirect call.
CODE = [(0xfe465834, 0xfe46587e), (0xfe4658ae, 0xfe4658dc),
        (0xfe304c72, 0xfe304c76), (0xfe304d2e, 0xfe304df0),
        (0xfe304e7c, 0xfe304ef8), (0xfe305126, 0xfe30514a),
        (0xfe46ebaa, 0xfe46ebde), (0xfe48b700, 0xfe48b716)]


class Tuning(Repeat):
    installed = False

    def allocate_record(self, size):
        address = self.next_record
        self.next_record += (size+3) & ~3
        v.require(0 < size <= 256 and self.next_record <= TABLE+4096, "registry space")
        return address

    def install_table(self):
        # Separate, initially empty table with no lock. Retain the table
        # identity already present in the outer replay's data mapping.
        self.installed = True
        self.cpu.mem_map(TABLE, 4096)
        self.store(REGISTRY+4, TABLE)
        self.store(REGISTRY+8, 0xfe3f4531)
        self.store(TABLE, self.load(0xb010))
        self.store(TABLE+8, 1)
        self.store(TABLE+12, 17)
        self.next_record = TABLE+128
        self.code = [(a, b) for a, b in self.code if not a <= 0xfe3f4510 < b] + CODE
        del self.supplied[REGISTER]
        self.supplied[0xfe3f4510] = ((None,), self.allocate_record)
        self.entries_seen, self.resolutions, self.named_calls, self.tuning_calls = [], [], [], []
        self.guard_flags = []
        self.events_while_registering = []

    def step(self, cpu, pc, size, data):
        if self.running_dma and pc == 0xfe3e0314:
            if not self.installed:
                self.install_table()
            self.guard_flags.append((self.now, self.load(FLAG)))
        if self.installed:
            if pc == REGISTER:
                self.events_while_registering.append(self.load(EVENT+8))
                self.entries_seen.append((cpu.reg_read(REGS[0]), cpu.reg_read(REGS[1])))
            if pc == DISPATCH-1:
                self.named_calls.append((self.now, cpu.reg_read(REGS[0])))
            if pc == 0xfe4658d4:
                self.resolutions.append((self.now, cpu.reg_read(REGS[1]), cpu.reg_read(REGS[2])))
            if pc == TRIGGER-1:
                self.tuning_calls.append((self.now, cpu.reg_read(UC_ARM_REG_LR),
                                         self.load(EVENT+8), self.load(COUNT)))
        super().step(cpu, pc, size, data)

    def inject(self, pc, *args):
        if pc == TRIGGER:
            # Replace the V56 direct callback with a lookup by its registered
            # name. The comparison uses a distinct buffer with identical text.
            key = TABLE+96
            self.cpu.mem_write(key, b"fpga_tuning\0")
            return super().inject(DISPATCH, key)
        return super().inject(pc, *args)

    def verify_stop(self):
        super().verify_stop()
        self.registry_size = self.load(TABLE+4)
        v.require(self.registry_size == len(self.entries_seen) == 9
                  and self.entries_seen.count((NAME, TRIGGER)) == 1
                  and self.entries_seen[3] == (NAME, TRIGGER)
                  and self.entries_seen[-1][1] == 0xfe2f1f8d
                  and self.events_while_registering == [0]*9, "installed names")
        v.require(self.guard_flags == [(0, 0), (1581, 1)], "device guard")
        expected = []
        if self.index is not None:
            expected.append((42+3*self.index, 0xfe4658d7, 32, 1))
        if self.later:
            expected.append((1581, 0xfe4658d7, 0, int(self.index is not None)))
        v.require(self.named_calls == [(t, TABLE+96) for t, *_ in expected]
                  and self.resolutions == [(t, 0, TRIGGER) for t, *_ in expected]
                  and self.tuning_calls == expected, "named callback")



def main(out, rom):
    data = bundle(out, rom, verify_v33)
    packets = stock(data[0])
    runs = entries = callbacks = 0
    for label in CASES:
        class Probe(Tuning):
            profile_name = label

        for pool, thumb, ten, kind in ((True, False, True, 14), (False, True, False, 0)):
            r = Probe.__new__(Probe)
            try:
                r.__init__(data, packets, thumb, pool, ten, kind, "last")
            except Measured:
                v.require(r.sent == [0, 1] and not r.completions and len(r.capture) == 1,
                          "startup advanced")
                runs += 1
                entries += r.registry_size
                callbacks += len(r.tuning_calls)
            else:
                raise AssertionError("missing tuning observation")
        print("PASS:", label, "2 starts,", "named requests at", [x[0] for x in r.named_calls],
              "sample signals", r.signals, "ends", r.ends)
    v.require((runs, entries, callbacks) == (8, 72, 8), "registration coverage")
    print("PASS: 8 registration starts, 72 registered names and 8 requested callbacks")
    print("LIMIT: supplied empty table, allocator, logging, name arrival, clock and interrupts.")


if __name__ == "__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))
