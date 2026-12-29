# SPDX-License-Identifier: GPL-2.0-or-later
"""V62. Route a publication and its follow-up posts through both DryOS workers."""
from gc import collect
from itertools import product
from pathlib import Path
import sys

from unicorn.arm_const import UC_ARM_REG_LR, UC_ARM_REG_SP

from test_post import mask
from test_services import REGS, Replay
from test_startup_defaults import GIVE, TAKE
from test_startup_delivery import TOKEN
from test_startup_power_change import (ALLOC, CHANGE, COPY, FIRST, FLAGS, FREE, KEY, KEYS, LOG,
                                      MANAGER, PM_TASK, REG, SEND, SET, WORK, PowerChange,
                                      bundle, expected_pixels, stock, v, verify_v33, words)
from test_startup_queue import CURRENT, NATIVE, OWNER as SENDER, RUN
from test_startup_tasks import FILE, FILE_THREAD, FM, FM_ENTRY, FM_TASK, FQUEUE, PQUEUE, PROP, SWITCH
from test_startup_traffic import MANAGER as THREAD, START

PACKET, VALUE, SLOTS = FIRST+0x700, FIRST+0x720, FIRST+0x800
BUILD = [(0xfe466168, 0xfe4661c8), (0xfe465c72, 0xfe465c76)]


class Batch(PowerChange):
    profile_name = "ready"
    routing = False

    def step(self, cpu, pc, size, data):
        if self.routing:
            if pc == SEND:
                args = tuple(cpu.reg_read(r) for r in REGS)+(self.load(cpu.reg_read(UC_ARM_REG_SP)),)
                v.require(self.pending.popleft() == (SEND, args, 0), "outgoing envelope")
                # Resolve fixture IDs to the two real task objects from V46.
                cpu.reg_write(REGS[0], {PM_TASK: PROP, FM_TASK: FILE}[args[0]])
                self.inflight.append(args[1:])
                return
            if pc == 0x10ea:
                v.require(cpu.reg_read(UC_ARM_REG_LR) == 0x2621, "envelope allocation")
                self.pending.appendleft((pc, (16,), SLOTS+16*(len(self.inflight)-1)))
            if pc == 0x1284:
                v.require(cpu.reg_read(UC_ARM_REG_LR) == 0x24d7, "envelope release")
                ptr = cpu.reg_read(REGS[0])
                self.freed.append(ptr)
                self.pending.appendleft((pc, (ptr,), 0))
            if pc in (MANAGER-1, FM_ENTRY-1):
                a = tuple(cpu.reg_read(r) for r in REGS)
                v.require(self.load(CURRENT) == (THREAD if pc == MANAGER-1 else FILE_THREAD)
                          and cpu.mem_read(self.freed[-1], 16) == words(*a), "worker envelope")
                if pc == MANAGER-1 and a[1] == 6:
                    v.require(cpu.mem_read(CHANGE, 16) == words(1, KEY, 4, 0)
                              and self.load(self.manager_addr+28) == KEYS[0], "queued change")
                self.arrivals.append((a, self.load(self.rec+12), self.load(PQUEUE+16) >> 16))
            if pc == SWITCH:
                self.turns.append(self.load(CURRENT))
            if pc == GIVE[0]:
                v.require(self.load(self.manager_addr+28) == 0xffffffff, "file unlock before retirement")
        super().step(cpu, pc, size, data)

    def exercise(self, copies, priority):
        self.prepare_delivery()
        self.copies = copies
        self.subscribe(FIRST)
        if copies == 2:
            self.call(REG | 1, self.builder, 0x80000000, *self.packet_steps(FIRST+32))
            self.subscribe(FIRST+32)
        self.delivering = True
        self.notify_drive(0, 1, 1)
        self.code.extend(WORK)
        self.install()
        self.configure_ring("open")
        pm, key = self.manager_addr, KEYS[0]
        self.rec = self.load(self.nodes[key][0][0]+4)-28
        self.store(VALUE, 2)
        self.inflight, self.turns, self.freed, self.arrivals = [], [], [], []
        self.code.extend([*START, *NATIVE, *BUILD, (SEND, SEND+4)])
        v.require(self.load(PQUEUE) == THREAD and self.load(FQUEUE) == FILE_THREAD
                  and self.load(THREAD+8) == 20 and self.load(FILE_THREAD+8) == 25
                  and self.load(PQUEUE+16) == 512 and self.load(FQUEUE+16) == 2000,
                  "blocked worker pair")
        # Restore a single background sender after the menu replay.
        # Both stock receivers keep their stacks, queues and priorities.
        self.cpu.mem_write(RUN, bytes(256))
        self.store(CURRENT, SENDER)
        self.store(CURRENT+12, self.set_ready(SENDER, priority))
        mask(self, False)
        self.routing = True
        owners = [self.token]+[self.load(TOKEN)]*copies
        file_owner = self.load(FM+56)

        def ack(token):
            return SEND, (PM_TASK, pm, 5, token, key), 0

        def done(token):
            return LOG, (None, 3, None, key, self.load(token+4)), 0

        log = (LOG, (None, 3, None, key), 0)
        start = [(ALLOC, (16,), PACKET), (COPY, (PACKET+12, VALUE, 4), self.copy),
                 (SEND, (PM_TASK, pm, 2, PACKET, 16), 0)]
        walk = [(0xfe52a4cc, (1,), 0), (LOG, (0x24, 22, None, key), 0),
                (SEND, (FM_TASK, FM, 1, key, self.rec+4), 0), log,
                (SET, (KEY, None, 4), 0), (LOG, (0x8c, 22), 0)]
        for token in owners:
            walk.extend([ack(token), log])
        walk.extend([(FREE, (PACKET,), 0), *self.change_steps(), *map(done, owners)])
        finish = [TAKE, (LOG, (0x24, 2), 0), ack(file_owner), done(file_owner),
                  (0xfe52a552, (1,), 0), GIVE]
        # Supply the key pointer, value, size and notification flag.
        steps = start + (walk if priority >= 20 else []) + (finish if priority > 25 else [])
        Replay.call(self, 0xfe466169, (self.rec, VALUE, 4, 1), 0x80000000, *steps, limit=50000)
        v.require(self.cpu.mem_read(PACKET, 16) == words(self.rec, 1, 4, 2), "input builder")
        if priority <= 25:
            early = priority < 20
            v.require(self.load(CURRENT) == SENDER and len(self.arrivals) == (0 if early else copies+3)
                      and self.load(self.rec+12) == (0 if early else 1), "publisher return")
            # Yield by moving only the supplied sender to the last row used here.
            row = RUN+8*priority
            if early:
                self.cpu.mem_write(row, words(0, 0))
            else:
                v.require(self.load(row) == SENDER and self.load(row+4) == FILE_THREAD
                          and self.load(FILE_THREAD) == SENDER and self.load(SENDER+4) == FILE_THREAD,
                          "equal priority wait")
                self.cpu.mem_write(row, words(FILE_THREAD, FILE_THREAD))
                self.store(FILE_THREAD, 0)
                self.store(SENDER+4, 0)
            self.set_ready(SENDER, 26)
            Replay.call(self, 0x80000a97, (), None, *(walk if early else []), *finish, limit=50000)
        self.check_ring()
        count = 2+copies
        # Send order is publication, file, change, power, drive(s), file ack.
        # FileMgr receives its message after the manager empties its own queue.
        order = [0, 2, *range(3, count+2), 1, count+2]
        pending = [0, count, *range(count, 1, -1), 1, 1]
        depths = [0, count-1, *range(count-2, -1, -1), 0, 0]
        v.require(self.power_requests == [(KEY, 0)] and len(self.inflight) == count+3
                  and self.inflight[2] == (pm, 6, CHANGE, 16)
                  and self.arrivals == list(zip([self.inflight[i] for i in order], pending, depths))
                  and self.freed == [SLOTS+16*i for i in order], "message order and queue depth")
        turns = [THREAD, FILE_THREAD, THREAD, FILE_THREAD, SENDER]
        if priority == 25:
            turns.insert(1, SENDER)
        v.require(self.turns == turns and self.load(CURRENT) == SENDER and self.load(PQUEUE) == THREAD
                  and self.load(FQUEUE) == FILE_THREAD and self.load(PQUEUE+16) == 512
                  and self.load(FQUEUE+16) == 2000 and self.load(pm+28) == 0xffffffff
                  and not self.load(self.rec+12) and self.load(self.rec+4) == self.load(0x491c)
                  == self.load(FM+204) == 2, "final workers")


def main(out, rom):
    data = bundle(out, rom, verify_v33)
    packets, pixels = stock(data[0]), expected_pixels(*data[1:3])
    runs = 0
    for priority, copies, pool in product((19, 25, 26), (1, 2), FLAGS):
        r = Batch(data, packets, False, pool, True, 14, "last")
        r.check_path()
        r.check_lines(1)
        r.finish_start(pixels)
        r.exercise(copies, priority)
        runs += 1
        print("PASS: sender", priority, "drive nodes", copies, "messages", len(r.arrivals))
        del r
        collect()
    v.require(runs == 12, "queue coverage")
    print("PASS: 12 starts, 78 envelope deliveries and 12 active-key retirements")
    print("LIMIT: supplied publisher, initial value, lock results and idle sender scheduling.")


if __name__ == "__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))
