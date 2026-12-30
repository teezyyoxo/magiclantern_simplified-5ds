# SPDX-License-Identifier: GPL-2.0-or-later
"""V151. Compare a second stop call with a stop that took the command 27 signal."""
from test_startup_usb_enable_next import DONE, MSG, NextWait, QUEUE
from test_startup_usb_exchange import DRIVER, STOP, TAKE
from test_startup_usb_pair_state import exercise
from test_usb_replay import run, v


class StopWait(NextWait):
    def stop_entry(self):
        self.code.extend([(0xfe49d782, 0xfe49d7cc), (0xfe49df0c, 0xfe49df12)])
        count = len(self.actions)
        v.require(self.load(DONE+8) == self.load(DRIVER+8) == 1
                  and self.inject(0xfe49d783) == STOP, "direct stop")
        v.require(self.load(MSG) == 23 and self.load(QUEUE+16) == 0x1000a
                  and not self.load(DRIVER+8) and not self.load(DONE+8)
                  and self.actions[count:].count((TAKE, self.done, 10000)) == 1,
                  "stop took prior signal with 23 queued")
        count = len(self.actions)
        v.require(self.inject(0xfe49d783) == STOP and len(self.actions) == count
                  and self.load(QUEUE+16) == 0x1000a and not self.load(DONE+8), "stop skipped")
        self.tokens_left = 0

    def consume_pair(self):
        super().consume_pair()
        # An isolated comparison before allowing the client to process close 3.
        self.stop_entry()


if __name__ == "__main__":
    run("v151", exercise, [StopWait], "4 stops consumed command 27 signals with 4 repeat stops skipped")
