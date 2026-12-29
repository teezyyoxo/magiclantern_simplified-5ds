# SPDX-License-Identifier: GPL-2.0-or-later
"""V63. Compare grouped and direct drive reports through the listener and both workers."""
from collections import deque
from gc import collect
from hashlib import sha256
from itertools import product
from pathlib import Path
import sys

from unicorn.arm_const import (UC_ARM_REG_LR, UC_ARM_REG_PC, UC_ARM_REG_R4, UC_ARM_REG_R6,
                               UC_ARM_REG_R7, UC_ARM_REG_SP)

from test_services import REGS, Replay, STACK
from test_startup_delivery import COPY as COPY_BLOCK, TOKEN
from test_startup_power_change import (ALLOC, BUFFER, CHANGE, COPY, FIRST, FLAGS, FREE, KEY, KEYS,
                                      LOG, MANAGER, PM_TASK, PNG, PROFILES, RECORD, REG, SEND,
                                      TX_TABLE, WORK, PowerChange, bundle, expected_pixels, neutral,
                                      snapshot, stock, v, verify_v33, words)
from test_startup_presence import SOURCE, TABLE, ROW
from test_startup_property_queues import (CURRENT, FILE, FILE_THREAD, FM, FM_ENTRY, FM_TASK, FQUEUE,
                                         GIVE, NATIVE, PQUEUE, PROP, RUN, SENDER, START, SWITCH,
                                         TAKE, THREAD, mask)

BODY, SUB, OWNER, SLOTS, SPARE = (FIRST+i*256 for i in (7, 8, 9, 10, 15))
LISTEN = 0xfe465d3f
REPORTS = ((2, 13, 1, 0), (2, 13, 2, 1), (1, 32, 1, 0),
           (1, 32, 2, 1), (4, 1, 3, 0), (4, 1, 5, 1))
POWER = bytes((6, 5, 4, 1, 0, 0))


class Publisher(PowerChange):
    routing_reports = False
    copies = 1
    sender_priority = 26

    def step(self, cpu, pc, size, data):
        if not self.routing_reports:
            return super().step(cpu, pc, size, data)
        if pc == 0xfe2e1350:
            pair = cpu.reg_read(REGS[3]), self.load(cpu.reg_read(UC_ARM_REG_SP))
            self.lookups.append(pair)
            if pair not in ((1, 32), (4, 1)):
                # As in V48, omit unrelated grouped records.
                self.store(cpu.reg_read(REGS[0]), SPARE)
                cpu.reg_write(REGS[0], 0)
                cpu.reg_write(UC_ARM_REG_PC, cpu.reg_read(UC_ARM_REG_LR))
                return
        if pc in (0xfe34d820, 0xfe34d714) and not cpu.reg_read(REGS[1]):
            cpu.reg_write(REGS[0], self.machine_addr)
            cpu.reg_write(UC_ARM_REG_PC, cpu.reg_read(UC_ARM_REG_LR))
            return
        if pc == 0xfe34d714:
            self.walks.append(tuple(cpu.reg_read(r) for r in REGS[1:]))
        if pc == SEND:
            args = tuple(cpu.reg_read(r) for r in REGS)+(self.load(cpu.reg_read(UC_ARM_REG_SP)),)
            cpu.reg_write(REGS[0], {PM_TASK: PROP, FM_TASK: FILE}[args[0]])
            self.sent.append(args)
            return
        if pc == 0x10ea:
            v.require(cpu.reg_read(UC_ARM_REG_LR) == 0x2621, "task allocation")
            self.pending.appendleft((pc, (16,), SLOTS+16*(len(self.sent)-1)))
        if pc == 0x1284:
            v.require(cpu.reg_read(UC_ARM_REG_LR) == 0x24d7, "task release")
            ptr = cpu.reg_read(REGS[0])
            self.freed.append(ptr)
            self.pending.appendleft((pc, (ptr,), 0))
        if pc in (MANAGER-1, FM_ENTRY-1):
            args = tuple(cpu.reg_read(r) for r in REGS)
            v.require(self.load(CURRENT) == (THREAD if pc == MANAGER-1 else FILE_THREAD)
                      and cpu.mem_read(self.freed[-1], 16) == words(*args), "worker dispatch")
            self.arrivals.append(args)
            if args[1] == 6:
                v.require(cpu.mem_read(CHANGE, 16) == words(1, KEY, 4, 0), "power packet")
            if args[1] in (5, 6):
                self.active.append((self.load(self.manager_addr+28), self.load(self.rec+12)))
        if pc == SWITCH:
            self.turns.append(self.load(CURRENT))
        if pc == GIVE[0]:
            v.require(self.load(self.manager_addr+28) == 0xffffffff, "unlock before retirement")
        Replay.step(self, cpu, pc, size, data)

    def setup_reports(self):
        self.prepare_delivery()
        self.subscribe(FIRST)
        if self.copies == 2:
            self.delivering = False
            self.call(REG | 1, self.builder, 0x80000000, *self.packet_steps(FIRST+32))
            self.subscribe(FIRST+32)
        self.delivering = True
        self.rec = self.load(self.nodes[KEYS[0]][0][0]+4)-28
        self.code.extend([*WORK, *SOURCE, (0xfe34fb02, 0xfe34ff1a), (0xfe2ddb88, 0xfe2ddbb4),
                          (0xfe54b7d8, 0xfe54b7f4), (LISTEN-1, 0xfe465de0)])
        self.install()
        self.configure_ring("open")
        for i in range(5):
            self.store(TX_TABLE+i*4, BUFFER+16*i)
        self.routing_reports = True
        # Supply one row of the class-one index. Retain the startup subscriptions.
        self.store(0xa350, SUB)
        cpu = self.cpu
        saved = cpu.context_save()
        self.pending = deque([(COPY, (self.rec+4, TABLE+ROW*16+12, 4), self.copy),
                              (ALLOC, (24,), OWNER)])
        cpu.reg_write(UC_ARM_REG_SP, STACK-32)
        cpu.reg_write(UC_ARM_REG_R4, ROW)
        cpu.reg_write(UC_ARM_REG_R6, TABLE)
        cpu.reg_write(UC_ARM_REG_R7, 0xa33c)
        cpu.emu_start(0xfe2debed, 0xfe2dec0c, count=5000)
        v.require(cpu.reg_read(UC_ARM_REG_PC) == 0xfe2dec0c and not self.pending
                  and self.load(self.rec+24) == self.load(SUB+ROW*4) == OWNER
                  and self.load(self.rec) == KEYS[0], "class-one owner")
        cpu.context_restore(saved)
        self.code.extend([*START, *NATIVE, (SEND, SEND+4)])
        cpu.mem_write(RUN, bytes(256))
        self.store(CURRENT, SENDER)
        self.store(CURRENT+12, self.set_ready(SENDER, self.sender_priority))
        mask(self, False)

    def transmit(self, index):
        return self.load(TX_TABLE+4*index)

    def report_steps(self, body, group, tracked, change, slot):
        log = (LOG, (1, 3), 0)
        if group == 2:
            yield COPY_BLOCK, (None, 0xfe9fb7f8, 312), self.copy
            yield 0xfe3f43c0, (body,), 0
        if tracked:
            yield 0xfe52a4cc, (1,), 0
        if group != 4:
            yield LOG, (0x24, 22, None, KEYS[0]), 0
            if tracked:
                yield log
            if change:
                yield ALLOC, (16,), CHANGE
                yield COPY, (CHANGE+12, None, 4), self.copy
                yield LOG, (0x8c, 22), 0
            yield from [log]*(2 if group == 2 else (1+self.copies)*tracked)
            if change:
                yield COPY, (None, None, 2), self.copy
                yield COPY, (self.transmit(slot)+5, None, 5), self.copy
                yield FREE, (CHANGE,), 0
                slot += 1
            if tracked:
                yield from [log]*(1+self.copies)
            yield TAKE
            yield LOG, (0x24, 2), 0
        if tracked:
            yield log
            yield COPY, (None, None, 3), self.copy
            yield COPY, (self.transmit(slot)+5, None, 6), self.copy
            yield 0xfe52a552, (1,), 0
        if group != 4:
            yield GIVE

    def receive_publication(self, group, item, body, flag, tracked, change, slot):
        self.cpu.mem_write(BODY, body)
        Replay.call(self, LISTEN, (group, item, len(body), BODY, flag), None,
                    *self.report_steps(BODY, group, tracked, change, slot), limit=60000)
        return BODY

    def check_outgoing(self, slot, frames):
        v.require(self.load(0xa29c) == slot+len(frames), "transmit count")
        for i, frame in enumerate(frames, slot):
            expected = bytes((1, len(frame)))+frame
            v.require(self.cpu.mem_read(self.transmit(i)+2, len(expected)) == expected, "ring bytes")

    def publication(self, index, group, item, value, flag):
        pm, drive = self.manager_addr, group != 4
        tracked = bool(flag and group != 2)
        change = group == 1 or (group == 2 and value == 2)
        key = KEYS[0] if drive else KEY
        body = bytes((value, flag))
        if group == 2:
            body = bytes(3)+body[:1]+bytes(35)+body[1:]
        packet, slot = self.buffer+20*(index+2), self.load(0xa29c)
        self.sent, self.arrivals, self.turns, self.freed = [], [], [], []
        self.walks, self.lookups, self.active = [], [], []
        addr = self.receive_publication(group, item, body, flag, tracked, change, slot)
        v.require(self.cpu.mem_read(packet, 20) == words(group, item, addr, len(body), flag)
                  and self.load(pm+20) == index+3, "listener packet")
        target = (1, 32) if drive else (4, 1)
        v.require(len(self.lookups) == (26 if group == 2 else 1)
                  and self.lookups.count(target) == 1
                  and self.walks == [(key, int(tracked), 4 if group == 2 else 1)], "publication")
        sent = [(PM_TASK, pm, 10, packet, 20)]
        turns = [THREAD]
        active, frames = [], []
        count = 2+self.copies if drive and tracked else 0
        if drive:
            sent.append((FM_TASK, FM, 1, key, self.rec+4))
            turns.append(FILE_THREAD)
        if change:
            sent.append((PM_TASK, pm, 6, CHANGE, 16))
            active.append((key if tracked else 0xffffffff, count))
            frames.append(POWER)
        if tracked:
            tokens = [0]
            if drive:
                tokens = [self.token]+[self.load(TOKEN)]*self.copies+[self.load(FM+56)]
                turns.extend([THREAD, FILE_THREAD])
            sent.extend((PM_TASK, pm, 5, t, key) for t in tokens)
            active.extend((key, n) for n in (range(count, 0, -1) if drive else [0]))
            frames.append(bytes((8, 6, 0, 0, group, item, 0, 0)))
        order = list(range(len(sent)))
        if change:
            file_index = order.pop(1)
            order.insert(len(order)-int(tracked), file_index)
        v.require(self.sent == sent and self.arrivals == [sent[i][1:] for i in order]
                  and self.freed == [SLOTS+16*i for i in order] and self.active == active
                  and self.turns == turns+[SENDER], "delivery order and acknowledgment counts")
        v.require(self.load(CURRENT) == SENDER and self.load(PQUEUE) == THREAD
                  and self.load(FQUEUE) == FILE_THREAD and not self.load(pm+24)
                  and self.load(pm+28) == 0xffffffff and not self.load(self.rec+12)
                  and self.load(self.rec+4) == self.load(FM+204) == self.load(0x491c)
                  == (value if drive else 2) and self.load(RECORD+40) == (0 if drive else value),
                  "reported values and retirement")
        self.check_outgoing(slot, frames)

    def exercise(self):
        self.setup_reports()
        for i, fields in enumerate(REPORTS):
            self.publication(i, *fields)
        v.require(self.load(0xa29c) == 5, "final transmit position")


def check_frames(dest):
    names = {f"v63-{heap}-{label}.png" for heap in ("nested", "fallback") for label in PROFILES}
    v.require({p.name for p in dest.iterdir()} == names, "V63 capture set")
    for name in names:
        v.require(sha256((dest/name).read_bytes()).hexdigest() == PNG, "changed frame " + name)


def main(out, rom, dest=None):
    if dest:
        v.require(not dest.exists(), "choose a fresh capture directory")
        neutral()
    data = bundle(out, rom, verify_v33)
    packets, pixels = stock(data[0]), expected_pixels(*data[1:3])
    runs = 0
    for label in PROFILES:
        class Probe(Publisher):
            profile_name = label

        for pool, thumb, ten, kind in product(FLAGS, FLAGS, FLAGS, (0, 14)):
            r = Probe(data, packets, thumb, pool, ten, kind, "last")
            r.check_path()
            r.check_lines(1)
            r.finish_start(pixels)
            r.exercise()
            runs += 1
            if dest and not thumb and ten and kind == 14:
                heap = "nested" if pool else "fallback"
                snapshot(r, pixels, dest, f"{heap}-{label}", "v63")
            interrupts = r.interrupts
            del r
            collect()
        print("PASS:", label, "16 menus, controller replies per start", interrupts)
    v.require(runs == 64, "ordered coverage")
    if dest:
        check_frames(dest)
    print("PASS: 64 verified menus, 384 reports, 192 power requests and 128 acknowledgments")
    print("LIMIT: supplied reports, selected property owners, envelope storage and open transmit ring.")


if __name__ == "__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))
