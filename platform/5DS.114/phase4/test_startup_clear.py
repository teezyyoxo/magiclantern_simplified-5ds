# SPDX-License-Identifier: GPL-2.0-or-later
"""V55. Compare the sample path with three transfer paths that consume the error flag."""
from itertools import product
from pathlib import Path
import sys

from unicorn import UC_HOOK_MEM_WRITE
from unicorn.arm_const import UC_ARM_REG_PC

from test_services import REGS, Replay
from test_startup_sample_status import (BASE, BLOCK, EVENT, FLAGS, Measured, Pair, bundle,
                                        stock, v, verify_v33)
from test_startup_pipeline import LOG, QUEUE

ERROR, TABLE, BUFFER = BASE+20, QUEUE+0xc00, QUEUE+0xd00
LINEAR, ROWS, LIST = 0xfe3de613, 0xfe3de2a9, 0xfe3de69b
TAKE = 0xfe3f44e0
CODE = [(0xfe3de2a8, 0xfe3de43c), (0xfe3de5f6, 0xfe3de8ca),
        (0xfe3ddf06, 0xfe3ddf32), (0xfe3de040, 0xfe3de164),
        (0xfe3ddea0, 0xfe3ddf06), (0xfe3dde32, 0xfe3dde5e)]
# V54 status pair, subsequent transfer, supplied take result, expected clear PC.
CASES = {
    "clean": ("normal", LINEAR, 0, None),
    "timeout": ("normal", LINEAR, 9, 0xfe3de68c),
    "linear": ("first", LINEAR, 0, 0xfe3de68c),
    "rows": ("first", ROWS, 0, 0xfe3de3fa),
    "list": ("first", LIST, 0, 0xfe3de870),
    "second": ("second", ROWS, 0, 0xfe3de3fa),
}


class Clear(Pair):
    inspecting = False

    def blocked(self):
        self.profile_name, self.entry, self.take_result, self.clear_pc = CASES[self.profile_name]
        self.block_events = []
        super().blocked()

    def observe_error(self, cpu, access, address, size, value, data):
        v.require(address == ERROR and size == 4, "error word")
        self.block_events.append((cpu.reg_read(UC_ARM_REG_PC), self.load(ERROR), value))

    def step(self, cpu, pc, size, data):
        if not self.inspecting:
            return super().step(cpu, pc, size, data)
        if pc in (LOG, 0xfe3f3e0c, 0xfe3f4440, 0xfe3f4448, 0xfe3ddd88):
            self.pending.append((pc, (), 0))
        if pc == 0xfe3dd88e:
            args = tuple(cpu.reg_read(r) for r in REGS[:3])
            self.commands.append(args)
            self.pending.append((pc, (), 17 if args[1] == 11 else 0))
        if pc == TAKE:
            self.takes.append((self.load(ERROR), self.load(BLOCK), self.load(BLOCK+4)))
            self.pending.append((pc, (self.load(BASE+8), 1000), self.take_result))
        if pc in (0xfe3de072, 0xfe3de0a6):
            self.cleanup.append((pc, self.load(ERROR)))
        Replay.step(self, cpu, pc, size, data)

    def verify_stop(self):
        cpu = self.cpu
        hook = cpu.hook_add(UC_HOOK_MEM_WRITE, self.observe_error, begin=ERROR, end=ERROR+3)
        saved_code = self.code
        try:
            super().verify_stop()
            v.require(self.block_events == ([(0xfe3dfdf4, 0, 1)] if self.flags[-1] else []),
                      "sample flag writes")
            self.block_events.clear()
            self.inspecting = True
            self.code = CODE
            self.transfer()
        finally:
            self.inspecting = False
            self.code = saved_code
            cpu.hook_del(hook)

    def transfer(self):
        # Keep the state from the two samples. Enter an isolated transfer
        # at its service boundary, without modeling a third interrupt.
        self.takes, self.commands, self.cleanup = [], [], []
        args = (BUFFER, 128)
        size = 128
        if self.entry == ROWS:
            args = (BUFFER, 64, 2, 2)
        if self.entry == LIST:
            self.store(BASE+0x3c, TABLE)
            for i in range(2):
                self.store(TABLE+12*i, BUFFER+64*i)
                self.store(TABLE+12*i+4, 64)
                self.store(TABLE+12*i+8, 0)
            args = (TABLE, 2, 0, 128)
            size = 64
        Replay.call(self, self.entry, args, int(self.clear_pc is not None), limit=10000)
        prior = self.flags[-1]
        writes = [(self.clear_pc, prior, 0)] if self.clear_pc else []
        cleanup = [(0xfe3de072, 0)] if self.clear_pc else []
        commands = []
        if self.entry == ROWS:
            commands = [(0xfe74bdb8, 1, 31), (0xfe74bdb8, 2, 2), (0xfe74bdb8, 0, 1)]
            if self.clear_pc:
                commands.append((0xfe74bda4, 11, 0))
                cleanup.insert(0, (0xfe3de0a6, 0))
        v.require(self.block_events == writes and not self.load(ERROR) and self.cleanup == cleanup
                  and self.takes == [(prior, BUFFER, size)] and self.commands == commands
                  and not self.load(BASE+0x60) and not self.load(BASE+0x64), "transfer cleanup")
        self.take_result = 0
        Replay.call(self, LINEAR, (BUFFER, 128), 0, limit=10000)
        v.require(self.takes == [(prior, BUFFER, size), (0, BUFFER, 128)]
                  and self.block_events == writes and self.cleanup == cleanup
                  and self.load(EVENT+8) == 32 and not self.load(ERROR), "next transfer")


def main(out, rom):
    data = bundle(out, rom, verify_v33)
    packets = stock(data[0])
    observed = clears = prior = 0
    for label in CASES:
        class Probe(Clear):
            profile_name = label

        for pool, thumb, ten, kind in product(FLAGS, FLAGS, FLAGS, (0, 14)):
            r = Probe.__new__(Probe)
            try:
                r.__init__(data, packets, thumb, pool, ten, kind, "last")
            except Measured:
                v.require(r.sent == [0, 1] and not r.completions and len(r.capture) == 1,
                          "startup advanced")
                observed += 1
                clears += len(r.block_events)
                prior += r.flags[-1]
            else:
                raise AssertionError("missing transfer observation")
        print("PASS:", label, "16 starts, error writes", r.block_events, "cleanup", r.cleanup)
    v.require((observed, clears, prior) == (96, 80, 64), "clear coverage")
    print("PASS: 96 transfer pairs, 64 prior errors, 80 zero stores and 96 clean follow-ups")
    print("LIMIT: explicit transfer entry after two samples, supplied take and controller results.")


if __name__ == "__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))
