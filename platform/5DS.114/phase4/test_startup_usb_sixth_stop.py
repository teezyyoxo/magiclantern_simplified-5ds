# SPDX-License-Identifier: GPL-2.0-or-later
"""V228. Give command 22 the next worker turn before consuming the seventh packet."""
from test_startup_usb_client_gate import DECODE
from test_startup_usb_exchange import GIVE, TAKE
from test_startup_usb_sixth_close import (ALT, DONE, DRIVER, LOOP, MSG, QUEUE, RECORD, SECOND,
                                          GeneratedClose, exercise)
from test_usb_replay import run, v


class Seventh(GeneratedClose):
    def reopen(self):
        super().reopen()
        self.consuming_client = False
        self.final_sample = 0
        self.enable_turn()
        v.require(self.load(QUEUE+16) == 10 and self.load(DONE+8) == 1,
                  "second enable completed")
        self.consuming_client = True
        self.code.append((0xfe3240f6, 0xfe324146))
        before = self.resources.copy()
        self.resources.update({TAKE: 0, GIVE: 0, 0xfe4dd394: 0, 0xfe4dd76a: 0, 0xfe4dd9d4: 0})
        self.slice(LOOP+1, DECODE)
        self.slice(DECODE+1, 0xfe49d7b0)
        self.resources = before
        v.require(self.packet_index == 7 and not self.load(ALT+8) and not self.load(DRIVER+8)
                  and self.load(QUEUE+16) == 0x1000a and self.load(MSG) == 23
                  and self.load(RECORD+32) == SECOND, "generated close queued USB stop")
        self.slice(0xfe49d7b1, 0xfe49d7b4)
        v.require(self.client_waits == [(self.done, 10000, 1)]*5 and not self.load(DONE+8),
                  "second stop took enable signal")
        self.consuming_client = False
        self.run_stop()
        v.require(self.load(QUEUE+16) == 10 and self.load(DONE+8) == 1, "stop completed")
        self.tokens_left = 1


if __name__ == "__main__":
    run("v228", exercise, [Seventh], "4 seventh packet closes with 4 enable signals consumed before stop completion")
