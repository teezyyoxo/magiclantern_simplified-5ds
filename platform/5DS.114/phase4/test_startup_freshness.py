# SPDX-License-Identifier: GPL-2.0-or-later
"""V58. Track the sector destination through a queued read and retry."""
from pathlib import Path
import sys

from unicorn import UC_HOOK_MEM_READ, UC_HOOK_MEM_WRITE

from test_startup_sector import (BLOCK, CASES as TIMES, ROW_BUFFER, ROW_STOP, Measured, Sector, bundle,
                                 stock, v, verify_v33)

# Ready on poll 1 or no ready reply, bytes supplied at first and second
# block completion. The host models DMA explicitly. It never reads media.
CASES = {"ready": (1, 512, 512), "full": (None, 512, 512), "prefix": (None, 512, 256),
         "prior": (None, 512, 0), "unchanged": (None, 0, 0)}
INITIAL = bytes([0x17])*512
FIRST = bytes((i+33) % 256 for i in range(512))
SECOND = bytes(x ^ 0xff for x in FIRST)


class Freshness(Sector):
    residual = True
    inspecting = False

    def access(self, cpu, access, address, size, value, data):
        self.cpu_io.append((access, address, size))

    def verify_stop(self):
        self.retry_ready, self.first, self.second = CASES[self.pattern]
        self.cpu_io, self.transfers, self.payloads = [], [], []
        self.cpu.mem_write(ROW_BUFFER, INITIAL)
        handle = self.cpu.hook_add(UC_HOOK_MEM_READ | UC_HOOK_MEM_WRITE, self.access,
                                   begin=ROW_BUFFER, end=ROW_BUFFER+511)
        self.inspecting = True
        try:
            super().verify_stop()
            self.check_destination()
        finally:
            self.inspecting = False
            self.cpu.hook_del(handle)

    def step(self, cpu, pc, size, data):
        if self.inspecting and pc == ROW_STOP:
            self.payloads.append(bytes(cpu.mem_read(ROW_BUFFER, 512)))
        super().step(cpu, pc, size, data)

    def inject(self, pc, *args):
        if self.inspecting and pc == 0xfe3dfdd7 and self.sample_index == 512:
            dest, size = self.load(BLOCK), self.load(BLOCK+4)
            self.transfers.append((self.now, dest, size, len(self.services)))
            v.require((dest, size) == (ROW_BUFFER, 512), "sector destination")
            supplied = FIRST[:self.first] if len(self.services) == 1 else SECOND[:self.second]
            if supplied:
                self.cpu.mem_write(dest, supplied)
        return super().inject(pc, *args)

    def check_destination(self):
        last = TIMES[self.retry_ready]
        v.require(self.transfers == [(1595, ROW_BUFFER, 512, 1), (last, ROW_BUFFER, 512, 2)]
                  and self.returns == [(1597, 1), (last, 0)], "block order")
        prior = FIRST if self.first else INITIAL
        final = {"full": SECOND, "ready": SECOND, "prefix": SECOND[:256]+FIRST[256:],
                 "prior": FIRST, "unchanged": INITIAL}[self.pattern]
        v.require(self.payloads == [prior, final] and self.cpu.mem_read(ROW_BUFFER, 512) == final,
                  "sector contents")
        v.require(not self.cpu_io, "CPU sector access")



def main(out, rom):
    data = bundle(out, rom, verify_v33)
    packets = stock(data[0])
    runs = blocks = 0
    for label in CASES:
        class Probe(Freshness):
            pattern = label

        for pool, thumb, ten, kind in ((True, False, True, 14), (False, True, False, 0)):
            r = Probe.__new__(Probe)
            try:
                r.__init__(data, packets, thumb, pool, ten, kind, "last")
            except Measured:
                v.require(r.sent == [0, 1] and not r.completions and len(r.capture) == 1,
                          "startup advanced")
                runs += 1
                blocks += len(r.transfers)
            else:
                raise AssertionError("missing sector observation")
        print("PASS:", label, "2 starts,", "polls", r.retry_polls, "row returns", r.returns,
              "bytes supplied on retry", r.second, "CPU accesses", len(r.cpu_io))
    v.require((runs, blocks) == (10, 20), "freshness coverage")
    print("PASS: 10 sector starts, 20 block completions, 10 counts of one sector")
    print("LIMIT: modeled DMA payloads and normal retry interrupts. Actual card data is unknown.")


if __name__ == "__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))
