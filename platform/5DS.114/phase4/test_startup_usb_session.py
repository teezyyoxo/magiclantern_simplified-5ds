# SPDX-License-Identifier: GPL-2.0-or-later
"""V66. Connect manager setup, USB mode selection, timer delivery and release."""
from gc import collect
from pathlib import Path
import sys

from unicorn.arm_const import UC_ARM_REG_CPSR, UC_ARM_REG_LR, UC_ARM_REG_PC, UC_ARM_REG_SP

from test_startup_usb_callback import (CASES, COUNT, DATA, DRIVER, ENTRY, FLAG, HEAD, LOCK,
                                       MANAGER, MODE, MSG, OBJECT, PACKET, REGS, TASK,
                                       TIMER, WORKER, bundle, run_pair, services, stock, v, verify_v33)
from test_startup_usb_decision import CHANGE, DEPTH, OFF, ON
from test_startup_usb_exchange import (ALLOC, ARM_TIMER, CREATE_SEM, DONE, FREE, SEND_RETURN,
                                       WATCH, Joined)
from test_startup_usb_reply import Replies
from test_startup_workers import words

WORK = 0xfe4643ca
DRAIN = 0xfe4643f2
MESSAGE = 0xfe4166f4
HOOK, TARGET = 0x9c54, 0xfe13f05e
FIRST, SECOND = MANAGER+12, MANAGER+16
SAVED, APPLIED = 0x738c, 0x7390
MUTEX = DONE+24
CHECKS = (0xfe480c64, 0xfe478eb2, 0xfe2fc5a2)
FORWARD = [(0xfe480240, 0), (0xfe12b188, (3, 24, 0, 0))]
SITES = [(0xfe2b51ec, 0xfe2b5240), (0xfe2b4a38, 0xfe2b4a8e), (0xfe2db110, 0xfe2db1b6),
         (0xfe2b507e, 0xfe2b5182), (0xfe2db234, 0xfe2db274), (0xfe2b5ee4, 0xfe2b5f48),
         (0xfe13f854, 0xfe13f85a), (0xfe4178f2, 0xfe4178f6), (0xfe41911a, 0xfe419148),
         (0xfe3d8602, 0xfe3d8608), (TARGET, 0xfe13f0e8),
         (0xfe416aa4, 0xfe416ae0), (0xfe416bb0, 0xfe416d16)]
SETUP = (0xfe2d5324, 0xfe2d8b8c, 0xfe2d8b30, 0xfe2d8b5e, 0xfe39d73a, 0xfe3a089c,
         0xfe3d9f28, 0xfe3d9f40, 0xfe3d8b9c)
SIDE = (0xfe4172c6, 0xfe2ff140, 0xfe39ee34, 0xfe41e766, 0xfe417362, 0xfe2d5b10, 0xfe2d977a)


class Session(Replies):
    managing = False

    def step(self, cpu, pc, size, data):
        if self.managing:
            arg, second, third, fourth = (cpu.reg_read(r) for r in REGS)
            if ((pc == ALLOC and arg == 12) or (pc == FREE and arg == MSG)
                    or (pc == 0xfe3f4500 and arg == 20)):
                return Joined.step(self, cpu, pc, size, data)
            if pc == MESSAGE:
                self.sent_ids.append((arg, second))
            if pc == TARGET:
                self.targets.append((arg, self.load(SAVED), self.load(APPLIED)))
            result = 0
            if pc in SETUP:
                self.setup_calls.append(pc)
                result = int(pc in (0xfe2d8b30, 0xfe2d8b5e))
            elif pc == 0xfe3f43d8:
                v.require(not second, "manager event")
                result = 0x990008
            elif pc in SIDE:
                self.side_calls.append(pc)
            elif pc == 0xfe3f4300:
                v.require(arg == 0x770012, "registration handle")
                self.store(second, 4)
            elif pc == 0xfe3f44a8 and arg == 0x770012:
                self.set_bits.append(second)
            elif pc in CHECKS:
                result = self.check_results[CHECKS.index(pc)]
                self.effects.append((pc, result))
            elif pc in (0xfe480240, 0xfe12b188):
                self.effects.append((pc, arg if pc == 0xfe480240 else (arg, second, third, fourth)))
            else:
                return super().step(cpu, pc, size, data)
            cpu.reg_write(REGS[0], result)
            cpu.reg_write(UC_ARM_REG_PC, cpu.reg_read(UC_ARM_REG_LR))
            return
        super().step(cpu, pc, size, data)

    def init_manager(self):
        self.prepare_replies()
        self.setup_manager()
        # The manager holds its own lock across dispatch, including USB waits.
        cpu = self.cpu
        v.require(not any(cpu.mem_read(MUTEX, 24)), "spare manager mutex")
        self.store(0x46b4, 21)
        cpu.mem_write(0x5d3c, words(MUTEX, MUTEX))
        self.store(MUTEX+20, 0xff0000)
        self.invoke(CREATE_SEM, 0xfe49d9dc, 1)
        self.store(MANAGER+44, cpu.reg_read(REGS[0]))
        v.require(self.load(MUTEX+8) == 1 and self.load(LOCK+8) == 1, "two locks")
        self.code.extend(SITES)
        self.managing = True
        self.setup_calls, self.side_calls, self.sent_ids = [], [], []
        self.visits, self.sleeps, self.exits, self.releases = [], [], [], []
        self.effects, self.targets, self.set_bits = [], [], []
        self.check_results = (0, 0, 0)
        self.n = 0
        if not any(lo <= SAVED <= hi for lo, hi, _ in cpu.mem_regions()):
            cpu.mem_map(0x7000, 4096)
        for addr in (SAVED, APPLIED, SAVED-4):
            self.store(addr, 0)
        self.store(0x5030, 0x770012)
        self.slice(0xfe13f855, 0xfe13f85a)
        v.require(self.load(HOOK) == TARGET+1 and self.set_bits == [6], "installed target")

    def enqueue(self, event, channel=0):
        self.n = 0
        if event == 4:
            # The manager installer registers this property listener.
            self.store(MSG+4480, 1)
            self.cpu.mem_write(MSG+4512, words(0x80030016, 0, MSG+4480))
            self.invoke(0xfe416aa5, MSG+4512)
        elif event == 8:
            self.invoke(ENTRY, 0)
        else:
            self.invoke(MESSAGE | 1, event, 0, channel, 0)
        v.require(self.load(OBJECT+16) == 0x1000a
                  and [self.load(PACKET+i) for i in range(0, 16, 4)] == [MANAGER, event, DATA, 24]
                  and self.load(DATA) == 0, "queued manager packet")
        cpu = self.cpu
        cpu.reg_write(UC_ARM_REG_CPSR, 0x73)
        cpu.reg_write(REGS[0], TASK)
        cpu.reg_write(UC_ARM_REG_SP, MSG+3840)
        self.slice(WORKER, WORK)

    def pair(self, mode):
        if mode != 1:
            return
        self.init_manager()
        count, timers = self.load(COUNT), len(self.timers)
        self.inputs = iter(services((2,)))
        v.require(not any(self.load(p) for p in (FIRST, SECOND, DEPTH)), "initial manager")
        self.enqueue(4)
        self.slice(WORK | 1, CHANGE)
        v.require(self.setup_calls == list(SETUP) and self.commands == [ON]
                  and self.load(MUTEX+8) == 0, "setup acquires selector")
        self.slice(self.answer(ON), SEND_RETURN)
        v.require(self.load(DEPTH) == 1 and not self.load(MUTEX+8), "selector acquired")
        self.dispatch(24, DRAIN)
        self.check_selection()
        self.store(SAVED, 1)
        self.store(APPLIED, 1)
        self.now += 15000
        self.enqueue(8)
        self.slice(WORK | 1, CHANGE)
        self.slice(self.answer(0x41010000), DRAIN)
        self.check_retry()
        self.slice(DRAIN | 1, CHANGE)
        self.slice(self.answer(OFF), DRAIN)
        v.require(self.load(FIRST) == 2 and not self.load(SECOND)
                  and not self.load(DEPTH) and self.targets == [(0, 1, 1)]
                  and not self.load(SAVED) and not self.load(APPLIED), "last release")
        # Isolate channel 1 from any partner packets sent by external producers.
        # Additional invocations of the timer entry are explicit controls.
        for event, state in ((1, 1), (1, 1), (0, 2), (8, 2), (2, 0), (8, 0)):
            self.enqueue(event, int(event != 8))
            self.slice(WORK | 1, DRAIN)
            v.require((self.load(FIRST), self.load(SECOND)) == (2, state), "manager transition")
        self.check_callbacks()
        self.target_controls()
        expected = int(self.profile == "combined")
        v.require(count == self.load(COUNT) == expected and self.load(TIMER) == 0xffffffff
                  and len(self.timers) == timers+int(not expected)
                  and self.load(DRIVER+28) == self.load(MODE) == 2 and self.load(FLAG) == 1
                  and not self.load(HEAD), "activity after callback")
        self.linking = self.firing = self.active = self.managing = False

    def check_selection(self):
        v.require(self.callbacks == [(ARM_TIMER, 2)] and self.load(WATCH) == 59
                  and self.load(FIRST) == self.load(0x9d88) == 2 and not self.load(SECOND)
                  and self.load(0x9d98) == 0x990008 and self.load(MUTEX+8) == 1
                  and self.releases == [PACKET, DATA] and self.frees == [24]
                  and self.sent_ids == [(4, 0)], "selected manager state")

    def check_retry(self):
        v.require(self.sleeps == [100] and self.sent_ids == [(4, 0), (8, 0), (8, 0)]
                  and self.load(FIRST) == 2 and not self.load(SECOND)
                  and self.load(DEPTH) == 1 and not self.exits and not self.targets
                  and self.load(OBJECT+16) == 0x1000a and self.load(MUTEX+8) == 1
                  and self.load(PACKET+4) == 8 and self.load(PACKET+8) == DATA+32,
                  "queued retry")

    def check_callbacks(self):
        v.require(self.sent_ids == [(i, 0) for i in (4, 8, 8, 1, 1, 0, 8, 2, 8)]
                  and self.releases == [p for addr in (DATA, DATA, DATA+32, *([DATA]*6))
                                        for p in (PACKET, addr)]
                  and self.load(OBJECT+16) == 10 and self.load(MUTEX+8) == self.load(LOCK+8) == 1
                  and self.visits == [(MANAGER, p, 24, 0) for p in (DATA, DATA+32, DATA, DATA)],
                  "manager queue")
        v.require(self.commands == [ON, OFF, OFF] and self.waits == [0, 0, 0]
                  and self.directions == [(1, 2), (0, 2), (0, 2), (0, 2)]
                  and not self.load(DEPTH) and self.sleeps == [100]
                  and self.side_calls == [*SIDE[:2], *SIDE[:-1]], "selector and channel decisions")
        v.require(self.exits == [(0, TARGET+1)]*3 and self.targets == [(0, 1, 1), (0, 0, 0), (0, 0, 0)]
                  and self.effects == [(CHECKS[0], 0), (CHECKS[1], 0), *FORWARD]
                  and not self.load(SAVED) and not self.load(APPLIED), "registered callback")

    def target_controls(self):
        # Call the registered target directly with zero, as message 8 did.
        # Each repeated call follows the previous one without resetting either word.
        def deliver(results, visited, applied, forwarded=False):
            self.check_results = results
            before = len(self.effects)
            start = (self.load(SAVED), self.load(APPLIED))
            count = len(self.targets)
            self.invoke(self.load(HOOK), 0)
            expected = list(zip(CHECKS[:visited], results))
            if forwarded:
                expected.extend(FORWARD)
            v.require(self.targets[count:] == [(0, *start)] and self.effects[before:] == expected
                      and not self.load(SAVED) and self.load(APPLIED) == applied,
                      "callback comparison and forwarding")

        self.store(SAVED, 1)
        deliver((0, 0, 0), 0, 0)  # Second word already matches.
        self.store(SAVED, 1)
        self.store(APPLIED, 1)
        deliver((1, 0, 0), 1, 1)
        deliver((0, 0, 0), 0, 1)  # Duplicate skips the services even now.
        for last in (0, 1):
            self.store(SAVED, 1)
            self.store(APPLIED, 1)
            deliver((0, 1, last), 3, 0, forwarded=True)


def main(out, rom):
    data = bundle(out, rom, verify_v33)
    packets = stock(data[0])
    runs = 0
    for name, times in CASES.items():
        for r in run_pair(Session, data, packets, name, times):
            runs += 1
        print("PASS:", name, "2 starts, final activity", r.load(COUNT))
        del r
        collect()
    v.require(runs == 4, "coverage")
    print("PASS: 4 starts, 4 setup messages, 4 reposts, 12 manager target calls and 4 forwarded changes")
    print("PASS: 20 direct target controls, 4 duplicate calls after an early return")
    print("LIMIT: supplied property data, controls and service returns. No hardware timer assumed.")


if __name__ == "__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))
