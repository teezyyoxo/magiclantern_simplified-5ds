# SPDX-License-Identifier: GPL-2.0-or-later
"""V69. Keep the pending count and new reply of 1, changing only worker order."""
from pathlib import Path
import sys

from test_startup_usb_exchange import CASES, bundle, run_pair, stock, verify_v33
from test_startup_usb_reuse_completion import (ARM_TIMER, COUNT, DONE, DRIVER, HEAD, LOCK, MODE,
                                               MSG, QUEUE, RING, SEND_RETURN, STOP, Late,
                                               Selection, services, v)


class Fresh(Selection):
    reply = 1

    def check_end(self):
        Late.check_end(self)
        v.require(self.load(DRIVER+28) == 2 and self.load(DONE+8) == 1, "same starting state")
        self.inputs = iter([*services((1,)), *services(())])
        self.enter(0xfe2db0a7)
        v.require(self.load(MSG) == 24 and self.load(RING+8) == MSG and self.load(DONE+8) == 1,
                  "second 24 with a pending completion")
        self.worker_turn()
        self.slice(SEND_RETURN | 1, 0xfe49d930)
        v.require(self.results[-1] == (0xfe49d91e, 0, 0) and self.load(DRIVER+28) == 1
                  and not self.load(DONE+8) and self.load(QUEUE+16) == 10, "new status read")
        self.slice(0xfe49d931, SEND_RETURN)
        v.require(self.load(MSG) == 27 and self.load(RING+12) == MSG
                  and self.load(QUEUE+16) == 0x1000a and not self.load(MODE), "follow-up 27")
        self.turn()
        self.slice(SEND_RETURN | 1, STOP)
        v.require(self.results[-1] == (0xfe49d948, 0, 0) and self.frees == [24, 25, 24, 27]
                  and self.load(QUEUE+16) == 10 and self.load(LOCK+8) == 1 and not self.load(HEAD)
                  and not self.load(DONE+8) and self.load(MODE) == self.load(DRIVER+28) == 1
                  and self.callbacks[-1] == (ARM_TIMER, 1) and self.load(COUNT) == self.before
                  and next(self.inputs, None) is None, "mode 1 selected")
        self.checked = True


def main(out, rom):
    data = bundle(out, rom, verify_v33)
    runs = 0
    for r in run_pair(Fresh, data, stock(data[0]), "combined", CASES["combined"]):
        v.require(r.checked, "missing selection")
        runs += 1
    v.require(runs == 2, "both heaps")
    print("PASS: 2 combined starts, 2 follow-up requests and 2 mode-1 timers")


if __name__ == "__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))
