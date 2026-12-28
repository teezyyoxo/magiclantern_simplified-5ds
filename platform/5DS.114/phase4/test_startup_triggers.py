# SPDX-License-Identifier: GPL-2.0-or-later
"""V42. Vary ring delivery and resource inventory independently on the primary."""
from collections import deque
from hashlib import sha256
from itertools import product
from pathlib import Path
import sys

from unicorn.arm_const import UC_ARM_REG_PC, UC_ARM_REG_R0

from test_startup_inventory import BUSY, CACHE, FREE, HELPERS, SLOTS, inventory, sample
from test_startup_notification import Notification
from test_startup_request import (CURRENT, EVENT, FIELD, FLAGS, INBOX, MACHINE, OWNER, PNG,
                                  POSTED, REQUEST, RETURN, SEQ, STOP, THREAD, WAIT, WIRE,
                                  bundle, expected_pixels, neutral, snapshot, stock, v,
                                  verify_v33, words)
from test_startup_resource import KICK, MSG, PACKET, TOKEN, TRACE
from test_startup_transfer import Transfer

CHECKOUT, RELEASE, CALLBACK = 0xfe4108e1, 0xfe412c23, 0xfe4342a7
SLOT_PATHS = [(0xfe4108e0, 0xfe410966), (0xfe412c22, 0xfe412c50), (0xfe412c78, 0xfe412cc2),
              (0xfe412a14, 0xfe412a18), (0xfe443108, 0xfe443112), (0xfe443082, 0xfe443086),
              (0xfe44576e, 0xfe44577a), (0xfe444608, 0xfe44461e), (0xfe444700, 0xfe44470a),
              (0xfe4446ae, 0xfe4446b2), (0xfe44476e, 0xfe444772), (0xfe444052, 0xfe444054),
              (0xfe443ad2, 0xfe443ad6), (0xfe4342a6, 0xfe4342ca)]


class Triggers(Notification, Transfer):
    def early_arrival(self):
        return self.prior_input

    def pending_resource(self):
        v.require(self.load(CURRENT) == OWNER and self.load(INBOX) == THREAD
                  and self.local <= 1 and not self.replies and not self.depth()
                  and self.transmit == WIRE, "unexpected event before local post")

    def advance_sequencer(self, address):
        cpu = self.cpu
        pc = cpu.reg_read(UC_ARM_REG_PC)
        if address != pc:
            cpu.emu_start(pc | 1, address, count=300)
        v.require(cpu.reg_read(UC_ARM_REG_PC) == address and not self.depth()
                  and self.load(CURRENT) == OWNER, "interrupt boundary")
        return address

    def transfer_boundary(self):
        return self.advance_sequencer(next(self.boundaries))

    def run_request(self):
        cpu = self.cpu
        inventory(self)
        self.reads, self.counts = [], []
        self.samples_seen, self.skipped, self.moves = [], 0, []
        start = 0xfe0efe73
        if self.accepted:
            cpu.emu_start(start, WAIT, count=10000)
            v.require(cpu.reg_read(UC_ARM_REG_PC) == WAIT and self.load(CURRENT) == THREAD
                      and self.transmit == WIRE and not self.depth(), "ring descriptor")
            self.complete(WAIT)
            start = WAIT | 1
        cpu.emu_start(start, RETURN, count=4000)
        v.require(cpu.reg_read(UC_ARM_REG_PC) == RETURN and self.load(CURRENT) == OWNER
                  and self.requests == [REQUEST] and not self.local and not self.depth()
                  and cpu.reg_read(UC_ARM_REG_R0) == (0 if self.accepted else 5), "ring return")
        if self.accepted:
            # Spread the supplied interrupts over distinct instructions on
            # the native return path. These are orderings, not elapsed times.
            self.boundaries = iter((RETURN, 0xfe0efec6, 0xfe4148f4, 0xfe4148fa))
            saved, self.pending = self.pending, deque()
            self.finish_transfer()
            v.require(next(self.boundaries, None) is None, "incomplete transfer")
            self.pending = saved
        v.require(not self.replies and not self.load(MACHINE+28) and not self.depth(),
                  "local notification at transfer end")
        if self.prior_input:
            # Event 28 is being prepared. Interrupt different instructions
            # for each control word, ending just before the local enqueue call.
            for i, address in enumerate((0xfe41490a, 0xfe41490e, 0xfe414912, 0xfe414914)):
                self.receive_words(self.packet, 0x36, 0, self.advance_sequencer(address), range(i, i+1))
            self.samples_seen.append(0x36)
        cpu.emu_start(cpu.reg_read(UC_ARM_REG_PC) | 1, POSTED, count=3000)
        v.require(cpu.reg_read(UC_ARM_REG_PC) == POSTED and self.local == 1
                  and self.depth() == 1+self.prior_input, "local post")
        cpu.emu_start(POSTED | 1, STOP, count=5000)

    def verify_transport(self):
        v.require(self.requests == [REQUEST, 0x280b, 0x4805, 0x480a]
                  and self.load(CURRENT) == OWNER and self.load(INBOX) == THREAD
                  and self.transmit == WIRE*self.accepted and self.polls_seen == len(self.transmit)
                  and self.transport == [1, 3, 5, 6, 8]*self.accepted, "ring history")

    def setup_worker(self):
        super().setup_worker()
        self.code.extend([*SLOT_PATHS, *HELPERS])
        # Model the completion semaphore for the stock checkout callback.
        self.store(0x4d8c, 0xa6)

    def prepare(self, first_side, second_side):
        if not first_side:
            return super().prepare(first_side, second_side)
        release, index = self.operation
        services = deque([(0x1284, (MSG+16*self.visits,), 0), TRACE,
                          (0xfe3f4528, (None, PACKET+56, 4), self.copy),
                          (0xfe3f4520, (PACKET+56,), 0), TRACE])
        if index == 5:
            services.extend([BUSY] if release else [BUSY, BUSY])
        if not release:
            services.append((0xfe3f4124, (0xa6,), 0))
        services.extend([(0xfe3f4520, (PACKET,), 0), TRACE,
                         (0xfe3f4520, (PACKET+48,), 0), TRACE])
        self.actions_seen, self.poll_results = [], []
        self.processing = True
        return services, [0xfe44576f if release else 0xfe43fa73, 0xfe1442c7]

    def move(self, release, index):
        self.operation = (release, index)
        self.events_in.append(KICK)
        address = self.load(SLOTS+8*index)
        args = (TOKEN, address) if release else (0, CALLBACK, TOKEN)
        self.store(TOKEN, 0)
        self.cpu.mem_write(PACKET, bytes(64))
        self.send_resource(RELEASE if release else CHECKOUT, args, None,
                           (0xfe3f4510, (48,), PACKET), (0xfe3f4510, (8,), PACKET+48),
                           (0xfe3f4518, (PACKET, 48), 0), (0xfe3f4510, (8,), PACKET+56),
                           (0xfe3f4528, (PACKET+56, None, 8), self.copy), self.allocation())
        v.require(self.load(PACKET+8) == 0x12 and self.load(PACKET+56) == PACKET+48
                  and self.cpu.mem_read(PACKET+48, 8) == words(int(release), PACKET)
                  and self.depth() == 1, "slot request")
        self.process(True)
        occupied = index+int(not release)
        v.require(self.load(TOKEN) == (0 if release else address)
                  and all(self.load(SLOTS+8*i+4) == (0 if i < occupied else FREE) for i in range(6))
                  and self.load(0xbb88) == int(occupied == 6), "slot ownership")
        self.moves.append(6-occupied)

    def pending_check(self):
        v.require(self.load(FIELD) and self.load(SEQ+32) == 0x200 and not self.posts
                  and self.replies == self.prior_input and not self.depth() and not self.load(CACHE)
                  and not self.reads and self.transmit == WIRE*self.accepted, "unsolicited progress")

    def client(self):
        self.process()
        if self.prior_input:
            self.process()
            self.expire(False)
        self.pending_check()
        for release in (False, True):
            if self.cycle:
                for i in (reversed(range(6)) if release else range(6)):
                    self.move(release, i)
                    self.pending_check()
            # Compare the same clock interval while empty and replenished
            # with the idle pool. No notification is supplied in either half.
            with self.ticking():
                for _ in range(55):
                    self.pulse()
                    self.pending_check()
        self.receive_words(self.packet, 0x36, self.posted, None, range(4))
        self.samples_seen.append(0x36)
        self.events_in.append(EVENT)
        self.posted += 1
        self.process()

    def revisit(self):
        self.expire(False)
        self.verify_transport()
        v.require(self.gates == ([0, 1] if self.prior_input else [1]) and self.exits == self.prior_input
                  and self.moves == [5, 4, 3, 2, 1, 0, 1, 2, 3, 4, 5, 6]*self.cycle
                  and self.reads == [6] and self.counts == [8] and self.sent == [0, 1]
                  and self.posts == [1] and self.skipped == self.replies == 1+self.prior_input
                  and self.ticks == 110+11*self.replies and len(self.expiries) == self.replies
                  and self.visits == self.posted == 2+self.prior_input+12*self.cycle
                  and not self.load(FIELD) and not self.load(SEQ+32) and not self.depth(),
                  "positive control")


CASES = {f"{job}-{slots}-{arrival}": (job, slots, arrival)
         for job, slots, arrival in product(("declined", "ack-first", "dma-first"),
                                            ("idle", "cycle"), ("late", "early"))}


def check_frames(dest):
    names = {f"v42-{heap}-{case}.png" for heap in ("nested", "fallback") for case in CASES}
    v.require({p.name for p in dest.iterdir()} == names, "V42 capture set")
    for name in names:
        v.require(sha256((dest/name).read_bytes()).hexdigest() == PNG, "changed frame " + name)


def main(out, rom, dest=None):
    if dest:
        v.require(not dest.exists(), "choose a fresh capture directory")
        neutral()
    data = bundle(out, rom, verify_v33)
    pixels, packets = expected_pixels(*data[1:3]), stock(data[0])
    runs = transfers = first_ack = moves = replies = visits = ticks = 0
    for pool, thumb, ten, kind in product(FLAGS, FLAGS, FLAGS, (0, 14)):
        captured = sample(data, packets, pixels, pool, thumb, ten, kind)[0]
        for name, (job, slots, arrival) in CASES.items():
            class Probe(Triggers):
                source_order = "after"  # Isolate bit 0x200 by completing the serial client first.
                packet = captured
                accepted, ack_first = job != "declined", job == "ack-first"
                cycle, prior_input = slots == "cycle", arrival == "early"
                schedule = "quiet" if accepted else "declined"

            r = Probe(data, packets, thumb, pool, ten, kind, "first")
            r.finish_start(pixels)
            v.require(r.transmit == WIRE*r.accepted, "extra transport writes")
            runs += 1
            transfers += r.accepted
            first_ack += r.ack_first
            moves += len(r.moves)
            replies += r.replies
            visits += r.visits
            ticks += r.ticks
            if dest and not thumb and ten and kind == 14:
                heap = "nested" if pool else "fallback"
                snapshot(r, pixels, dest, f"{heap}-{name}", "v42")
        print("PASS:", pool, thumb, ten, kind, "twelve trigger schedules")
    if dest:
        check_frames(dest)
    v.require((runs, transfers, first_ack, moves, replies, visits, ticks)
              == (192, 128, 64, 1152, 288, 1632, 24288), "trigger coverage")
    print("PASS: 192 starts, 128 ring completions, 64 declines, 1152 slot changes")
    print("PASS: 288 supplied notifications, 1632 worker visits, 24288 ticks")
    print("LIMIT: primary replay only. No actual peer, bus latency or autonomous retry modeled.")


if __name__ == "__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))
