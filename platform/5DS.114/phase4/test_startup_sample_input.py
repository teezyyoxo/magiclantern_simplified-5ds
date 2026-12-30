# SPDX-License-Identifier: GPL-2.0-or-later
"""V64. Check what the resumed worker compares after a ready poll or five misses."""
from gc import collect
from pathlib import Path
import sys

from unicorn import UC_HOOK_MEM_READ, UC_HOOK_MEM_WRITE, UC_MEM_READ
from unicorn.arm_const import UC_ARM_REG_PC, UC_ARM_REG_SP

from test_startup_concurrent import BASE, BLOCK, FOLLOW, REFERENCE, SAMPLE, VERDICT
from test_startup_resumed_setup import CASES, REGS, Continued, bundle, run_pair, stock, v, verify_v33

SIZE = 292
READ, RAW, FILTERED = 0xfe3df132, 0xfe3df20a, 0xfe3df288


class SampleInput(Continued):
    timer_first = True
    stub_setup = False
    examining = False

    def copy(self, dest, source, size):
        # V59 preloads the comparison buffer at sweep entry. Retain it for
        # the first sweep only. Model subsequent DMA at block completion.
        if self.resumed and (dest, source, size) == (SAMPLE, REFERENCE, SIZE):
            v.require(self.cpu.reg_read(UC_ARM_REG_PC) == FOLLOW and not self.examining,
                      "unexpected host preload")
            self.examining = True
            self.reference = bytes(self.cpu.mem_read(REFERENCE, SIZE))
            v.require(self.cpu.mem_read(SAMPLE, SIZE) == self.reference, "first sweep contents")
            self.completed, self.comparisons, self.reads, self.tables = [], [], [], []
            self.watch_input = self.cpu.hook_add(UC_HOOK_MEM_READ | UC_HOOK_MEM_WRITE, self.access,
                                                 begin=SAMPLE, end=SAMPLE+SIZE-1)
            return dest
        return super().copy(dest, source, size)

    def access(self, cpu, access, address, size, value, data):
        v.require(access == UC_MEM_READ and cpu.reg_read(UC_ARM_REG_PC) == READ
                  and address == SAMPLE+4*len(self.reads) and size == 4, "comparison access")
        self.reads.append(address)

    def interrupt(self, line):
        if self.examining and line == 222:
            i = len(self.completed)
            v.require(self.samples == i and self.load(BLOCK) == SAMPLE and self.load(BLOCK+4) == SIZE
                      and self.load(BLOCK+24) == 3, "block descriptor")
            ref = self.reference
            if self.complete:
                payload = ref
            elif i == 128:
                payload = ref[:-1]+bytes([ref[-1] ^ 1])
            elif 128 < i < 256:
                payload = ref[:-4]
            elif i == 256:
                payload = ref
            elif i == 384:
                payload = bytes([ref[0] ^ 1])+ref[1:]
            else:
                payload = b""
            if payload:
                self.cpu.mem_write(SAMPLE, payload)
            self.completed.append((self.now, len(payload)))
        return super().interrupt(line)

    def step(self, cpu, pc, size, data):
        if self.examining:
            if pc == VERDICT:
                self.comparisons.append((self.now, len(self.reads), cpu.reg_read(REGS[0])))
                self.reads.clear()
            if pc in (RAW, FILTERED):
                table = cpu.reg_read(UC_ARM_REG_SP)+0x4c
                self.tables.append((pc, bytes(cpu.mem_read(table, 512))))
            if pc == 0xfe3df8b6:
                self.result_word = cpu.reg_read(REGS[0])
                cpu.hook_del(self.watch_input)
                self.examining = False
        super().step(cpu, pc, size, data)

    def check_result(self):
        super().check_result()
        times = [self.sweeps[-1][0]+39*(i+1) for i in range(512)]
        if self.complete:
            lengths, rows, reads = [SIZE]*512, bytes(512), [73]*512
        else:
            lengths = [0]*128+[SIZE]+[288]*127+([SIZE]+[0]*127)*2
            rows, reads = (bytes(128)+bytes([1])*128)*2, [73]*384+[1]*128
        v.require(self.completed == list(zip(times, lengths)), "completion lengths and timing")
        v.require(self.comparisons == list(zip(times, reads, rows)) and not self.reads,
                  "word counts and verdicts")
        v.require(self.tables == [(RAW, rows), (FILTERED, rows)] and self.result_word == 0xffffffff
                  and not self.load(BASE+0x70) and not self.examining, "sampling outcome")


def main(out, rom):
    data = bundle(out, rom, verify_v33)
    packets = stock(data[0])
    runs = 0
    for ready in (True, False):
        for full in (True, False):
            class Probe(SampleInput):
                ready_reply, complete = ready, full
                setup_ms, finish_ms = (76, 45948) if ready else (278, 46150)

            for r in run_pair(Probe, data, packets, "queued", CASES["queued"]):
                runs += 1
            print("PASS: polls", len(r.polls), "full blocks", full, "mismatches", sum(r.tables[0][1]))
            del r
            collect()
    v.require(runs == 8, "input coverage")
    print("PASS: 8 starts, 4096 block completions, 4096 comparisons and 16 result tables")
    print("LIMIT: supplied block contents, interrupts and allocator reuse. Media freshness unknown.")


if __name__ == "__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))
