# SPDX-License-Identifier: GPL-2.0-or-later
"""V40. Follow the 5DS.114 ring request and supply peer words through the IPC vector."""
from collections import deque
from hashlib import sha256
from itertools import product
from pathlib import Path
import sys

from unicorn import UC_HOOK_MEM_WRITE
from unicorn.arm_const import (UC_ARM_REG_CPSR, UC_ARM_REG_LR, UC_ARM_REG_PC, UC_ARM_REG_R0,
                               UC_ARM_REG_R1, UC_ARM_REG_R2, UC_ARM_REG_SP)

from test_startup_queue import OWNER, POST, RECV, SEQ, SWITCH
from test_startup_resource import (CURRENT, DEBUG, FIELD, FLAGS, KEY, LOG, MSG, PEER, PNG, QUEUE,
                                   SLOT, STOP, Resources, bundle, expected_pixels, neutral,
                                   snapshot, stock, v, verify_v33, words)
from test_startup_serial import SerialStartup, VECTOR
from test_startup_worker import EVENT, RW, WORKER

REGION, PAGE = 0x328500, 0x40330000
CTX, MACHINE, IPC, THREAD = 0x328000, 0x328080, 0x328100, 0x328200
JOB, ENVELOPE, RING, TOP = 0x328300, 0x328400, 0x328800, 0x32b000
INBOX, HANDLE = QUEUE+132, 0xa000a
LINK, PORT, RX = 0xaf48, 0xd0034000, 0x35
REQUEST, BULK = 0x4802, 0xfff2
DONE, ACK_SEM = 0x8a, 0x329000
SEM = ACK_SEM+24
SYNC = [(0x18c0, 0x190c), (0x1cf0, 0x1cf4), (0x80001fc4, 0x80002044),
        (0x80004dec, 0x80004e6c), (0x19b6, 0x1a60), (0x2f64, 0x2f80),
        (0x1cd8, 0x1cdc), (0x1ce0, 0x1ce4), (0x8000208a, 0x800020f0),
        (0x80004da4, 0x80004dd6), (0x80004ea8, 0x80004f44), (0x80001a52, 0x80001bb6),
        (0x8000864c, 0x80008680), (0x800068b0, 0x800068f6)]
INIT = [(0xfe0ef826, 0xfe0ef832), (0xfe3f3fe8, 0xfe3f3fec), (0x80003e4a, 0x80003f40),
        (0x80007e58, 0x80007e84), (0x80006d98, 0x80006d9c), (0x23c2, 0x23f8),
        (0x80006f4c, 0x80006f50), (0x80005fd8, 0x8000604c), (0x80006070, 0x800060ba),
        (0x80008890, 0x800088c0), (0x800089ac, 0x800089c0), (0x80008694, 0x800086e6),
        (0x80006ffc, 0x80007000)]
SEND = [(0xfe46cdf2, 0xfe46cdfe), (0x8000351e, 0x80003568), (0x8000442e, 0x800044cc),
        (0x80003c6a, 0x80003c6e),
        (0x80003cb0, 0x80003cb2), (0x80006fec, 0x80006ff0), (0x80003e6a, 0x80003e6c),
        (0x80003e0c, 0x80003e4a),
        (0x80003d74, 0x80003d78), (0x80006d90, 0x80006d94), (0x2338, 0x23c2),
        (0x80007ef0, 0x80007f60), (0x80007f88, 0x80007fb8), (0x80006360, 0x800063ce),
        (0x800066c8, 0x800066f6), (0x8000673e, 0x80006746), (0x800067d0, 0x8000680a),
        (0x80006252, 0x80006310), (0x800088ca, 0x80008908), *WORKER[2:4],
        (SWITCH, SWITCH+10), (0xfe27d9c4, 0xfe27d9f0)]
RECEIVE = [(0x80008858, 0x80008890), (0x800060ba, 0x80006252), (0x80003cb2, 0x80003e0c)]
INFO = (0x8000702c, (0x3f, 1), 0)
DRIVER = (0x8000702c, (0x3e, 1), 0)
HOLD = (0x80006fdc, (0x3e,), 0)
ALLOC = 0x80009354
UNLOCK = [(0x80007004, (0x64,), 0), (0x80006d06, (0x3e,), 0)]
WAIT, RETURN, POSTED = 0x800062ec, 0xfe0efeb2, 0xfe0efeca
WIRE = [0x2000000 | BULK, 0x400001c, 0x8000000 | REQUEST, 0x8000100,
        0x8000000, 0x8000000 | (PAGE >> 16), 0x8001000] + [0x8000000]*9
EARLY = ("inside", "returning", "pending")
BLOCKED = ("pending", "blocked")
CASES = (*EARLY, "split", "blocked", "poll", "quiet", "declined")


class Request(Resources):
    watching = False

    def initialize_link(self):
        cpu = self.cpu
        for page, length in ((CTX, TOP-CTX), (PORT, 4096), (0xd4010000, 4096)):
            cpu.mem_map(page, length, RW)
        self.copy(0x5490, 0xfeeaa720+0x5490-0x4000, 12)
        self.store(0x46b4, 2)
        cpu.mem_write(0x5d38, words(ACK_SEM, ACK_SEM, SEM))
        cpu.mem_write(ACK_SEM, words(0, SEM, 0, 0, 0, 0xff0000))
        cpu.mem_write(SEM, words(ACK_SEM, 0, 0, 0, 0, 0xff0000))
        self.store(0x46bc, 5)
        cpu.mem_write(0x5d54, words(INBOX, INBOX))
        self.store(INBOX+40, 0xff)
        title = self.load(0x8000cb2c)
        with self.allow(*INIT):
            self.pending = deque([
                HOLD, (0x8000701c, (68,), CTX), (0x8000af20, (CTX, 68), self.zero),
                (0x10ea, (32,), MACHINE), (0x10ea, (24,), IPC), (0x1b90, (2048,), RING),
                (0x203c, (title, 14, 0, 0x24db, IPC), 0x19c),
                (0x80006dac, (), 0x62),
                *((0x80006fe4, (None, value), 0x64+2*i) for i, value in enumerate([1, 0, 1, 0, 0]) if i != 1),
                DRIVER, (0x1d24, (RX,), 0), INFO,
                *((0x1d24, (line,), 0) for line in (0x8a, 0x102, 0x41))])
            cpu.reg_write(UC_ARM_REG_SP, TOP)
            cpu.emu_start(0xfe0ef827, 0xfe0ef832, count=1500)
        v.require(cpu.reg_read(UC_ARM_REG_PC) == 0xfe0ef832 and not self.pending
                  and self.load(0x5490) == CTX and self.load(CTX+4) == IPC
                  and self.load(CTX+8) == MACHINE and self.load(CTX+12) == 0x80003639
                  and self.load(MACHINE+16) == 0x8000cd28 and self.load(IPC+16) == HANDLE
                  and self.load(IPC+20) == 0x80003e0d and self.load(VECTOR+RX*8) == 0x80008859
                  and self.load(0xb060) == 0x800060bb and self.load(LINK+28) == 0x80003cb3,
                  "IPC configuration")
        v.require(not self.load(0x5d54) and self.load(VECTOR+DONE*8) == 0x8000864d
                  and self.load(CTX+20) == 0xc0002 and self.load(LINK+8) == 0xe0004
                  and all(self.load(a+12) == 1 and not self.load(a+8) for a in (ACK_SEM, SEM)),
                  "IPC signal setup")
        self.swaps, self.transmit, self.transport = [], [], []
        self.watching = True
        # Start with the supplied IPC task runnable. Its own empty receive
        # sleeps and returns to the sequencer through a supplied first frame.
        row = self.set_ready(THREAD, 14)
        self.store(CURRENT, THREAD)
        self.store(CURRENT+12, row)
        self.store(OWNER+80, TOP-8192-64)
        cpu.mem_write(TOP-8192-8, words(STOP | 1, 0x73))
        cpu.reg_write(UC_ARM_REG_CPSR, 0x73)
        cpu.reg_write(UC_ARM_REG_SP, TOP)
        cpu.reg_write(UC_ARM_REG_R0, IPC)
        cpu.reg_write(UC_ARM_REG_LR, STOP | 1)
        cpu.emu_start(0x24db, STOP, count=1500)
        v.require(cpu.reg_read(UC_ARM_REG_PC) == STOP and self.load(INBOX) == THREAD
                  and self.swaps == [OWNER] and self.load(CURRENT) == OWNER, "IPC not waiting")
        cpu.hook_add(UC_HOOK_MEM_WRITE, self.record, begin=PORT+20, end=PORT+23)

    def record(self, cpu, access, addr, size, value, unused):
        v.require(addr == PORT+20 and size == 4 and self.load(CURRENT) == THREAD, "transport write")
        self.transmit.append(value)

    def early_arrival(self):
        return self.schedule in EARLY

    def initial_steps(self):
        steps = super().initial_steps()
        pos = next(i for i, s in enumerate(steps) if s[0] == 0xfe3f4278)
        v.require(steps[pos-1][0] == 0xfe46cdf0 and steps[pos+1] == (0x10ea, (16,), MSG),
                  "request region or local post")
        # V39's direct dispatcher injection stays disabled. Offset only the
        # allocator's next result when an interrupt will use the first slot.
        if self.early_arrival():
            self.initial_depth = 2
            steps[pos+1] = (0x10ea, (16,), MSG+16)
        services = [DEBUG, (0x8000702c, (0x3f, 2), 0)]
        if self.schedule == "declined":
            services += [(ALLOC, (48,), 0), (LOG, (0x8b, 6, None, 5, 0x2a9), 0)]
        else:
            services += [(ALLOC, (48,), JOB), (0x10ea, (16,), ENVELOPE), (0x1284, (ENVELOPE,), 0),
                         INFO, HOLD, (0x10ea, (16,), ENVELOPE+16), (0x1284, (ENVELOPE+16,), 0),
                         INFO, DRIVER, HOLD, (0x8000700c, (0x64, 30000), 0), DRIVER]
            services += [DRIVER]*(64 if self.schedule == "poll" else 16)
            if self.schedule in BLOCKED:
                services += [(0x80006f84, (None, None), self.now), (0x80006e04, (30, 0), 0)]
            else:
                services += UNLOCK
        steps[pos-1:pos+1] = services
        return steps

    def run_stage(self, start):
        if start != 0xfe0fce89:
            return super().run_stage(start)
        cpu = self.cpu
        cpu.emu_start(start, 0xfe0efe72, count=5000)
        v.require(cpu.reg_read(UC_ARM_REG_PC) == 0xfe0efe72 and not self.depth(),
                  "resource construction")
        # Replay the earlier IPC installation as a separate fragment. Reuse
        # the existing scheduler and allocate a fifth queue after V39's four.
        frame, steps, self.stop_at = cpu.context_save(), self.pending, None
        with self.allow(*SEND, *SYNC):
            self.initialize_link()
            cpu.context_restore(frame)
            self.pending, self.stop_at = steps, RECV
            # Model a ring object. Let the native getter return pointer, length.
            cpu.mem_map(PAGE, 4096, RW)
            self.store(0x455c, REGION)
            self.store(REGION+24, PAGE)
            self.store(PAGE+4, 4096)
            self.ops = []
            self.kernel = bytes(cpu.mem_read(0x80000800, 2048))
            self.polls_seen = self.replies = self.waits = self.local = 0
            self.requests = []
            self.run_request()
        self.watching = False
        self.verify_transport()

    def run_request(self):
        name, cpu = self.schedule, self.cpu
        start = 0xfe0efe73
        if name != "declined":
            cpu.emu_start(start, WAIT, count=10000)
            v.require(cpu.reg_read(UC_ARM_REG_PC) == WAIT and self.load(CURRENT) == THREAD
                      and not self.depth() and not self.load(SEM+8) and self.swaps == [OWNER, THREAD]
                      and self.transmit == WIRE and self.load(0xd40100a8) == 0x100, "send boundary")
            if name == "inside":
                self.incoming(0, WAIT)
            if name == "split":
                self.incoming(1, WAIT, range(3))
            if name not in BLOCKED:
                self.complete(WAIT)
            cpu.emu_start(WAIT | 1, RETURN, count=3000)
            v.require(cpu.reg_read(UC_ARM_REG_PC) == RETURN and self.load(CURRENT) == OWNER
                      and not cpu.reg_read(UC_ARM_REG_R0) and not self.local
                      and self.depth() == int(name == "inside"), "send return")
            if name in BLOCKED:
                v.require(self.load(SEM) == THREAD and self.load(SEM+8) == 0xffffffff
                          and not self.load(INBOX+12) and self.waits == 0, "IPC did not block")
            if name in ("returning", "pending"):
                self.incoming(0, RETURN)
            start = RETURN | 1
        cpu.emu_start(start, POSTED, count=3000)
        v.require(cpu.reg_read(UC_ARM_REG_PC) == POSTED and self.local == 1
                  and self.depth() == self.initial_depth, "local event")
        if name in BLOCKED:
            self.complete(POSTED)
        if name == "split":
            self.incoming(1, POSTED, range(3, 4))
            self.initial_depth = 2
        cpu.emu_start(POSTED | 1, STOP, count=5000)

    def now(self, seconds, ns):
        self.store(seconds, 0)
        self.store(ns, 0)
        return 0

    def complete(self, pc):
        steps, self.pending = self.pending, deque()
        after = [(0x80006f3c, (0, 0), 0), *UNLOCK] if self.schedule in BLOCKED else []
        before = self.depth()
        with self.ticking():
            SerialStartup.irq(self, DONE, INFO, DRIVER, *after, interrupted=pc)
        self.pending = steps
        v.require(self.load(SEM+8) == int(not after) and self.depth() == before, "send completion")

    def incoming(self, index, resume=None, positions=range(4)):
        packet = (0x2000000 | KEY, 0x4000004, 0x8001234, 0x8000000)
        self.receive_words(packet, 0x1234, index, resume, positions)

    def receive_words(self, packet, expected, index, resume, positions, *, registered=True):
        # These words and their arrival times are external inputs. Only the
        # last interrupt may route the assembled four-byte control message.
        calls, self.pending = self.pending, deque()
        if positions.start == 0:
            self.store(PEER-4, PEER-16)
            self.store(PEER, 0xffffffff)
        old, previous = self.depth(), self.load(SLOT+28)
        finish = [(0x80006fc4, (0x3e,), 0), INFO, DEBUG]
        if not registered:
            finish.append((0x8000702c, (0x40, 6), 0))
        finish.append((0x1284, (PEER-16,), 0))
        if registered:
            finish.append((0x10ea, (16,), MSG+16*index))
        with self.allow(*RECEIVE), self.ticking():
            for n in positions:
                self.store(PORT+0x48, packet[n])
                services = ([HOLD], [(ALLOC, (4,), PEER), DRIVER], [], finish)[n]
                SerialStartup.irq(self, RX, DRIVER, DRIVER, *services, interrupted=resume)
                v.require(self.depth() == old+int(n == 3 and registered), "receive order")
        self.pending = calls
        if positions.stop == 4:
            v.require(self.load(SLOT+28) == (expected & 15 if registered else previous)
                      and self.load(PEER) == expected
                      and not self.load(LINK) and not self.load(LINK+32), "receive state")
        else:
            size = 4 if positions.stop >= 2 else 0
            v.require(self.load(LINK) == ((size << 16) | KEY)
                      and self.load(LINK+32) == (PEER if size else 0)
                      and self.load(LINK+36) == int(positions.stop == 3)
                      and self.load(SLOT+28) == previous and not self.replies,
                      "unexpected partial message")

    def verify_transport(self):
        accepted = self.schedule != "declined"
        blocked = self.schedule in BLOCKED
        v.require(self.requests == [REQUEST, 0x280b, 0x4805, 0x480a]
                  and self.swaps == [OWNER]+[THREAD, OWNER]*accepted+[OWNER]*blocked
                  and self.transport == [1, 3]*accepted and self.waits == int(accepted)
                  and self.transmit == WIRE*accepted and not self.load(SEM+8)
                  and self.polls_seen == len(self.transmit)*(4 if self.schedule == "poll" else 1)
                  and self.load(CURRENT) == OWNER and self.load(INBOX) == THREAD
                  and self.load(INBOX+24) == 0x10001*accepted
                  and self.load(MACHINE+28) == int(accepted) and self.load(CTX+28) == JOB*accepted,
                  "transport history")

    def setup_worker(self):
        self.early = self.early_arrival()
        super().setup_worker()
        if self.schedule == "split":
            v.require(self.load(MSG+20) == EVENT, "missing split delivery")
            self.events_in.append(EVENT)

    def client(self):
        name = self.schedule
        self.process()
        if self.early:
            self.process()
            v.require(self.gates == [0] and self.exits == 1 and self.load(FIELD)
                      and not self.posts and not self.depth(), "premature completion")
            if name != "returning":
                self.expire(False)
                v.require(not self.depth() and self.load(FIELD), "unexpected automatic retry")
        if name in ("quiet", "declined"):
            mask = self.load(SEQ+32)
            with self.ticking():
                for _ in range(110):
                    self.pulse()
                    v.require(self.load(SEQ+32) == mask and mask & 0x200 and not self.depth()
                              and self.load(FIELD) and not self.posts and not self.load(0x5cb0),
                              "unexpected response in quiet interval")
        if name != "split":
            self.incoming(self.posted)
            self.events_in.append(EVENT)
            self.posted += 1
        self.process()
        if name == "returning":
            v.require(self.load(FIELD) and not self.depth(), "repeat was not deferred")
            self.events_in.append(EVENT)
            self.expire(True)
            self.process()
        v.require(not self.load(FIELD), "no resource completion")

    def revisit(self):
        self.expire(False)
        self.verify_transport()
        v.require(self.gates == ([0, 1] if self.early else [1])
                  and self.visits == self.posted == len(self.events_in) and not self.depth()
                  and self.exits == int(self.early) and self.replies == 1+int(self.early)
                  and len(self.expiries) == self.replies, "resource history")

    def step(self, cpu, pc, size, data):
        if pc == 0x80006fe4 and cpu.reg_read(UC_ARM_REG_LR) in (0x80003ec1, 0x80006003):
            return
        if pc == 0xfe3f4278 and cpu.reg_read(UC_ARM_REG_R0) == REQUEST:
            v.require(self.watching and cpu.reg_read(UC_ARM_REG_LR) == 0xfe0efeb3,
                      "extra ring request")
        if pc == 0xfe414ae8:
            v.require(self.line == RX and self.load(0x44d0) == 1
                      and cpu.reg_read(UC_ARM_REG_R0) == PEER, "input outside IPC interrupt")
            self.replies += 1
        if self.watching:
            if pc in (0x80007004, 0x8000700c) and cpu.reg_read(UC_ARM_REG_R0) == self.load(LINK+8):
                return
            if pc == 0xfe46cdf0 and cpu.reg_read(UC_ARM_REG_LR) == 0xfe0efea3:
                return
            if pc == SWITCH:
                self.swaps.append(self.load(CURRENT))
            if pc == 0xfe3f4278:
                self.requests.append(cpu.reg_read(UC_ARM_REG_R0))
                if cpu.reg_read(UC_ARM_REG_LR) == 0xfe0efeb3:
                    v.require(self.requests == [REQUEST] and cpu.reg_read(UC_ARM_REG_R1) == PAGE
                              and cpu.reg_read(UC_ARM_REG_R2) == 4096, "ring request")
                    return
            if pc in (POST, RECV) and cpu.reg_read(UC_ARM_REG_R0) == HANDLE:
                return
            if pc == 0x80003e0c:
                self.transport.append(cpu.reg_read(UC_ARM_REG_R1))
            if pc == 0x800088f0:
                self.polls_seen += 1
                ready = self.schedule != "poll" or self.polls_seen % 4 == 0
                self.store(PORT+32, 16 if ready else 0)
            if pc == 0x800062f0:
                v.require(self.load(CURRENT) == THREAD and not cpu.reg_read(UC_ARM_REG_R0),
                          "semaphore wait")
                self.waits += 1
            if pc == 0xfe0efec6:
                self.local += 1
        super().step(cpu, pc, size, data)


def check_frames(dest):
    names = {f"v40-{heap}-{case}.png" for heap in ("nested", "fallback") for case in CASES}
    v.require({p.name for p in dest.iterdir()} == names, "V40 capture set")
    for name in names:
        v.require(sha256((dest/name).read_bytes()).hexdigest() == PNG, "changed frame " + name)


def main(out, rom, dest=None):
    if dest:
        v.require(not dest.exists(), "choose a fresh capture directory")
        neutral()
    data = bundle(out, rom, verify_v33)
    pixels, packets = expected_pixels(*data[1:3]), stock(data[0])
    runs = sends = polls = writes = early = inputs = visits = ticks = 0
    for pool, thumb, ten, kind, order in product(FLAGS, FLAGS, FLAGS, (0, 14), ("before", "after")):
        for name in CASES:
            class Probe(Request):
                source_order, schedule = order, name

            r = Probe(data, packets, thumb, pool, ten, kind, "first" if order == "after" else "last")
            r.finish_start(pixels)
            v.require(len(r.transmit) == 16*r.waits, "extra IPC writes after startup")
            runs += 1
            sends += r.waits
            polls += r.polls_seen
            writes += len(r.transmit)
            early += r.exits
            inputs += r.replies
            visits += r.visits
            ticks += r.ticks
            if dest and not thumb and ten and kind == 14 and order == "before":
                heap = "nested" if pool else "fallback"
                snapshot(r, pixels, dest, f"{heap}-{name}", "v40")
        print("PASS:", pool, thumb, ten, kind, order, "eight request schedules")
    if dest:
        check_frames(dest)
    v.require((runs, sends, polls, writes, early, inputs, visits, ticks)
              == (256, 224, 5120, 3584, 96, 352, 640, 10912), "request coverage")
    print("PASS: 256 starts, 224 descriptors, 32 allocation declines, 5120 polls, 3584 writes")
    print("PASS: 352 supplied messages, 96 early returns, 640 resource visits, 10912 timer ticks")
    print("LIMIT: peer timing, completion interrupts, device state, tasks and services supplied.")


if __name__ == "__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))
