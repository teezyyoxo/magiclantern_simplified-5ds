# SPDX-License-Identifier: GPL-2.0-or-later
"""V70. Check the two property producers and look for independent USB resumption."""
from test_services import Replay
from test_startup_usb_late import (COUNT, CURRENT, DONE, HEAD, IDLE, MODE, POSTER, SENDER, STOP,
                                   SWITCH, TIMER, TWO, WAIT, WAKE, CLEAR, Late, v)
from test_startup_worker_events import SET
from test_startup_workers import EVENT, ONE
from test_usb_replay import run

ROOT = 0x4fbc
OBJECT, INPUT, PAYLOAD, PACKET = (0x380000+i for i in (0, 256, 512, 768))
WIDE, SHORT = 0xfe418598, 0xfe41853c
STORE_WIDE, STORE_SHORT = 0xfe418590, 0xfe418534
KEYS = (0x80030016, 0x80030017, 0x80030019)
CLOCKS = (1, 3000, 4000, 10000, 15000, 180000)


def producers(r):
    r.code = [(STORE_SHORT, 0xfe4185ec), (0xfe4181b0, 0xfe418208), (0xfe417f9c, 0xfe417fa2)]
    for page in (0x4000, OBJECT):
        if not any(lo <= page <= hi for lo, hi, _ in r.cpu.mem_regions()):
            r.cpu.mem_map(page, 4096)
    r.store(ROOT, OBJECT)
    r.store(OBJECT+4, 42)
    r.store(OBJECT+8, 43)
    wide = [r.load(0xfe74529c+i*4) for i in range(10)]
    short = [r.load(0xfe7452c4+i*4) for i in range(3)]
    v.require(wide[:3] == short and wide[1:3] == [KEYS[1], KEYS[0]]
              and wide[4] == KEYS[2] and KEYS[2] not in short, "subscription overlap")

    def clear(dest, length):
        r.cpu.mem_write(dest, bytes(length))
        return dest

    def copy(dest, src, length):
        r.cpu.mem_write(dest, bytes(r.cpu.mem_read(src, length)))
        return dest

    for order in ((STORE_WIDE, STORE_SHORT), (STORE_SHORT, STORE_WIDE)):
        for store in order:
            handle = 57 if store == STORE_WIDE else 58
            Replay.call(r, store | 1, (handle,), handle)
            v.require(r.load(OBJECT+40) == handle, "shared subscription slot")
        for path, entry, keys in ((5, WIDE, wide), (6, SHORT, short)):
            for key, value in zip(KEYS, (1, 0, 16)):
                if key not in keys:
                    continue
                r.store(INPUT, value)
                r.store(PAYLOAD, 0xffffffff)
                r.cpu.mem_write(PACKET, bytes([0xff])*24)
                Replay.call(r, entry | 1, (key, 0, INPUT, 4), 0,
                            (0xfe41847c, (0, 4), PAYLOAD),
                            (0xfe3f44f8, (PAYLOAD, 4), clear),
                            (0xfe3f4528, (PAYLOAD, INPUT, 4), copy),
                            (0xfe3f4508, (24,), PACKET),
                            (0xfe3f4488, (43,), 0),
                            (0xfe3f4530, (0x42, 1, None, 0, 0), 0),
                            (0xfe4644fe, (42, OBJECT, path, PACKET, 24), 0),
                            (0xfe4661f4, (handle, key), 0))
                v.require([r.load(PACKET+i) for i in range(0, 16, 4)] == [0, key, PAYLOAD, 4]
                          and r.load(PAYLOAD) == value and r.load(OBJECT+40) == handle,
                          "property packet and acknowledgment")


class Observe(Late):
    after_suspend = True
    worker_first = True

    def still_suspended(self):
        v.require(all(self.cpu.mem_read(p+73, 1) == b"\x02" for p in (SENDER, POSTER))
                  and self.load(CURRENT) == IDLE and not self.load(self.row)
                  and not self.load(HEAD) and not self.returns and not self.callbacks
                  and self.load(DONE+8) == 1 and not self.load(MODE) and self.load(COUNT) == self.before
                  and self.load(TIMER) == 0xffffffff and self.load(EVENT) == ONE
                  and self.load(EVENT+24) == TWO, "no independent resumption")

    def resume(self):
        # Check elapsed time and dispatch before the explicit V66 resume control.
        start = self.now
        for elapsed in CLOCKS:
            self.now = start+elapsed
            self.tick()
            self.inject(0x80000a97)
            self.still_suspended()
        self.store(CURRENT+4, 1)
        v.require(self.inject(SET, self.live, 16) == STOP, "live DMA post")
        self.store(CURRENT+4, 0)
        self.inject(0x80000a97)
        v.require(self.load(CURRENT) == TWO, "DMA dispatch")
        self.slice(self.start_task(TWO), SWITCH)
        self.save_worker()
        v.require(not self.load(EVENT+32) and self.worker == [WAKE, CLEAR, WAIT]*2, "DMA service")
        self.still_suspended()
        super().resume()
        self.checked = True


class Before(Observe):
    after_suspend = False


if __name__ == "__main__":
    run("v70", producers, [Before, Observe],
        "640 property packets, 48 clock checks, 8 DMA wakes and 8 explicit resumes")
