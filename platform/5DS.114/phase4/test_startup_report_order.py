# SPDX-License-Identifier: GPL-2.0-or-later
"""V64. Compare report order before and after clocking an outgoing power request."""
from gc import collect
from itertools import product
from pathlib import Path
import sys

from unicorn import UC_PROT_EXEC, UC_PROT_READ

from test_startup_drive_serial import (LISTEN, MREQ, PAGE, RX, SIO3, SerialReports, bundle,
                                       expected_pixels, stock, v, verify_v33)
from test_startup_publish_drive import (CHANGE, FM, FM_TASK, KEY, KEYS, LOG, PM_TASK, POWER,
                                        RECORD, SLOTS, TOKEN, Publisher, words)

DIRECT, GROUPED, RETURNED = (1, 32), (2, 13), (4, 1)
DRIVE_ACK = bytes((8, 6, 0, 0, 1, 32, 0, 0))
POWER_ACK = bytes((8, 6, 0, 0, 4, 1, 0, 0))


class Order(SerialReports):
    def report_steps(self, *args):
        for step in super().report_steps(*args):
            # The second drive report repeats the first value. FileMgr
            # skips the change log but still receives the message.
            if self.frame_index == 2 and step[:2] == (LOG, (0x24, 22, None, KEYS[0])):
                continue
            yield step

    def serial_case(self, pair, value):
        pm, drive = self.manager_addr, pair != RETURNED
        key = KEYS[0] if drive else KEY
        group, item = pair
        tracked = pair != GROUPED
        changed = self.frame_index in (4, 6)
        body = bytes((value, 1))
        if pair == GROUPED:
            # Isolate the drive field as in V63. The complete descriptor
            # walk has independent coverage in test_startup_whole_report.
            body = bytes(3)+body[:1]+bytes(35)+body[1:]
        self.sent, self.arrivals, self.turns, self.freed = [], [], [], []
        self.walks, self.lookups, self.active = [], [], []
        slot = self.load(0xa29c)
        packet = self.buffer+20*(self.frame_index+2)
        addr = self.receive_publication(group, item, body, 1, tracked, changed, slot)
        v.require(self.cpu.mem_read(packet, 20) == words(group, item, addr, len(body), 1)
                  and self.load(pm+20) == self.frame_index+3
                  and self.walks == [(key, int(tracked), 4 if pair == GROUPED else 1)],
                  "listener order and flag")
        sent = [(PM_TASK, pm, 10, packet, 20)]
        active, frames = [], []
        if drive:
            sent.append((FM_TASK, FM, 1, key, self.rec+4))
            self.drive_value = value
        else:
            self.power_value = value
        if changed:
            sent.append((PM_TASK, pm, 6, CHANGE, 16))
            active.append((key, 3) if tracked else (0xffffffff, 0))
            frames.append(POWER)
        if tracked:
            tokens = [self.token, self.drive_token, self.load(FM+56)] if drive else [0]
            sent.extend((PM_TASK, pm, 5, token, key) for token in tokens)
            active.extend((key, count) for count in ((3, 2, 1) if drive else (0,)))
            frames.append(DRIVE_ACK if drive else POWER_ACK)
        order = list(range(len(sent)))
        if drive:
            file_index = order.pop(1)
            order.insert(len(order)-int(tracked), file_index)
        v.require(self.sent == sent and self.active == active
                  and self.freed == [SLOTS+16*i for i in order]
                  and self.arrivals == [sent[i][1:] for i in order], "worker message order")
        v.require(self.load(0x491c) == self.load(FM+204) == self.load(self.rec+4) == self.drive_value
                  and self.load(RECORD+40) == self.power_value and not self.load(self.rec+12)
                  and not self.load(pm+24) and self.load(pm+28) == 0xffffffff, "owner values")
        # Preserve earlier ready slots while the next inbound frame runs.
        # Verify their bytes again before starting any outbound transfer.
        first = len(self.transfers)
        self.pending_frames.extend(frames)
        Publisher.check_outgoing(self, first, self.pending_frames)
        v.require(self.load(RX+16) == first, "unrequested output")
        if not drive:
            self.observed.append((value, self.transfers.count(POWER), self.pending_frames.count(POWER)))
        if not (changed and self.defer):
            self.check_outgoing(first, self.pending_frames)
            self.pending_frames.clear()

    def check_order(self):
        pending = int(self.defer)
        v.require(self.observed == [(5, 0, 0), (5, 0, 0), (5, 1-pending, pending),
                                    (0, 2-pending, pending)], "report versus request timing")
        tail = [POWER, POWER_ACK, POWER, DRIVE_ACK, POWER_ACK] if self.direct_first else [
            POWER, DRIVE_ACK, POWER_ACK, POWER, POWER_ACK]
        v.require(self.transfers == [POWER_ACK, DRIVE_ACK, POWER_ACK, *tail]
                  and not self.pending_frames and self.load(RX+16) == self.load(0xa29c) == 8,
                  "wire order and retirement")
        v.require(self.cpu.mem_read(PAGE+2048, 2048) == self.original
                  and self.entries.count(MREQ-1) == 16 and self.entries.count(SIO3-1) == 92
                  and self.entries.count(LISTEN-1) == 8, "interrupt coverage")

    def exercise(self):
        self.setup_reports()
        self.drive_token = self.load(TOKEN)
        self.drive_value = self.power_value = 0
        self.pending_frames, self.observed = [], []
        a, b = (DIRECT, GROUPED) if self.direct_first else (GROUPED, DIRECT)
        sequence = ((RETURNED, 5), (a, 1), (b, 1), (RETURNED, 5),
                    (b, 2), (RETURNED, 5), (a, 1), (RETURNED, 0))
        for self.frame_index, (pair, value) in enumerate(sequence):
            self.serial_case(pair, value)
        self.cpu.mem_protect(PAGE, 4096, UC_PROT_READ | UC_PROT_EXEC)
        self.check_order()


def main(out, rom):
    data = bundle(out, rom, verify_v33)
    packets, pixels = stock(data[0]), expected_pixels(*data[1:3])
    for direct, delay, pool in product((False, True), repeat=3):
        r = Order(data, packets, False, pool, True, 14, "last")
        r.check_path()
        r.check_lines(1)
        r.finish_start(pixels)
        r.direct_first, r.defer = direct, delay
        r.exercise()
        print("PASS: direct first", direct, "deferred clocks", delay, "pool", pool, r.observed)
        del r
        collect()
    print("PASS: 8 starts, 64 incoming frames, 64 outgoing transfers and 864 serial interrupts")
    print("LIMIT: supplied reports, scheduling and clocks. Physical peer ordering remains unknown.")


if __name__ == "__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))
