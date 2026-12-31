# SPDX-License-Identifier: GPL-2.0-or-later
"""V229. Return from the second stop through client cleanup."""
from test_startup_usb_delayed_client import OBJ, TEMPLATE
from test_startup_usb_resume_sources import DEFAULTS, slots
from test_startup_usb_selector_store import state
from test_startup_usb_sixth_stop import DONE, LOOP, QUEUE, RECORD, SECOND, Seventh, exercise
from test_usb_replay import run, v


class Retired(Seventh):
    def reopen(self):
        super().reopen()
        self.consuming_client = True
        self.watching = True
        self.slice(0xfe49d7b5, LOOP)
        self.watching = False
        v.require(not self.load(RECORD+32) and not self.load(RECORD+36)
                  and not self.load(SECOND+80) and self.load(OBJ+80) == self.load(TEMPLATE+80)
                  and state(self) == (2, 0, 0, 0) and slots(self) == DEFAULTS
                  and self.load(DONE+8) == 1 and self.load(QUEUE+16) == 10
                  and self.packet_index == len(self.client_posts) == 7, "second release")


if __name__ == "__main__":
    run("v229", exercise, [Retired], "4 seven-packet returns to the client loop with one signal remaining")
