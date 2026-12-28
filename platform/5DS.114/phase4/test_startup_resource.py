# SPDX-License-Identifier: GPL-2.0-or-later
"""V39. Trace RscMgr startup, registered input, side queues and blocked receive."""
from collections import deque
from hashlib import sha256
from itertools import product
from pathlib import Path
import sys

from unicorn.arm_const import (UC_ARM_REG_CPSR, UC_ARM_REG_LR, UC_ARM_REG_PC, UC_ARM_REG_R0,
                               UC_ARM_REG_R1, UC_ARM_REG_R2, UC_ARM_REG_R3, UC_ARM_REG_SP)

from test_startup_queue import OWNER, POST, POSTER, SWITCH
from test_startup_worker import (CURRENT, DATA, EVENT, FIELD, FLAGS, HANDLE, LOG, MACHINE, MASK,
                                 MSG, OBJECT, PNG, QUEUE, SLOT, STAGE, STOP, TASK, TIMER, WORKER,
                                 WORK_TOP, Worker, bundle, expected_pixels, neutral, snapshot, stock,
                                 v, verify_v33, words)

TABLE, PEER, PACKET, BLOCK = 0x323700, 0x323780, 0x323800, 0x323900
BUFFER, TOKEN = 0x323a00, 0x323c00
REPLY = 0xfe0efdf0  # supplied callback, stop at its entry
INIT, KICK, KEY = 28, 39, 0x201c
CASES = ("buffered", "waiting", "first", "second", "both", "reverse", "early", "repeat")
RPC = [(0xfe3f4270, 0xfe3f4274), (0x80003416, 0x800034be), (0x80006f2c, 0x80006f30),
       (0xfe49fea8, 0xfe49ffc6), (0x80003638, 0x80003746), (0x80006f1c, 0x80006f20),
       (0xfe414ae8, 0xfe414b1e), (0xfe3f44c8, 0xfe3f44cc), (0x80009380, 0x80009392),
       (0x80006cfc, 0x80006d06)]
SIDE = [(0xfe410586, 0xfe41063e), (0xfe410582, 0xfe410586), (0xfe413904, 0xfe413964),
        (0xfe41038c, 0xfe4103b8), (0xfe14b492, 0xfe14b4c6), (0xfe40fa34, 0xfe40fa7a),
        (0xfe43fa72, 0xfe43fa7e), (0xfe443008, 0xfe44301c), (0xfe44309a, 0xfe4430a4),
        (0xfe4431ca, 0xfe4431ce), (0xfe442fba, 0xfe443008), (0xfe447840, 0xfe44789c),
        (0xfe1461d2, 0xfe146202), (0xfe146378, 0xfe146480), (0xfe145ee6, 0xfe145f2e),
        (0xfe1460fe, 0xfe146130), (0xfe145ade, 0xfe145ae2), (0xfe1442ba, 0xfe1442cc)]
BOOT = [(0xfe4148f4, 0xfe41491a), (0x25fa, 0x263c), (0xfe444cbe, 0xfe444cf2)]
GATE = [(0xfe141a94, 0xfe141b1e), (0xfe144da4, 0xfe144db4), (0xfe144e28, 0xfe144e38),
        (0xfe144d0e, 0xfe144d1e), (0xfe144d92, 0xfe144da4), (0xfe141d1e, 0xfe141d4a),
        (0xfe152756, 0xfe152768), (0xfe152856, 0xfe15287a), (0xfe14231c, 0xfe14231e),
        (0xfe14245e, 0xfe142460), (0xfe3f4458, 0xfe3f445c), (0x8000ac44, 0x8000ac54),
        (0x8000ae00, 0x8000ae28), (0x8000af24, 0x8000af64)]
DEBUG = (0x8000702c, (0x40, 1), 0)
TRACE = (LOG, (0x44, 2), 0)
SIGNAL = [(LOG, (0, 2), 0), (LOG, (0, 3), 0)]


class Resources(Worker):
    blocked_worker = False
    processing = False
    side_handles = (HANDLE+0x20002, HANDLE+0x40004)

    def initial_steps(self):
        steps = super().initial_steps()
        self.code.extend([*BOOT, *RPC])
        steps.remove((0xfe444cbe, (MACHINE,), 0))
        # A simulated primary and an empty secondary registry. Use the ROM list
        # constructor and insertion code. Model the lock and its owner.
        for addr in (TABLE, TABLE+16):
            self.call(0xfe49fea9, (), addr, (0xfe3f4510, (16,), addr))
        self.cpu.mem_write(0x53b8, words(1, 0, TABLE, 0, TABLE+16, 0x56))
        pos = next(i for i, s in enumerate(steps) if s[0] == 0xfe3f4270)
        v.require([s[0] for s in steps[pos:pos+3]] == [0xfe3f4270]*3, "startup registrations")
        entries = []
        for i in range(3):
            entries.extend([DEBUG, (0x8000700c, (0x56, 0), 0), (LOG, (0, 1), 0),
                            (0xfe3f4510, (20,), TABLE+32+20*i), (0x80007004, (0x56,), 0)])
        steps[pos:pos+3] = entries
        pos = next(i for i, s in enumerate(steps) if s[0] == 0xfe4148f4)
        self.early = self.schedule in ("early", "repeat")
        self.initial_depth = 2 if self.early else 1
        steps[pos] = (0x10ea, (16,), MSG+16*int(self.early))
        if self.early:
            self.arrival = None
            self.cpu.mem_write(PEER-4, words(PEER-16, 0x1234))
            steps[pos:pos] = [DEBUG, (0x1284, (PEER-16,), 0), (0x10ea, (16,), MSG)]
        return steps

    def step(self, cpu, pc, size, data):
        if pc == 0xfe0efec6 and self.early:
            # A controlled ordering, just before the local startup post.
            # Enter the registered dispatcher with an independent stack.
            if self.arrival is None:
                self.arrival = cpu.context_save()
                cpu.reg_write(UC_ARM_REG_SP, TASK)
                cpu.reg_write(UC_ARM_REG_LR, pc | 1)
                cpu.reg_write(UC_ARM_REG_R0, 0)
                cpu.reg_write(UC_ARM_REG_R1, KEY)
                cpu.reg_write(UC_ARM_REG_R2, PEER)
                cpu.reg_write(UC_ARM_REG_R3, 4)
                cpu.reg_write(UC_ARM_REG_PC, self.load(0xfe0efb34))
                return
            cpu.context_restore(self.arrival)
            self.arrival = None
        if pc == 0xfe141a94:
            # Execute the readiness check that V37 and V38 skipped.
            v.require(cpu.reg_read(UC_ARM_REG_R0) == self.load(SLOT) == OBJECT, "resource object")
            self.gates.append(self.load(OBJECT+0xb4))
            return
        if pc == 0xfe14245e:
            self.exits += 1
        if pc == STAGE and cpu.reg_read(UC_ARM_REG_R0) == TASK:
            return
        if pc == POST and cpu.reg_read(UC_ARM_REG_R0) in self.side_handles:
            return
        if pc == 0xfe40f7d6:
            event = cpu.reg_read(UC_ARM_REG_R1)
            v.require(self.line is None and cpu.reg_read(UC_ARM_REG_R0) == OBJECT
                      and event == self.events_in[self.visits] and not cpu.reg_read(UC_ARM_REG_R2)
                      and not cpu.reg_read(UC_ARM_REG_R3), "worker envelope")
            self.visits += 1
            return
        if pc == 0xfe14b502:
            self.poll_results.append(cpu.reg_read(UC_ARM_REG_R0))
            return
        if pc == 0xfe4103b6 and self.blocked_worker:
            v.require(self.load(QUEUE+12) == 1 and self.load(CURRENT) == OWNER
                      and self.load(QUEUE) == POSTER and not self.depth(),
                      "side post woke main receiver")
        if pc == 0x23a4 and self.processing:
            self.actions_seen.append(cpu.reg_read(UC_ARM_REG_R3))
        if pc == 0xfe14290a and self.processing:
            self.selectors.append(cpu.reg_read(UC_ARM_REG_LR))
        if pc == 0x304c and cpu.reg_read(UC_ARM_REG_R0) == HANDLE:
            self.destination = cpu.reg_read(UC_ARM_REG_R1)
        if pc == SWITCH and self.blocked_worker and self.measuring:
            self.switches.append(self.load(CURRENT))
        if pc == 0x800054da and self.blocked_worker and self.measuring:
            v.require(self.load(self.destination) == MSG+16*self.visits and
                      self.load(CURRENT) == OWNER, "direct handoff")
            self.delivered += 1
        super().step(cpu, pc, size, data)

    def setup_worker(self):
        super().setup_worker()
        self.code.extend([*SIDE, *GATE, *WORKER[1:]])
        self.poll_results, self.actions_seen, self.selectors = [], [], []
        self.delivered = 0
        self.events_in = [EVENT, INIT] if self.early else [INIT]
        self.gates, self.exits = [], 0
        self.posted = self.initial_depth
        self.store(0xbb5c, BUFFER)  # Model the resource pool used by type 14.
        v.require(self.load(0xbb2c) == self.load(0x76a4) == MACHINE and
                  self.load(TABLE+12) == 3 and self.load(SLOT) == OBJECT and
                  self.depth() == self.initial_depth and
                  all(self.load(DATA+4*i) == MSG+16*i and
                      self.cpu.mem_read(MSG+16*i, 16) == words(OBJECT, event, 0, 0)
                      for i, event in enumerate(self.events_in)) and
                  not self.load(OBJECT+0xb4), "missing initial resource event")
        ptr = self.load(TABLE+8)
        for key, handler in ((0x2009, 0xfe41467d), (0x200a, 0xfe4146bd), (KEY, 0xfe414ae9)):
            v.require(self.cpu.mem_read(ptr+8, 12) == words(handler, key, 0), "wrong RPC entry")
            ptr = self.load(ptr+4)
        v.require(ptr == TABLE+4, "unexpected RPC list tail")

    def peer(self, known=True):
        # The peer packet and delivery time are inputs. The registered
        # dispatcher looks up the key and the callback derives event 29.
        self.cpu.mem_write(PEER-4, words(PEER-16, 0x1234))
        calls = [DEBUG]
        if not known:
            calls.append((0x8000702c, (0x40, 6), 0))
        calls.append((0x1284, (PEER-16,), 0))
        if known:
            self.events_in.append(EVENT)
            calls.append(self.allocation())
        old, previous = self.depth(), self.load(SLOT+28)
        self.send_resource(self.load(0xfe0efb34), (0, KEY if known else KEY+1, PEER, 4), None, *calls)
        v.require(self.load(SLOT+28) == (4 if known else previous) and
                  self.depth() == old+int(known and not self.blocked_worker), "peer routing")

    def side(self, first):
        # Two stock producers put a request pointer in a side queue, then
        # send a separate event 39 to the worker's main inbox.
        self.events_in.append(KICK)
        if first:
            self.send_resource(0xfe410587, (7, REPLY | 1, TOKEN), None,
                               (0xfe3f4510, (48,), PACKET), (0xfe3f4510, (8,), PACKET+48),
                               (LOG, (0x44, 3), 0), (0xfe3f4518, (PACKET, 48), 0),
                               (0xfe3f4510, (8,), PACKET+56), (0xfe3f4528, (PACKET+56, None, 8), self.copy),
                               self.allocation())
            v.require(self.load(DATA+800) == PACKET+56 and self.load(PACKET+56) == PACKET+48
                      and self.cpu.mem_read(PACKET+48, 8) == words(0, PACKET)
                      and self.load(PACKET+8) == 14, "first side message")
        else:
            self.send_resource(0xfe413905, (0, 0, 0), None, (0xfe3f4510, (20,), BLOCK),
                               (0xfe3f4510, (4,), BLOCK+20), (0xfe3f4528, (BLOCK+20, None, 4), self.copy),
                               self.allocation())
            v.require(self.load(DATA+824) == BLOCK+20 and self.load(BLOCK+20) == BLOCK
                      and self.load(BLOCK+4) == 9, "second side message")

    def prepare(self, first_side, second_side):
        event = self.events_in[self.visits]
        services = deque([(0x1284, (MSG+16*self.visits,), 0), TRACE])
        expected = []
        if first_side:
            expected.append(0xfe43fa73)
            services.extend([(0xfe3f4528, (None, PACKET+56, 4), self.copy),
                             (0xfe3f4520, (PACKET+56,), 0), TRACE,
                             (0xfe4639cc, (16384, 16384, BUFFER), BUFFER),
                             (REPLY, (TOKEN, BUFFER, 0), 0), (LOG, (0x80, 3), 0),
                             (0xfe3f4520, (PACKET,), 0), TRACE,
                             (0xfe3f4520, (PACKET+48,), 0)])
        if second_side:
            expected.append(0xfe1461d3)
            services.extend([(0xfe3f4528, (None, BLOCK+20, 4), self.copy),
                             (0xfe3f4520, (BLOCK+20,), 0), TRACE, (LOG, (0x44, 3), 0),
                             (0xfe3c2e76, (0,), 0), (0xfe1455d4, (OBJECT, 0, 0), 0),
                             (0xfe145398, (OBJECT,), 0), (0xfe3f4520, (BLOCK,), 0)])
            if self.load(FIELD):
                services.extend(SIGNAL)
            services.append(TRACE)
        if (not second_side and event == EVENT and self.load(FIELD)
                and self.load(OBJECT+0xb4) and self.load(0x7670)):
            services.extend(SIGNAL)
        services.append(TRACE)
        expected.append({INIT: 0xfe1442bb, KICK: 0xfe1442c7, EVENT: 0xfe1442d1}[event])
        self.actions_seen, self.poll_results = [], []
        self.processing = True
        return services, expected

    def verify_actions(self, first_side, second_side, expected):
        self.processing = False
        v.require(not self.pending and
                  self.poll_results == [0 if first_side else 13, 0 if second_side else 13]
                  and self.actions_seen == expected and self.polls == list(self.side_handles)*self.visits and
                  self.load(OBJECT+8) == MACHINE and
                  self.load(OBJECT+0xb4) == int(INIT in self.events_in[:self.visits]) and
                  self.depth() == self.posted-self.visits,
                  "worker order")

    def process(self, first_side=False, second_side=False):
        cpu = self.cpu
        context = cpu.context_save()
        if not self.visits:
            cpu.reg_write(UC_ARM_REG_CPSR, 0x73)
            cpu.reg_write(UC_ARM_REG_SP, WORK_TOP)
            cpu.reg_write(UC_ARM_REG_R0, TASK)
            cpu.reg_write(UC_ARM_REG_LR, STOP | 1)
            entry = 0x24db
        else:
            cpu.context_restore(self.worker)
            entry = 0x24e3
        self.pending, expected = self.prepare(first_side, second_side)
        self.dispatching, self.started = True, False
        with self.allow(*TIMER, *MASK):
            cpu.emu_start(entry, STOP, count=7000)
        self.dispatching = False
        v.require(cpu.reg_read(UC_ARM_REG_PC) == 0x24e2, "worker did not loop")
        self.verify_actions(first_side, second_side, expected)
        self.worker = cpu.context_save()
        cpu.context_restore(context)

    def sleep_worker(self):
        # Resume after event 28 and let the next empty receive block.
        # Only the first return frame of the lower priority task is supplied.
        cpu = self.cpu
        self.blocked_worker = True
        self.switches = []
        self.buffered = self.visits
        # Reuse the V35 spare task record as the resource worker.
        self.worker_row = self.set_ready(POSTER, 17)
        self.store(CURRENT, POSTER)
        self.store(CURRENT+12, self.worker_row)
        self.store(OWNER+80, WORK_TOP-8192-64)
        cpu.mem_write(WORK_TOP-8192-8, words(STOP | 1, 0x73))
        cpu.context_restore(self.worker)
        with self.allow((SWITCH, SWITCH+10), (0xfe27d9c4, 0xfe27d9f0)):
            cpu.emu_start(0x24e3, STOP, count=1500)
        v.require(self.switches == [OWNER], "initial block")
        self.check_sleep()

    def check_sleep(self):
        v.require(self.cpu.reg_read(UC_ARM_REG_PC) == STOP and self.load(CURRENT) == OWNER
                  and self.load(CURRENT+12) == self.row and not self.load(self.worker_row)
                  and self.load(QUEUE) == POSTER and self.load(QUEUE+12) == 1
                  and self.load(self.load(POSTER+24)) == self.destination
                  and WORK_TOP-4096 <= self.load(POSTER+80) < self.destination < WORK_TOP
                  and self.load(QUEUE+24) == self.buffered*0x10001 and not self.depth(), "not asleep")

    def send_resource(self, entry, args, result, *steps):
        if not self.blocked_worker:
            self.call(entry, args, result, *steps)
            return
        first_side, second_side = entry == 0xfe410587, entry == 0xfe413905
        services, expected = self.prepare(first_side, second_side)
        with self.allow(*TIMER, *MASK, (SWITCH, SWITCH+10), (0xfe27d9c4, 0xfe27d9f0)):
            self.call(entry, args, result, *steps, *services, limit=8000)
        self.verify_actions(first_side, second_side, expected)
        self.check_sleep()
        v.require(self.switches == [OWNER]+[POSTER, OWNER]*self.delivered and
                  self.delivered == self.visits-self.buffered, "missing worker round trip")

    def client(self):
        name = self.schedule
        self.peer(False)
        if self.early:
            self.process()
            self.process()
            v.require(self.gates == [0] and self.exits == 1 and self.load(FIELD) == 0xfe0f15bd
                      and self.selectors == [0xfe1442d7] and not self.depth(), "early peer gate")
            if name == "early":
                self.expire(False)
                v.require(self.load(FIELD) and not self.depth() and not self.posts,
                          "quiet expiry completed startup")
            self.peer()
            self.process()
            if name == "repeat":
                self.events_in.append(EVENT)
                self.expire(True)
                self.process()
            v.require(self.gates == [0, 1] and not self.load(FIELD), "lost second opportunity")
            return
        if name == "buffered":
            self.peer()
        self.process()
        v.require(self.load(FIELD) == 0xfe0f15bd and not self.selectors and not self.load(0x5cb0),
                  "event 28 reported completion")
        if name == "buffered":
            self.process()
        elif name in ("both", "reverse"):
            self.side(name == "both")
            self.side(name != "both")
            self.peer()
            self.process(True, True)
            self.process()
            self.process()
        else:
            self.sleep_worker()
            if name == "first":
                self.side(True)
                v.require(self.load(FIELD) and not self.selectors, "first side completed startup")
            if name == "second":
                self.side(False)
            else:
                self.peer()
        v.require(not self.load(FIELD), "missing resource completion")

    def revisit(self):
        paired = self.schedule in ("both", "reverse")
        if paired:
            self.events_in.append(EVENT)
            self.expire(True)
            self.process()
        self.expire(False)
        selectors = ([0xfe14644f, 0xfe1442d7, 0xfe1442d7] if paired else
                     [0xfe14644f] if self.schedule == "second" else [0xfe1442d7])
        if self.early:
            selectors = [0xfe1442d7]*(2 if self.schedule == "early" else 3)
        v.require(self.gates == ([0, 1] if self.early else [1]*(1+paired)) and
                  self.exits == int(self.early) and self.visits == self.posted == len(self.events_in)
                  and not self.depth()
                  and self.selectors == selectors and self.load(QUEUE+60) == 6
                  and self.load(QUEUE+104) == 3, "unexpected follow-up")


def check_frames(dest):
    names = {f"v39-{heap}-{case}.png" for heap in ("nested", "fallback") for case in CASES}
    v.require({p.name for p in dest.iterdir()} == names, "V39 capture set")
    for name in names:
        v.require(sha256((dest/name).read_bytes()).hexdigest() == PNG, "changed frame " + name)


def main(out, rom, dest=None):
    if dest:
        v.require(not dest.exists(), "choose a fresh capture directory")
        neutral()
    data = bundle(out, rom, verify_v33)
    pixels, packets = expected_pixels(*data[1:3]), stock(data[0])
    runs = visits = deliveries = early = expiries = 0
    for pool, thumb, ten, kind, order in product(FLAGS, FLAGS, FLAGS, (0, 14), ("before", "after")):
        for name in CASES:
            class Probe(Resources):
                source_order, schedule = order, name

            r = Probe(data, packets, thumb, pool, ten, kind, "first" if order == "after" else "last")
            r.finish_start(pixels)
            runs += 1
            visits += r.visits
            deliveries += r.delivered
            early += r.exits
            expiries += len(r.expiries)
            if dest and not thumb and ten and kind == 14 and order == "before":
                heap = "nested" if pool else "fallback"
                snapshot(r, pixels, dest, f"{heap}-{name}", "v39")
        print("PASS:", pool, thumb, ten, kind, order, "eight resource schedules")
    if dest:
        check_frames(dest)
    v.require((runs, visits, deliveries, early, expiries) == (256, 832, 128, 64, 384),
              "resource coverage")
    print("PASS: 256 starts, 832 visits, 128 direct handoffs, 64 early returns, 384 expiries")
    print("LIMIT: peer arrivals, queue inputs, tasks, selected resource work and services supplied.")


if __name__ == "__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))
