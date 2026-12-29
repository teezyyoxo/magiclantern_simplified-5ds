# SPDX-License-Identifier: GPL-2.0-or-later
"""V54. Time the whole sample sweep and observe native queue service after event 32."""
from pathlib import Path
import sys

from unicorn.arm_const import UC_ARM_REG_LR, UC_ARM_REG_SP

from test_services import REGS, STACK, STOP
from test_startup_followup import BLOCK, EXTRA, SAMPLE, VERDICT, Followup
from test_startup_pipeline import (BASE, COMMAND, CURRENT, DMA, EVENT, FLAG, FREE, HEAD,
                                   OWNER, POOL, PORT, REQUESTS, SLOT, SWITCH, Measured, Pipeline,
                                   bundle, stock, v, verify_v33)
from test_startup_sweep import AFTER, CASES as PATTERNS, REFERENCE

END = 0xfe3df7e4
MORE = [(0xfe3df1fc, 0xfe3df462), (0xfe3df50c, 0xfe3df748), (0xfe3dd5dc, 0xfe3dd5de)]
# Sweep profile, indices before which another short request is posted,
# whether interrupt 222 precedes 270 for each sample, event clear time.
CASES = {
    "empty": ("uniform", (), False, 1578),
    "busy": ("uniform", (0, 256, 511), False, 1578),
    "marked": ("center", (0, 512), False, 1581),
    "early": ("center", (0, 512), True, 1068),
}


class Drain(Followup):
    tracking = False

    def blocked(self):
        self.label = self.profile_name
        self.profile_name = "early"
        pattern, self.posts_at, self.leading, self.clear_ms = CASES[self.label]
        rows, _, _, checks, self.success = PATTERNS[pattern]
        self.results = b"".join(rows)+bytes(int(s != "equal") for s in checks)
        self.sent_at, self.served, self.returned = [], [], []
        self.cleared = None
        self.sample_index = 0
        with self.allow(*EXTRA, *MORE):
            Pipeline.blocked(self)

    def step(self, cpu, pc, size, data):
        if not self.tracking:
            return Pipeline.step(self, cpu, pc, size, data)
        if 0xfe3df12e <= pc < 0xfe3df148 or 0xfe3df1ea <= pc < 0xfe3df1f2:
            return  # Allowlisted inner loops, as in the isolated sweep.
        if pc == 0xfe3de23c:
            v.require(self.load(FREE+16) >> 16 == 31-len(self.sent_at), "short pool")
            return
        if pc == 0xfe3df90c:
            index = len(self.served)
            ptr = self.load(cpu.reg_read(UC_ARM_REG_SP)+20)
            v.require(self.cleared == self.clear_ms and self.load(EVENT+8) == 4
                      and index < len(self.posts_at) and ptr == POOL+16*(19+index)
                      and self.load(ptr+8) == 0xfe3dd5dd
                      and self.load(COMMAND+16) >> 16 == len(self.posts_at)-index-1, "queued request")
            pair = self.load(ptr+4)
            v.require((self.load(ptr), pair & 65535, pair >> 16) == REQUESTS[index], "request order")
            self.served.append(self.now)
            return
        if pc == 0xfe3dd5dc:
            self.returned.append(self.now)
        if pc in (VERDICT, 0xfe3df388):
            v.require(cpu.reg_read(REGS[0]) == self.results[self.sample_index]
                      and self.load(EVENT+8) == (36 if self.sent_at else 32), "sample result")
            self.sample_index += 1
        if pc == 0xfe3df8b6:
            v.require(self.sample_index == len(self.results) and self.load(EVENT+8) & 32
                      and cpu.reg_read(REGS[0]) == (0 if self.success else 0xffffffff), "before clear")
        if pc == AFTER:
            v.require(self.load(EVENT+8) == (4 if self.sent_at else 0)
                      and self.load(BASE+0x70) == self.success, "event clear")
            self.cleared = self.now
        if pc == END and self.cleared:
            cpu.emu_stop()
            return
        Pipeline.step(self, cpu, pc, size, data)

    def post(self):
        # Supply one ordinary asynchronous caller at a controller wait.
        # The submitter takes the next pool entry and sets bit 4 itself.
        self.store(STACK-16384, 0)
        pc = self.inject(0xfe3de1d9, *REQUESTS[len(self.sent_at)], 0)
        self.sent_at.append(self.now)
        v.require(pc == STOP and self.load(CURRENT) == OWNER and self.load(EVENT+8) == 36
                  and self.load(COMMAND+16) == 32+(len(self.sent_at) << 16), "post during sweep")

    def resume_dma(self):
        v.require(self.load(CURRENT) == DMA, "transfer wake")
        pc = self.execute_slice(self.start_task(DMA), END)
        if pc == SWITCH:
            self.task_contexts[DMA] = (self.cpu.context_save(), self.cpu.reg_read(UC_ARM_REG_LR))
        return pc

    def verify_stop(self):
        Pipeline.verify_stop(self)
        self.supplied[0xfe3f44c8] = ((SAMPLE,), 0)
        self.tracking = True
        pc = SWITCH
        for i, result in enumerate(self.results):
            v.require(pc == SWITCH and self.load(CURRENT) == OWNER and self.load(SLOT+24) == DMA
                      and self.sample_index == i and self.load(BLOCK) == SAMPLE and self.load(BLOCK+4) == 292,
                      "sample wait")
            if i in self.posts_at:
                self.post()
            self.copy(SAMPLE, REFERENCE, 292)
            if result:
                self.store(SAMPLE, self.load(SAMPLE) ^ 1)
            if self.leading:
                self.deliver(True)
                v.require(self.load(CURRENT) == OWNER, "early sample")
            self.store(PORT+52, 0)
            self.deliver(False)
            pc = self.resume_dma()
            if not self.leading:
                v.require(pc == SWITCH and self.load(CURRENT) == OWNER and self.load(SLOT+48) == DMA,
                          "second sample wait")
                self.deliver(True)
                pc = self.resume_dma()
        for _ in self.posts_at:
            v.require(pc == SWITCH and self.load(SLOT+24) == DMA, "queued controller wait")
            self.deliver(False)
            pc = self.resume_dma()
        self.tracking = False
        expected = [self.clear_ms+2*i for i in range(len(self.posts_at))]
        posts = [42+i*(2 if self.leading else 3) for i in self.posts_at]
        v.require(self.sent_at == posts and self.cleared == self.clear_ms and pc == END
                  and self.served == expected
                  and self.returned == [t+2 for t in expected] and not self.load(EVENT+8)
                  and self.load(COMMAND+16) == 32 and self.load(FREE+16) == 32+(32 << 16)
                  and self.load(FLAG) == 1 and not self.load(HEAD), "drain result")


def main(out, rom):
    data = bundle(out, rom, verify_v33)
    packets = stock(data[0])
    runs = requests = 0
    for label in CASES:
        class Probe(Drain):
            profile_name = label

        # Two complementary starts per full scheduler run. The isolated
        # sweep test covers all sixteen variants of each data pattern.
        for pool, thumb, ten, kind in ((True, False, True, 14), (False, True, False, 0)):
            r = Probe.__new__(Probe)
            try:
                r.__init__(data, packets, thumb, pool, ten, kind, "last")
            except Measured:
                v.require(r.sent == [0, 1] and not r.completions and len(r.capture) == 1,
                          "startup advanced")
                runs += 1
                requests += len(r.returned)
            else:
                raise AssertionError("missing queue observation")
        print("PASS:", label, "2 starts, posted", r.sent_at, "clear", r.cleared, "callbacks", r.returned)
    v.require((runs, requests) == (8, 14), "native sweep coverage")
    print("PASS: 8 scheduler runs, 4096 samples, 4 alignment checks and 14 queued requests")
    print("LIMIT: sequencer parked at cleanup, synthetic submissions, interrupts, data and clock.")


if __name__ == "__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))
