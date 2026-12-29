# SPDX-License-Identifier: GPL-2.0-or-later
"""V59. Follow one CF read through DMA allocation, retry and partition selection."""
from pathlib import Path
import struct
import sys

from unicorn import UC_HOOK_MEM_READ, UC_HOOK_MEM_WRITE, UC_MEM_READ
from unicorn.arm_const import (UC_ARM_REG_CPSR, UC_ARM_REG_LR, UC_ARM_REG_PC,
                               UC_ARM_REG_SP)

from test_services import REGS, STACK, STOP
from test_startup_sector import (BASE, BLOCK, CURRENT, DEVICE, DMA, ENTRY, EVENT, IDLE, LOCK,
                                 OWNER, PORT, REFERENCE, RESERVE, ROW, SAMPLE, SIDE2, SLOT,
                                 SWITCH, Measured, Pipeline, Sector, bundle, stock, v, verify_v33)

GET_PART = 0xfe2bf277
RAW, ALIGNED, ALIAS = 0x370008, 0x370020, 0x40370020
CACHE, LINE = 0xfe52a302, 0xfe52a30c
ALLOC = [(0xfe3f43f0, 0xfe3f43f4), (0xfe3f44c8, 0xfe3f44cc), (0x80009354, 0x80009392),
         (0x80006e94, 0x80006e98), (CACHE, 0xfe52a31e)]
PARSE = [(0xfe2bf174, 0xfe2bf1ac), (0xfe2bf276, 0xfe2bf3d0), (0xfe2bf63c, 0xfe2bf664),
         (0xfe3f43c0, 0xfe3f43c4), (0x8000af74, 0x8000af94)]


def sector(start, count, kind=12, signature=0xaa55):
    data = bytearray(512)
    struct.pack_into("<B3xB3xII", data, 446, 0, kind, start, count)
    struct.pack_into("<H", data, 510, signature)
    return bytes(data)


OLD = sector(24, 120)
NEW = sector(48, 200)
# First attempt, retry prefix, expected partition start and length, parser result.
CASES = {
    "ready": (OLD, NEW, 48, 200, 0),
    "full": (OLD, NEW, 48, 200, 0),
    "prefix": (OLD, NEW[:256], 24, 120, 0),
    "prior": (OLD, b"", 24, 120, 0),
    "blank": (b"", b"", 0, 0, 1),
    "signature": (OLD, sector(48, 200, signature=0), 0, 0, 1),
    "type": (OLD, sector(48, 200, kind=0xee), 0, 0, 1),
}


class Consumer(Sector):
    residual = True
    length = 512
    consumer_pc = GET_PART

    def access(self, cpu, access, address, size, value, data):
        self.accesses.append((len(self.returns), access, address-ALIAS, size))

    def step(self, cpu, pc, size, data):
        if self.tracking:
            if pc == 0x8000701c:
                self.allocations.append(cpu.reg_read(REGS[0]))
            if pc == 0x80006cfc:
                self.frees.append(cpu.reg_read(REGS[0]))
            if pc in (CACHE, LINE, 0xfe52a318):
                self.maintenance.append((pc, cpu.reg_read(REGS[0]), len(self.submissions)))
            if pc == 0xfe3f44c8 and cpu.reg_read(REGS[0]) == SAMPLE:
                # The sweep allocation predates this observation. Keep its
                # release at the V56 boundary and run the consumer's free.
                cpu.reg_write(REGS[0], 0)
                cpu.reg_write(UC_ARM_REG_PC, cpu.reg_read(UC_ARM_REG_LR))
                return
            if pc == 0xfe2bf18c:
                self.counts.append(cpu.reg_read(REGS[0]))
            if pc in (ROW, 0xfe3dfc4e):
                v.require(tuple(cpu.reg_read(r) for r in REGS) == (ALIAS, 512, self.length//512, 4),
                          "aliased sector")
                if pc == ROW:
                    self.submissions.append(self.now)
                else:
                    v.require(self.sample_index == 512 and self.load(EVENT+8) == 2, "service event")
                    self.services.append((self.now, self.load(BASE+20)))
                return
            if pc == 0xfe3de2fa:
                self.barriers.append((self.now, self.load(BLOCK), self.load(BLOCK+4)))
        super().step(cpu, pc, size, data)

    def inject(self, pc, *args):
        if self.tracking and pc == 0xfe3dfdd7 and self.sample_index == 512:
            v.require((self.load(BLOCK), self.load(BLOCK+4)) == (ALIAS, self.length), "DMA alias")
            payload = self.payloads[len(self.blocks)]
            self.blocks.append(self.now)
            if payload:
                self.cpu.mem_write(ALIAS, payload)
        return super().inject(pc, *args)

    def prepare(self):
        first, retry, self.start, self.length_field, self.result = CASES[self.label]
        self.payloads = (first, retry)
        self.retry_ready = 1 if self.label == "ready" else None
        self.store(DEVICE+0x60, 1024)

    def verify_stop(self):
        Pipeline.verify_stop(self)
        cpu = self.cpu
        for page in (0xd4010000, RAW & ~4095, ALIAS & ~4095):
            if not any(lo <= page <= hi for lo, hi, _ in cpu.mem_regions()):
                cpu.mem_map(page, 4096)
        # Unicorn has no physical cache model. Observe the firmware addresses
        # using separate mappings. Only the alias receives simulated DMA bytes.
        cpu.mem_write(ALIGNED, bytes([0x7e])*self.length)
        cpu.mem_write(ALIAS, bytes(self.length))
        self.supplied[0x8000701c] = ((self.length+64,), RAW)
        self.supplied[0x80006cfc] = ((RAW,), 0)
        self.supplied[0xfe3f3e0c] = ((), 0)
        self.copy(SAMPLE, REFERENCE, 292)
        cpu.mem_write(DEVICE, bytes(192))
        self.store(DEVICE, ENTRY)
        self.store(DEVICE+0x40, 1)
        self.store(DEVICE+0x48, LOCK)
        self.store(DEVICE+0x28, 512)
        self.allocations, self.maintenance, self.frees, self.counts = [], [], [], []
        self.blocks, self.barriers, self.accesses = [], [], []
        self.prepare()
        self.tracking = True
        hooks = [cpu.hook_add(UC_HOOK_MEM_READ | UC_HOOK_MEM_WRITE, self.access,
                              begin=a, end=a+self.length-1) for a in (ALIGNED, ALIAS)]
        try:
            with self.allow(*ALLOC, *PARSE):
                self.consume()
        finally:
            self.tracking = False
            for hook in hooks:
                cpu.hook_del(hook)
        self.verify_transfer()
        self.verify_consumer()

    def consume(self):
        cpu = self.cpu
        cpu.reg_write(UC_ARM_REG_CPSR, 0x73)
        cpu.reg_write(UC_ARM_REG_SP, STACK-24576)
        cpu.reg_write(UC_ARM_REG_LR, STOP | 1)
        cpu.reg_write(REGS[0], DEVICE)
        cpu.reg_write(REGS[1], 0)
        pc = self.execute_slice(self.consumer_pc)
        task = OWNER
        for _ in range(1100):
            if pc == STOP:
                break
            v.require(pc == SWITCH, "sector switch")
            self.task_contexts[task] = (cpu.context_save(), cpu.reg_read(UC_ARM_REG_LR))
            task = self.load(CURRENT)
            if task == IDLE:
                if self.next_irq is not None:
                    self.store(PORT+52, (17 if self.polling else 0) << 8)
                    self.deliver(False)
                elif self.retry_delays and self.retry_delays[-1] == self.now:
                    self.advance_clock()
                    v.require(self.now == self.retry_delays[-1]+10, "retry delay")
                else:
                    v.require(self.load(SLOT+48) == DMA, "sector block wait")
                    self.deliver(True)
                task = self.load(CURRENT)
            v.require(task in (OWNER, DMA), "sector wake")
            pc = self.execute_slice(self.start_task(task))
        self.status = cpu.reg_read(REGS[0])
        v.require(task == OWNER and pc == STOP and cpu.reg_read(UC_ARM_REG_SP) == STACK-24576,
                  "consumer return")

    def verify_transfer(self):
        count = self.length//512
        end = 1616 if self.retry_ready else 1674
        lines = [(LINE, n, 0) for n in range(ALIGNED, ALIGNED+self.length, 32)]
        v.require(self.allocations == [self.length+64] and self.frees == [RAW]
                  and self.load(ALIGNED-4) == RAW, "DMA allocation")
        v.require(self.maintenance == [(CACHE, ALIGNED, 0), *lines,
                                       (0xfe52a318, ALIGNED+self.length, 0)], "cache range")
        v.require(self.submissions == [42, 1597] and self.services == [(1582, 1), (end-13, 0)]
                  and self.barriers == [(1582, ALIAS, self.length), (end-13, ALIAS, self.length)]
                  and self.blocks == [1595, end], "block schedule")
        v.require(self.callbacks == self.returns == [(1597, 1), (end, 0)]
                  and self.counts == [count] and self.locks == [0xfe3f44e0, 0xfe3f4480]
                  and self.retry_polls == (self.retry_ready or 5)
                  and self.readbacks == [(end-15, int(self.retry_ready is None))], "retry result")
        v.require(not self.load(EVENT+8) and not self.load(BASE+20) and not self.load(DEVICE+0x54)
                  and self.load(SIDE2+16) == 8 and self.load(RESERVE+16) == 8+(8 << 16),
                  "drained sector")

    def verify_consumer(self):
        v.require(all(n == 2 and access == UC_MEM_READ and 0 <= offset <= self.length-size
                      for n, access, offset, size in self.accesses), "consumer access")
        v.require(self.cpu.mem_read(ALIGNED, self.length) == bytes([0x7e])*self.length,
                  "separate backing")
        first, retry = self.payloads
        self.expected_data = retry + first.ljust(self.length, b"\0")[len(retry):]
        v.require(self.cpu.mem_read(ALIAS, self.length) == self.expected_data, "data at release")
        offsets = [offset for _, _, offset, _ in self.accesses]
        expected = [510] if self.label in ("blank", "signature") else [510, 511, *range(446, 462), 457, 461]
        v.require(sorted(offsets) == sorted(expected) and self.prepared == [(0, 1, 32)]*2,
                  "partition input")
        v.require(self.status == self.result and self.load(DEVICE+100) == self.start
                  and self.load(DEVICE+36) == self.length_field, "partition result")


def main(out, rom):
    data = bundle(out, rom, verify_v33)
    packets = stock(data[0])
    runs = 0
    for name in CASES:
        class Probe(Consumer):
            label = name

        for pool, thumb, ten, kind in ((True, False, True, 14), (False, True, False, 0)):
            r = Probe.__new__(Probe)
            try:
                r.__init__(data, packets, thumb, pool, ten, kind, "last")
            except Measured:
                v.require(r.sent == [0, 1] and not r.completions and len(r.capture) == 1,
                          "startup advanced")
                runs += 1
            else:
                raise AssertionError("missing consumer")
        print("PASS:", name, "2 starts, count", r.counts, "status", r.status,
              "partition", r.load(DEVICE+100), r.load(DEVICE+36))
    v.require(runs == 14, "consumer coverage")
    print("PASS: 14 partition starts, 28 transfers and 224 cache line operations")
    print("LIMIT: supplied allocation, DMA bytes, interrupts and timing. No physical cache model.")


if __name__ == "__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))
