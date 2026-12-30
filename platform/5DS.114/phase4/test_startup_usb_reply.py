# SPDX-License-Identifier: GPL-2.0-or-later
"""V66. Replay the selector-2 property response through its event flag."""
from gc import collect
from pathlib import Path
import sys

from unicorn.arm_const import UC_ARM_REG_CPSR, UC_ARM_REG_LR, UC_ARM_REG_PC, UC_ARM_REG_SP

from test_services import Replay
from test_startup_usb_callback import (CASES, COUNT, HEAD, MSG, REGS, SP, STOP, Callback,
                                       bundle, run_pair, stock, v, verify_v33)
from test_startup_usb_decision import (CHANGE, CLEAR_BIT, DECISION, DEPTH, EVENT_HANDLE, OFF, ON,
                                       OTHER, PATHS, PROPERTY, RESULT, THIRD, WAIT_BIT)
from test_startup_workers import CURRENT, EVENT, IDLE, SWITCH, TWO, words

REPLY, ACK, SET = 0xfe3d6c70, 0xfe4661f4, 0xfe3f44a8
STATE, INPUT, FLAG_SLOT = MSG+4096, MSG+4352, EVENT+48
SUBSCRIPTION = 0x9ca8
NATIVE = [*PATHS, (REPLY, 0xfe3d6dd6), (0xfe3d6e52, 0xfe3d6e86),
          (0xfe3d6f50, 0xfe3d6f54), (0xfe3d72c4, 0xfe3d72fa),
          (0xfe3d7304, 0xfe3d7316), (0xfe3f43d8, 0xfe3f43dc)]


class Replies(Callback):
    active = False

    def step(self, cpu, pc, size, data):
        if self.active:
            if pc == DECISION:
                self.directions.append((cpu.reg_read(REGS[0]), cpu.reg_read(REGS[1])))
                return
            if pc in (CLEAR_BIT, WAIT_BIT, SET, ACK, CHANGE):
                arg, second, third = (cpu.reg_read(reg) for reg in REGS[:3])
                if pc == CHANGE:
                    v.require(arg == PROPERTY and third == 4, "property request")
                    self.commands.append(self.load(second))
                    cpu.emu_stop()
                    return
                if pc == ACK:
                    self.acks.append((arg, second))
                    cpu.reg_write(REGS[0], 0)
                    cpu.reg_write(UC_ARM_REG_PC, cpu.reg_read(UC_ARM_REG_LR))
                    return
                if arg == self.load(EVENT_HANDLE):
                    self.events.append((pc, second, third if pc == WAIT_BIT else None))
                    # Only the property event uses this path. The DMA checks still run for their handles.
                    return Replay.step(self, cpu, pc, size, data)
            if pc == 0xfe3d73fa:
                self.waits.append(cpu.reg_read(REGS[0]))
        super().step(cpu, pc, size, data)

    def prepare_replies(self):
        self.actions, self.other, self.posts16, self.worker = [], [], [], []
        self.logs, self.steps, self.frees, self.callbacks, self.results = [], [], [], [], []
        self.linking = True
        self.setup_driver()
        self.code.extend(NATIVE)
        cpu = self.cpu
        v.require(self.load(0x5d44) == EVENT and self.load(0x46b8) == 2
                  and not any(cpu.mem_read(FLAG_SLOT, 24)), "spare event")
        self.store(0x46b8, 3)
        cpu.mem_write(0x5d48, words(FLAG_SLOT, FLAG_SLOT))
        self.store(FLAG_SLOT+20, 255)
        cpu.reg_write(UC_ARM_REG_CPSR, 0x73)
        cpu.reg_write(UC_ARM_REG_SP, SP)
        self.slice(0xfe3d7305, 0xfe3d7316)
        self.store(SUBSCRIPTION, 57)
        self.store(0x9cac, STATE)
        v.require(self.load(EVENT_HANDLE) != self.live and self.load(EVENT_HANDLE) != self.old_event,
                  "independent event handle")
        self.active = True
        self.reset_trace()

    def reset_trace(self):
        self.directions, self.commands, self.events, self.acks, self.waits = [], [], [], [], []

    def deliver(self, word):
        cpu = self.cpu
        self.store(INPUT, word)
        cpu.reg_write(UC_ARM_REG_CPSR, 0x73)
        cpu.reg_write(UC_ARM_REG_SP, MSG+6144)
        cpu.reg_write(UC_ARM_REG_LR, STOP | 1)
        for reg, value in zip(REGS, (PROPERTY, 0, INPUT, 4)):
            cpu.reg_write(reg, value)
        self.slice(REPLY | 1, STOP)

    def answer(self, word):
        cpu = self.cpu
        saved = cpu.context_save()
        self.deliver(word)
        cpu.context_restore(saved)
        cpu.reg_write(REGS[0], 0)
        return cpu.reg_read(UC_ARM_REG_LR)

    def check_delivery(self, word, expected):
        v.require(self.load(STATE+8) == word and self.load(RESULT) == expected
                  and self.acks == [(57, PROPERTY)], "response and acknowledgment")

    def pair(self, mode):
        if mode != 1:
            return
        self.prepare_replies()
        cpu = self.cpu
        v.require(not any(self.load(p) for p in (OTHER, THIRD, DEPTH, FLAG_SLOT+8)), "initial words")
        for word, status in ((0x40010000, 0), (0x41010000, 1), (0x41020000, 2), (ON, 0)):
            self.reset_trace()
            self.deliver(word)
            self.check_delivery(word, status)
            expected = [] if word >> 24 != 0x41 else [(SET, 1, None)]
            v.require(self.events == expected and self.load(FLAG_SLOT+8) == int(bool(expected)),
                      "reply flag")
        sender = TWO+84
        v.require(not any(cpu.mem_read(sender, 84)), "spare task")
        self.store(CURRENT, sender)
        row = self.set_ready(sender, 24)
        cpu.mem_write(sender+60, bytes((128, 1)))
        # Owner acquisition, rejected release, timeout and a fresh release
        # after a late reply. The stale event is set before each new clear.
        for direction, word, timing, result, depth in (
                (1, ON, "early", 0, 1), (0, 0x41010000, "early", 1, 1),
                (0, OFF, "late", 1, 1), (0, 0x41020000, "waiting", 0, 0)):
            self.property_exchange(sender, row, direction, word, timing)
            self.check_property_exchange(direction, word, timing, result, depth)
        self.linking = self.active = False

    def property_exchange(self, sender, row, direction, word, timing):
        self.reset_trace()
        cpu = self.cpu
        cpu.reg_write(UC_ARM_REG_CPSR, 0x73)
        # Keep the blocked sender stack separate from injected timer and reply calls.
        cpu.reg_write(UC_ARM_REG_SP, MSG+8192)
        cpu.reg_write(UC_ARM_REG_LR, STOP | 1)
        cpu.reg_write(REGS[0], direction)
        cpu.reg_write(REGS[1], 2)
        self.slice(DECISION | 1, CHANGE)
        v.require(not self.load(FLAG_SLOT+8), "clear before request")
        if timing == "early":
            self.slice(self.answer(word), STOP)
            return
        cpu.reg_write(REGS[0], 0)
        self.slice(cpu.reg_read(UC_ARM_REG_LR), SWITCH)
        self.task_contexts[sender] = cpu.context_save(), cpu.reg_read(UC_ARM_REG_LR)
        due = self.load(sender+52)*1000 + self.load(sender+56)//1000000
        v.require(self.load(CURRENT) == IDLE and self.load(HEAD) == sender+40
                  and self.load(FLAG_SLOT) == sender and not self.load(row)
                  and due == self.now+3000, "property wait")
        self.store(CURRENT+4, 1)
        if timing == "late":
            self.now = due
            self.inject(0x80001bbf, self.now//1000, self.now%1000*1000000)
            v.require(not self.load(FLAG_SLOT) and self.load(row) == sender, "timeout")
        else:
            self.now = due-1
        self.deliver(word)
        self.store(CURRENT+4, 0)
        self.inject(0x80000a97)
        v.require(self.load(CURRENT) == sender, "sender dispatched")
        self.slice(self.start_task(sender), STOP)

    def check_property_exchange(self, direction, word, timing, result, depth):
        events = [(CLEAR_BIT, 1, None), (SET, 1, None), (WAIT_BIT, 1, 3000)]
        if timing != "early":
            events[1:] = events[1:][::-1]
        self.check_delivery(word, word >> 16 & 255)
        v.require(self.directions == [(direction, 2)] and self.commands == [ON if direction else OFF]
                  and self.events == events and self.waits == [9 if timing == "late" else 0],
                  "property wait result")
        v.require(self.cpu.reg_read(REGS[0]) == result and self.load(DEPTH) == depth
                  and not any(self.load(p) for p in (OTHER, THIRD, HEAD, FLAG_SLOT))
                  and self.load(FLAG_SLOT+8) == 1, "decision after reply")

def main(out, rom):
    data = bundle(out, rom, verify_v33)
    packets = stock(data[0])
    runs = 0
    for name, times in CASES.items():
        for r in run_pair(Replies, data, packets, name, times):
            runs += 1
        print("PASS:", name, "2 starts, final activity", r.load(COUNT))
        del r
        collect()
    v.require(runs == 4, "coverage")
    print("PASS: 4 starts, 32 deliveries, 16 requests, 8 blocked waits and 4 expirations")
    print("LIMIT: supplied delivery times and property service boundary. No peer timing assumed.")


if __name__ == "__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))
