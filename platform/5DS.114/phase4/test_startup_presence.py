# SPDX-License-Identifier: GPL-2.0-or-later
"""V47. Follow the three presence fields into FileMgr and run the first device handler."""
from collections import deque
from hashlib import sha256
from itertools import product
from pathlib import Path
import sys

from unicorn.arm_const import (UC_ARM_REG_LR, UC_ARM_REG_PC, UC_ARM_REG_R0, UC_ARM_REG_R4,
                               UC_ARM_REG_R6, UC_ARM_REG_R7, UC_ARM_REG_SP)

from test_services import REGS, STACK, STOP
from test_startup_drives import (ALLOC, BRIDGE, DEVICE, DRIVE, FLAGS, FM, FM_TASK, GIVE, LOCK,
                                 LOCKED, LOG, LOG1, LOG3, NODE, PNG, QUEUE, ROOT, ROUTE, SEND,
                                 SEQ, SLOT, STAGE, TAKE, Defaults, Drives, Measured, bundle,
                                 expected_pixels, neutral, snapshot, stock, v, verify_v33)
from test_startup_defaults import MATCH, SET
from test_startup_heap import LOCK as INTERRUPTS, PM_TASK, StartupHeap, words

TABLE, ROW = 0xfe9fc634, 23
INDEX, DATA, RECORD, OWNER = SLOT+0x400, SLOT+0x700, SLOT+0x800, SLOT+0x900
KEYS = (0x8000001d, 0x8000001e, 0x8000001f)
SOURCE = [(0xfe2debec, 0xfe2dec12), (0xfe350a5a, 0xfe350b1c),
          (0xfe34efb8, 0xfe34f0bc), (0xfe2e1350, 0xfe2e1406), (0xfe34d714, 0xfe34d8b2)]
TYPES = [(0xfe2e357a, 0xfe2e35e0), (0xfe2e3444, 0xfe2e3476), (0xfe516b74, 0xfe516b7a), (0xfe2e3504, 0xfe2e3514),
         (0xfe2f2062, 0xfe2f2074), (0xfe2f252c, 0xfe2f2812)]


class Presence(Drives):
    scenario = "absent"
    registering = False
    decoding = False

    def initial_messages(self):
        super().initial_messages()
        self.present = self.scenario != "absent"
        self.values = (int(self.present), 0, 0)
        self.deliveries, self.power = [], []
        self.observed = []
        self.code.extend(SOURCE+TYPES)
        self.install()

    def install(self):
        # Run exactly the three adjacent registrations in the class-1 loop.
        cpu = self.cpu
        saved = cpu.context_save()
        self.store(0xa350, INDEX)
        self.pending = deque()
        for i, key in enumerate(KEYS):
            row = TABLE+16*(ROW+i)
            addr = RECORD+36*i
            v.require(cpu.mem_read(row, 16) == words(1, 0x20+i, key, 0), "presence row")
            self.pending.extend([(ALLOC, (36,), addr), (0xfe3f4528, (addr+4, row+12, 4), self.copy),
                                 (ALLOC, (24,), OWNER+24*i)])
        cpu.reg_write(UC_ARM_REG_SP, STACK-32)
        cpu.reg_write(UC_ARM_REG_R4, ROW)
        cpu.reg_write(UC_ARM_REG_R6, TABLE)
        cpu.reg_write(UC_ARM_REG_R7, 0xa33c)
        self.registering = True
        cpu.emu_start(0xfe2debed, STOP, count=5000)
        self.registering = False
        v.require(cpu.reg_read(UC_ARM_REG_PC) == 0xfe2dec0c and not self.pending, "owner loop")
        cpu.context_restore(saved)
        for i, key in enumerate(KEYS):
            v.require(self.load(INDEX+4*(ROW+i)) == OWNER+24*i
                      and cpu.mem_read(RECORD+36*i, 12) == words(key, 0, 4)
                      and self.load(RECORD+36*i+24) == OWNER+24*i, "owner registration")

    def step(self, cpu, pc, size, data):
        if self.registering and pc == 0xfe2dec0c and cpu.reg_read(UC_ARM_REG_R4) == ROW+2:
            cpu.emu_stop()
            return
        if self.decoding:
            if pc == 0xfe2e1350:
                sp = cpu.reg_read(UC_ARM_REG_SP)
                group, code = cpu.reg_read(REGS[3]), self.load(sp)
                self.fields.append((group, code))
                if group != 1 or code not in (32, 33, 34):
                    # Bound the other fields at resolution and publication.
                    self.store(cpu.reg_read(REGS[0]), DATA+64)
                    cpu.reg_write(UC_ARM_REG_R0, 0)
                    cpu.reg_write(UC_ARM_REG_PC, cpu.reg_read(UC_ARM_REG_LR))
                    return
            if pc in (0xfe34d820, 0xfe34d714):
                key = cpu.reg_read(REGS[1])
                if not key:
                    cpu.reg_write(UC_ARM_REG_R0, self.machine_addr)
                    cpu.reg_write(UC_ARM_REG_PC, cpu.reg_read(UC_ARM_REG_LR))
                    return
                self.observed.append((pc, key))
        if pc == 0xfe5a7d28 and cpu.reg_read(REGS[0]) in KEYS:
            key, owner, ptr, length = (cpu.reg_read(r) for r in REGS)
            i = KEYS.index(key)
            v.require(owner == FM and ptr == RECORD+36*i+4 and length == 4
                      and self.load(ptr) == self.values[i], "presence subscriber")
            self.deliveries.append(key)
            self.pending.appendleft((STAGE, (FM_TASK, FM, 1, key, ptr), 0))
            return
        super().step(cpu, pc, size, data)

    def observe(self, cpu, pc, size, event):
        if event == "default" and cpu.reg_read(REGS[0]) == KEYS[0]:
            self.power.append(self.load(cpu.reg_read(REGS[2])))
            return
        super().observe(cpu, pc, size, event)

    def extra_notice(self, kind, slot):
        v.require((kind, slot) == (13, 0), "earlier notice")
        pm = self.manager_addr
        self.cpu.mem_write(DATA+3, bytes(self.values))
        self.call(0xfe465d3f, (2, 13, 39, DATA, 0), None,
                  (STAGE, (PM_TASK, pm, 10, self.buffer, 20), 0))
        self.fields = []
        self.decoding = True
        self.call(0xfe465ab9, (pm, 10, self.buffer, 20), self.machine_addr,
                  (0xfe3f44e8, (None, 0xfe9fb7f8, 312), self.copy),
                  (0xfe3f43c0, (DATA,), 0), (LOG, (1, 3), 0), (LOG, (1, 3), 0),
                  *INTERRUPTS, limit=20000)
        self.decoding = False
        v.require(len(self.fields) == 26 and self.fields[1:4] == [(1, 32), (1, 33), (1, 34)]
                  and self.observed == [(pc, k) for k in KEYS for pc in (0xfe34d820, 0xfe34d714)]
                  and tuple(self.load(RECORD+36*i+4) for i in range(3)) == self.values
                  and not self.load(pm+24) and not self.deliveries, "kind 13 presence")

    def previous_clients(self):
        if self.nodes:
            return
        self.nodes = {k: [] for k in KEYS}
        StartupHeap.previous_clients(self)

    def setup(self):
        steps = [(0xfe1e30b4, (), 0), (0xfe465566, (None, 0, 0xfe51669d), 0),
                 (0xfe465566, (None, 0, 0xfe516699), 0), LOG1, (0xfe3f4460, (None, 100), QUEUE),
                 (0xfe3f44d0, (None, 1), LOCK), (0xfe565928, (66,), 0),
                 (0xfe565952, (65, 2, 0xfe3dd73d, 0xfe3dd7d1, 0xfe2e341f), 0),
                 (0xfe565952, (66, 0, 0xfe301579, 0xfe3015dd, 0xfe2e33e5), 0),
                 (ALLOC, (16,), SLOT), LOG1, (ALLOC, (16,), SLOT+16), LOG1,
                 (0xfe3f4478, (None, 28, 0x1000, 0xfe28e9b7, 0), 0x184)]
        for i in range(2):
            device = DEVICE+192*i
            steps.extend([(ALLOC, (192,), device), (0xfe3f4518, (device, 192), self.zero)])
            if i:
                steps.append((0xfe2f32d0, (device,), 0))
            else:
                steps.extend([(0xfe3e0314, (device,), 0), (0xfe46587a, (None, 0xfe2f1f8d), 0)])
            steps.extend([LOG1, (ALLOC, (20,), NODE+20*i), LOG1])
        return [*steps, LOG1]

    def call(self, name, args, expected, *calls, **opts):
        if name == 0xfe5a7dc7 and args[1] == 2:
            v.require(calls[1] == (0xfe46e86a, (0x24, 28, DRIVE), 0), "registration")
            steps = [calls[0], *self.setup(), calls[2]]
            tail = calls[3:]
            if self.present:
                v.require(tail[0] == (0xfe46e8d8, (1, 0, 0), 0), "prepare request")
                steps.extend([(LOG, (0x21, 1), 0), LOCKED, LOG1, LOG1, LOG1,
                              (SEND, (QUEUE, ROOT+32, 0), self.drive_send)])
                tail = tail[1:]
            self.routing = True
            with self.allow(*ROUTE):
                Defaults.call(self, name, args, expected, *steps, *tail, limit=10000)
            self.routing = False
            v.require(self.load(0xa9ec) == DRIVE and self.load(ROOT+8) == BRIDGE
                      and self.load(ROOT) == NODE and self.load(NODE+12) == 0xfe2f252d
                      and self.load(NODE+32) == 0xfe2f36e9 and self.load(DEVICE+124) == 3
                      and self.load(DEVICE+192+124) == 1 and self.load(0xaa00) == 0xfe2e3425 and self.load(ROOT+4) == SLOT
                      and list(self.mail) == ([(8, SLOT)] if self.present else []), "drive registration")
        else:
            Defaults.call(self, name, args, expected, *calls, **opts)

    def worker(self, kind):
        v.require(kind == 8 and list(self.mail) == [(8, SLOT)], "drive command")
        steps = [LOG1, LOG1, LOG1, (0xfe3f4480, (LOCK,), 0),
                 (0xfe31011e, (), 0), LOG1, LOG1, (LOG, (0x22, 3), 0),
                 (0xfe2befd8, (0, DEVICE), 0), (0xfe3de25e, (0xfe74bdcc, 4, 0), 0)]
        poll = (0xfe3de25e, (0xfe74bdcc, 4, 0), 0)
        for attempt in range(3):
            steps.append((0xfe2bfb7e, (0,), 0))
            if self.scenario != "error" and (attempt == 2 or self.scenario == "mounted"):
                steps.extend([(poll[0], poll[1], 4), (0xfe3de25e, (0xfe74be1c, 1, 0), 0)])
                break
            steps.extend([poll, (0xfe3f4500, (10,), 0)]*500)
            steps.append((0xfe2bfbdc, (0,), 0))
        if self.scenario == "error":
            steps.extend([(LOG, (0x22, 6), 0), (0xfe2bfbdc, (3,), 0), LOG3, (0xfe3f5066, (1,), 0),
                          (0xfe5ab17c, (0x82104001,), 0), (STAGE, (FM_TASK, FM, 6, 1, 1), 0)])
        else:
            steps.extend([(0xfe30fdcc, (3, DEVICE+104), 0), (0xfe30fca4, (3, 0), 0),
                          (0xfe30fe6a, (3, None), 1), (LOG, (0x22, 6), 0),
                          (0xfe2f218a, (DEVICE, NODE, SLOT, 512, 0), 0),
                          (0xfe2f2074, (DEVICE, 0, 0), 1)])
            steps.extend([(0xfe2bf276, (DEVICE, 0), 0), (0xfe48b714, (DEVICE+156, None, 65), 0),
                          (0xfe267ebe, (DEVICE, DEVICE+156, 0, 0), 0),
                          (0xfe51640c, (0,), 0), (0xfe2bf1ac, (DEVICE, 0), 0),
                          (0xfe46eb84, (0,), 0), (0xfe46ebaa, (0,), 0), (0xfe46eb9c, (0,), 0),
                          LOG3, (STAGE, (FM_TASK, FM, 6, 0, 1), 0),
                          (0xfe28f686, (0,), 0), (LOG, (0x22, 3), 0)])
        self.pending = deque(steps)
        self.routing = True
        cpu = self.cpu
        cpu.reg_write(UC_ARM_REG_SP, SLOT+4096)
        with self.allow(*ROUTE):
            cpu.emu_start(0xfe28e9b7, STOP, count=40000)
        self.routing = False
        v.require(not self.pending and cpu.reg_read(UC_ARM_REG_PC) == 0xfe28ea40
                  and not self.mail,
                  "drive task did not finish")

    def check_file(self):
        v.require(self.deliveries == list(KEYS) and self.power == [self.values[0]] and len(self.file_queue) == 27,
                  "presence defaults")
        self.present = self.present and self.timing != "late"
        v.require([p[1] for p in self.file_queue] == ([1]*25+[0, 2] if self.timing == "early" else [0, 2]+[1]*25),
                  "presence order")
        while self.file_queue:
            packet = self.file_queue[0]
            if packet[1] == 1 and packet[2] in KEYS:
                level = 3 if packet[2] == KEYS[2] else 2
                self.call(0xfe5a7dc7, self.file_queue.popleft(), self.file, TAKE, (LOG, (0x24, level), 0), GIVE)
            else:
                self.dispatch_file()
        self.remaining = (0x80 if self.timing == "late" else 0) | (0x2000 if self.present else 0)
        if self.present and self.scenario in ("mounted", "retry"):
            self.worker(8)
            self.dispatch_file()
            self.remaining &= ~0x2000
        if self.present and self.scenario == "error":
            self.worker(8)
            packet = self.file_queue.popleft()
            v.require(packet == (FM, 6, 1, 1) and self.load(FM+0xf0) == 1, "drive error")
            self.in_file = True
            self.call(0xfe5a7dc7, packet, self.file, LOG3, (LOG, (0x24, 5), 0),
                      (0xfe3fb3d8, (), 0), (0xfe31dd30, (FM, 1), 0), LOG3,
                      *((SET, (key, None, 4), 0) for key in
                        (0x80000020, 0x2010006, 0x2010000, 0x2010010, 0x2010015)),
                      *MATCH, (0xfe3fb3f6, (), 0), limit=5000)
            self.in_file = False
            self.remaining &= ~0x2000
            v.require(self.writes == [(0x80000021, 0), (0x80000020, 2), (0x2010006, 0),
                                      (0x2010000, 0), (0x2010010, 0), (0x2010015, 0)]
                      and self.decisions[-1] == (0xfe31eb32, 1, 0x2000)
                      and self.completions[-1] == (0xfe31eb4f, 0x2000)
                      and self.load(self.file+28) == 2 and self.load(FM+0xd0) == 1, "error completion")
        early = self.timing != "late"
        expected = [(0xfe31d1c7, 0x80)] if early else []
        drive = self.present
        writes = [(0x80000021, 0)]
        bridge, events = [], []
        if not drive:
            writes.insert(0, (0x80000020, 0))
            expected.append((0xfe31eac9, 0x2000))
        elif self.scenario != "held":
            expected.append((0xfe31eb4f, 0x2000))
            error = self.scenario == "error"
            writes.extend([(0x80000020, 2 if error else 1), (0x2010006, 0),
                           (0x2010000, 0), (0x2010010, 0), (0x2010015, 0)])
            bridge = [(0, 1, 0, 8), (1, 5, 0, 8)] if error else [(0, 1, 0, 8), (0, 2, 0, 8), (0, 5, 0, 8)]
            events = [(1, 15, 1, 0)] if error else [(0, 15, 1, 0x1000), (0, 8, 1, 0)]
        v.require(self.completions == expected and self.writes == writes
                  and self.bridge == bridge and self.drive_events == events
                  and tuple(self.load(FM+0xcc+0x6c*i) for i in range(3)) == self.values
                  and self.load(FM+0xd0) == int(drive and self.scenario != "held")
                  and self.load(self.file+28) == (1 if self.scenario == "held" else 2)
                  and not self.file_queue and list(self.mail) == ([(8, SLOT)] if self.scenario == "held" else [])
                  and self.load(SEQ+32) == 0x100000 | self.remaining, "drive wait or event order")


CASES = {"absent": 0, "mounted": 0, "retry": 0, "error": 0, "held": 0x2000, "late": 0x80}


def check_frames(dest):
    names = {f"v47-{heap}-{name}.png" for heap in ("nested", "fallback")
             for name, pending in CASES.items() if not pending}
    v.require({p.name for p in dest.iterdir()} == names, "V47 capture set")
    for name in names:
        v.require(sha256((dest/name).read_bytes()).hexdigest() == PNG, "changed frame " + name)


def main(out, rom, dest=None):
    if dest:
        v.require(not dest.exists(), "choose a fresh capture directory")
        neutral()
    data = bundle(out, rom, verify_v33)
    pixels, packets = expected_pixels(*data[1:3]), stock(data[0])
    counts = {0: 0, 0x80: 0, 0x2000: 0}
    for name, pending in CASES.items():
        class Probe(Presence):
            scenario = name
            timing = "late" if name == "late" else "early"

        for pool, thumb, ten, kind in product(FLAGS, FLAGS, FLAGS, (0, 14)):
            r = Probe.__new__(Probe)
            try:
                r.__init__(data, packets, thumb, pool, ten, kind, "last")
            except Measured:
                v.require(pending and r.load(SEQ+32) == pending, "wrong remaining bits")
            else:
                v.require(not pending, "missing stage-one wait")
                r.finish_start(pixels)
                if dest and not thumb and ten and kind == 14:
                    heap = "nested" if pool else "fallback"
                    snapshot(r, pixels, dest, f"{heap}-{name}", "v47")
            counts[pending] += 1
        print("PASS:", name, "16 starts, pending", hex(pending))
    if dest:
        check_frames(dest)
    v.require(counts == {0: 64, 0x80: 16, 0x2000: 16}, "presence coverage")
    print("PASS: 96 starts, 64 verified menus, 16 pending 0x80, 16 pending 0x2000")
    print("LIMIT: supplied notice data and timing, modeled device services. No physical media.")


if __name__ == "__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))
