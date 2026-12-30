# SPDX-License-Identifier: GPL-2.0-or-later
"""V65. Follow the registered 15-second callback to message 8 and the state machine."""
from gc import collect
from pathlib import Path
import sys

from unicorn.arm_const import UC_ARM_REG_LR, UC_ARM_REG_PC, UC_ARM_REG_SP

from test_startup_usb_exchange import (ALLOC, ARM_TIMER, CASES, COUNT, DRIVER, FLAG, FREE, HEAD,
                                        LOCK, MODE, MSG, QUEUE, REGS, SP, STOP, TIMER, WATCH, Joined,
                                        bundle, run_pair, services, stock, v, verify_v33)

MANAGER, FSM, TASK, DATA, PACKET, BUFFER = (MSG+i for i in (0x800, 0x900, 0xa00, 0xb00, 0xc00, 0xd00))
OBJECT = QUEUE+44
ENTRY, WORKER, HANDLER = 0xfe2db08f, 0xfe4643c3, 0xfe2b56c6
NATIVE = [(0xfe2db08e, 0xfe2db0a6), (0xfe4166f4, 0xfe416776), (0xfe4644fe, 0xfe464540),
          (0xfe464370, 0xfe4643fc), (0xfe416dca, 0xfe416e4c), (0xfe2b49f8, 0xfe2b4a18),
          (0xfe2b56c6, 0xfe2b5714), (0xfe3d8626, 0xfe3d8656), (0x2338, 0x23f8),
          (0x2444, 0x2458), (0xfe3f4488, 0xfe3f448c), (0xfe3f4420, 0xfe3f4424),
          (0xfe3f44b8, 0xfe3f44bc)]


class Callback(Joined):
    firing = False

    def step(self, cpu, pc, size, data):
        if self.firing:
            arg, second, third = (cpu.reg_read(r) for r in REGS[:3])
            if pc == 0xfe4643f2 and self.visits and not self.load(OBJECT+16) >> 16:
                cpu.emu_stop()
                return
            if pc == HANDLER:
                self.visits.append((arg, second, third, self.load(FSM+28)))
            if pc == 0xfe3d8626:
                self.exits.append((arg, self.load(0x9c54)))
                return
            if pc in (ALLOC, 0xfe3f4510, 0x10ea, 0x1b90):
                length, result = {ALLOC: (24, DATA), 0xfe3f4510: (16, PACKET),
                                  0x10ea: (32, FSM), 0x1b90: (40, BUFFER)}[pc]
                v.require(arg == length, "object size")
                if pc == ALLOC:
                    v.require(self.n < 3, "unexpected repost")
                    result += 32*self.n
                    self.n += 1
            elif pc == FREE:
                self.releases.append(arg)
                result = 0
            elif pc == 0xfe3d7608:
                v.require((arg, second) == (0, 2), "decision service")
                result = next(self.decisions)
            elif pc == 0xfe3f4500:
                self.sleeps.append(arg)
                result = 0
            else:
                return super().step(cpu, pc, size, data)
            cpu.reg_write(REGS[0], result)
            cpu.reg_write(UC_ARM_REG_PC, cpu.reg_read(UC_ARM_REG_LR))
            return
        super().step(cpu, pc, size, data)

    def pair(self, mode):
        if mode != 1:
            return
        self.actions, self.other, self.posts16, self.worker = [], [], [], []
        self.logs, self.steps, self.frees, self.callbacks, self.results = [], [], [], [], []
        self.linking = True
        self.setup_driver()
        self.inputs = iter(services((2,)))
        self.enter(0xfe2db0a7)
        self.dispatch(24)
        v.require(self.callbacks == [(ARM_TIMER, 2)] and self.load(WATCH) == 59, "registered timer")
        self.setup_manager()
        # Invoke the registered callback explicitly at its nominal delay.
        # Four independent inputs share the timestamp. The sleep service
        # records a requested delay without simulating wall-clock time.
        self.now += 15000
        for state, other, replies in ((2, 0, (1, 1, 0)), (1, 0, (1,)), (2, 1, ()), (2, 0, (0,))):
            self.exercise(state, other, replies)
        self.linking = self.firing = False

    def setup_manager(self):
        self.code.extend(NATIVE)
        self.firing = True
        self.visits = []
        self.store(0x46bc, 60)
        self.store(0x5d54, OBJECT)
        self.store(0x5d58, OBJECT)
        self.store(OBJECT+40, 255)
        cpu = self.cpu
        # A separate supplied queue and manager, with the callback entry
        # and dispatch table from the installer. Reuse the available lock.
        self.invoke(0xfe3f4470, 0xfe49da00, 10)
        self.store(TASK+16, cpu.reg_read(REGS[0]))
        self.store(TASK, self.load(0xfea021ac))
        self.store(TASK+8, 1)
        self.store(TASK+24, 0xfe416dcb)
        self.store(0x5040, MANAGER)
        self.store(MANAGER+4, TASK)
        self.store(MANAGER+44, self.lock)
        self.store(0x9c54, 0)
        self.invoke(0xfe2b49f9, MANAGER)
        v.require(self.load(MANAGER+8) == FSM and self.load(FSM+16) == 0xfe9f7b40,
                  "state machine registration")

    def invoke(self, entry, *args):
        v.require(self.inject(entry, *args) == STOP, "callback entry")

    def exercise(self, state, other, replies):
        cpu = self.cpu
        self.visits, self.sleeps, self.exits, self.releases = [], [], [], []
        self.n = 0
        self.decisions = iter(replies)
        self.store(MANAGER+12, state)
        self.store(MANAGER+16, other)
        count, timers = self.load(COUNT), len(self.timers)
        self.invoke(ENTRY, 0)
        v.require(self.load(OBJECT+16) == 0x1000a
                  and [self.load(PACKET+i) for i in range(0, 16, 4)] == [MANAGER, 8, DATA, 24]
                  and self.load(DATA) == 0, "timer packet")
        cpu.reg_write(REGS[0], TASK)
        cpu.reg_write(UC_ARM_REG_SP, SP)
        cpu.emu_start(WORKER, STOP, count=20000)
        v.require(cpu.reg_read(UC_ARM_REG_PC) == 0xfe4643f2, "queue drained")
        self.check_decisions(state, replies, count, timers)

    def check_decisions(self, state, replies, count, timers):
        n = 3 if len(replies) == 3 else 1
        payloads = [DATA+32*i for i in range(n)]
        v.require(self.n == n and self.visits == [(MANAGER, p, 24, 0) for p in payloads]
                  and self.releases == [p for addr in payloads for p in (PACKET, addr)]
                  and next(self.decisions, None) is None, "message 8 deliveries")
        v.require(self.sleeps == [100]*replies.count(1)
                  and self.exits == ([(0, 0)] if state == 2 else []), "repost decisions")
        v.require(self.load(OBJECT+16) == 10 and self.load(LOCK+8) == 1
                  and self.load(MODE) == self.load(DRIVER+28) == 2 and self.load(FLAG) == 1
                  and self.load(COUNT) == count and len(self.timers) == timers
                  and self.load(TIMER) == 0xffffffff and not self.load(HEAD), "callback aftermath")


def main(out, rom):
    data = bundle(out, rom, verify_v33)
    packets = stock(data[0])
    runs = 0
    for name, times in CASES.items():
        for r in run_pair(Callback, data, packets, name, times):
            runs += 1
        print("PASS:", name, "2 starts, final activity", r.load(COUNT))
        del r
        collect()
    v.require(runs == 4, "callback coverage")
    print("PASS: 4 starts, 16 callback entries, 24 message deliveries and 8 reposts")
    print("LIMIT: explicit invocations, supplied state and decisions. The optional callback is absent.")


if __name__ == "__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))
