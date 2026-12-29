# SPDX-License-Identifier: GPL-2.0-or-later
"""V58. Track one allocated drive object through repeated worker commands."""
from hashlib import sha256
from itertools import product
from pathlib import Path
import sys

from unicorn.arm_const import UC_ARM_REG_LR, UC_ARM_REG_PC, UC_ARM_REG_SP

from test_services import REGS, STOP, Replay
from test_startup_decisions import BUFFER, CODE, ENTRY, POLL, RECOVER, SHORT
from test_startup_presence import (BRIDGE, DEVICE, FLAGS, LOG, NODE, PNG, QUEUE, ROOT,
                                   ROUTE, SEND, SLOT, Presence, bundle, expected_pixels,
                                   neutral, snapshot, stock, v, verify_v33)
from test_startup_queue import RECV

BIND, SETUP, UNBIND = 0xfe2f218a, 0xfe2f2074, 0xfe2f2222
DETAIL = [(SETUP, 0xfe2f2220), (UNBIND, 0xfe2f2250), (0xfe28f0fc, 0xfe28f118),
          (0xfe516798, 0xfe5167b2), (0xfe28ec0c, 0xfe28ec3e), (0xfe28f024, 0xfe28f036)]
# Positive 8 uses successful identification, negative 8 supplies an
# identification error. Both submit command 8. Command 10 releases the slot.
CASES = {"duplicate": (8,), "rebind": (10, 8), "failed": (10, -8, 8),
         "again": (10, -8, 8, 10, 8)}
CAPTURES = tuple(CASES)


class Reuse(Presence):
    scenario = "mounted"
    timing = "early"
    detail = later_work = False

    def register_response(self, cmd, reg, value):
        if cmd == 0xfe74bdcc and reg == 4:
            self.presence_checks += 1
            return 4 if self.presence_checks % 2 == 0 else 0
        return 0

    def identify(self, device, geometry):
        if self.failed_ident:
            return 1
        for i, n in enumerate((7, 6, 9, 0x20003)):
            self.store(geometry+4*i, n)
        return 0

    def step(self, cpu, pc, size, data):
        if self.routing and pc in (BIND, SETUP):
            if not self.later_work:
                entry, args, _ = self.pending.popleft()
                v.require(entry == pc and args[0] == DEVICE, "initial setup boundary")
            self.detail = True
            v.require(cpu.reg_read(REGS[0]) == self.load(NODE+16) == DEVICE, "drive object")
            self.actions.append((pc, self.load(SLOT+8), self.load(DEVICE+0x54)))
        if self.detail and pc in (0xfe2f263e, 0xfe2f271c):
            self.detail = False
        if not self.detail and not self.later_work:
            return super().step(cpu, pc, size, data)
        if pc in (RECV, 0xfe28ea40):
            return super().step(cpu, pc, size, data)
        if pc == BRIDGE-1:
            # Observe the later drive replies without dispatching an extra
            # FileMgr completion for an already satisfied startup wait.
            self.replies_seen.append(tuple(cpu.reg_read(r) for r in REGS))
            cpu.reg_write(REGS[0], 0)
            cpu.reg_write(UC_ARM_REG_PC, cpu.reg_read(UC_ARM_REG_LR))
            return
        if pc == UNBIND:
            v.require(cpu.reg_read(REGS[0]) == DEVICE, "unbound object")
            self.actions.append((pc, self.load(SLOT+8), self.load(DEVICE+0x54)))
        if pc == 0xfe2f20a8:
            self.before_clear.append(self.load(DEVICE+0x54))
        if pc in self.boundaries:
            self.pending.appendleft((pc, *self.boundaries[pc]))
        Replay.step(self, cpu, pc, size, data)

    def command(self, kind):
        self.failed_ident = kind < 0
        command = abs(kind)
        if command == 8:
            Replay.call(self, 0xfe516777, (1, 0, 0), 0)
        else:
            Replay.call(self, 0xfe516799, (1,), 0)
        v.require(list(self.mail) == [(command, SLOT)], "worker message")
        self.cpu.reg_write(UC_ARM_REG_SP, SLOT+4096)
        self.cpu.emu_start(0xfe28e9b7, STOP, count=10000)
        v.require(self.cpu.reg_read(UC_ARM_REG_PC) == 0xfe28ea40
                  and not self.mail and not self.pending and not self.detail, "repeat worker")
        v.require(self.load(ROOT) == NODE and self.load(NODE+16) == DEVICE
                  and self.load(ROOT+4) == SLOT and self.load(DEVICE+0x40) == 1, "node reuse")
        self.recorded.append((self.load(SLOT+8), self.load(DEVICE+0x50), self.load(DEVICE+0x54)))

    def check_file(self):
        self.actions, self.replies_seen, self.recorded, self.before_clear = [], [], [], []
        self.failed_ident = False
        self.presence_checks = 0
        self.boundaries = {
            LOG: ((), 0), SHORT: ((None, None, None), self.register_response), 0xfe3f44d0: ((None, None), lambda name, n: 0x508+n),
            0xfe2f1592: ((), 0), 0xfe2f11e0: ((DEVICE, None), self.identify),
            0xfe31011e: ((), 0), 0xfe2bfb7e: ((0,), 0), 0xfe30fdcc: ((3, DEVICE+104), 0),
            0xfe30fca4: ((3, 0), 0), 0xfe30fe6a: ((3, None), 1), 0xfe2bf276: ((DEVICE, 0), 0),
            0xfe48b714: ((DEVICE+156, None, 65), 0), 0xfe2bfbdc: ((3,), 0),
            0xfe3f44e0: ((None, None), 0), 0xfe3f4480: ((None,), 0),
            POLL: ((), -1), RECOVER: ((DEVICE,), 1),
            SEND: ((QUEUE, ROOT+32, 0), self.drive_send),
        }
        with self.allow(*DETAIL):
            super().check_file()
            v.require(self.load(SLOT+8) == NODE and self.load(DEVICE) == ENTRY
                      and self.before_clear == [0], "first binding")
            self.routing = self.later_work = True
            saved = self.cpu.context_save()
            try:
                with self.allow(*ROUTE, *CODE):
                    Replay.call(self, ENTRY, (DEVICE, BUFFER, 12, 1), 0, limit=5000)
                    v.require(self.load(DEVICE+0x54) == 1, "prior read failure")
                    for kind in CASES[self.profile_name]:
                        self.command(kind)
            finally:
                self.cpu.context_restore(saved)
                self.routing = self.later_work = False
        self.check_lifetime()

    def check_lifetime(self):
        expected_actions = [(BIND, 0, 0), (SETUP, NODE, 0)]
        clears = [0]
        release = [(0, 3, 0, 10), (0, 5, 0, 10)]
        attach = [(0, 1, 0, 8), (0, 2, 0, 8), (0, 5, 0, 8)]
        repeat = [(0, 5, 0, 8)]
        states, replies = [(NODE, 0, 1)], repeat
        if self.profile_name != "duplicate":
            expected_actions.extend([(UNBIND, NODE, 1), (BIND, 0, 1), (SETUP, NODE, 1)])
            clears.append(1)
            states, replies = [(0, 0, 1), (NODE, 0, 0)], release + attach
        if self.profile_name in ("failed", "again"):
            states = [(0, 0, 1), (NODE, 1, 0), (NODE, 1, 0)]
            replies = release + [(0, 1, 0, 8), (1, 5, 0, 8)] + repeat
        if self.profile_name == "again":
            expected_actions.extend([(UNBIND, NODE, 0), (BIND, 0, 0), (SETUP, NODE, 0)])
            clears.append(0)
            states.extend([(0, 1, 0), (NODE, 0, 0)])
            replies.extend(release + attach)
        v.require(self.actions == expected_actions and self.before_clear == clears
                  and self.presence_checks == 2*(len(clears)-1), "binding lifetime")
        v.require(self.recorded == states and self.replies_seen == replies, "repeat outcomes")


def check_frames(dest):
    names = {f"v58-{heap}-{label}.png" for heap in ("nested", "fallback") for label in CAPTURES}
    v.require({p.name for p in dest.iterdir()} == names, "V58 capture set")
    for name in names:
        v.require(sha256((dest/name).read_bytes()).hexdigest() == PNG, "changed frame " + name)


def main(out, rom, dest=None):
    if dest:
        v.require(not dest.exists(), "choose a fresh capture directory")
        neutral()
    data = bundle(out, rom, verify_v33)
    pixels, packets = expected_pixels(*data[1:3]), stock(data[0])
    menus = commands = setups = 0
    for label in CASES:
        class Probe(Reuse):
            profile_name = label

        for pool, thumb, ten, kind in product(FLAGS, FLAGS, FLAGS, (0, 14)):
            r = Probe(data, packets, thumb, pool, ten, kind, "last")
            commands += len(r.recorded)
            setups += len(r.before_clear)
            r.finish_start(pixels)
            menus += 1
            if dest and not thumb and ten and kind == 14 and label in CAPTURES:
                heap = "nested" if pool else "fallback"
                snapshot(r, pixels, dest, f"{heap}-{label}", "v58")
        print("PASS:", label, "16 starts, later commands", len(r.recorded),
              "failure words before setup", r.before_clear, "final words", r.recorded[-1][1:])
    v.require((menus, commands, setups) == (64, 176, 128), "reuse coverage")
    if dest:
        check_frames(dest)
    print("PASS: 64 verified menus, 176 later commands and 128 setups on 64 objects")
    print("LIMIT: supplied later requests, responses, drive services and later bridge returns.")


if __name__ == "__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))
