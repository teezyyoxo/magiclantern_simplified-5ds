# SPDX-License-Identifier: GPL-2.0-or-later
"""V187. Finish the client close and select the alternate while setup is suspended."""
from test_startup_usb_client_close import START_ALT
from test_startup_usb_client_gate import LOOP
from test_startup_usb_recovery_clean import Cleanup, DONE, RECORD, SELECT_ALT, TABLE, exercise
from test_startup_usb_selector_store import state
from test_usb_replay import run, v


class Switched(Cleanup):
    expected_mode = 1

    def alternate_services(self):
        self.resources.update({pc: value for pc, _, value in START_ALT})

    def cleanup(self):
        super().cleanup()
        self.code.append((0xfe310ec2, 0xfe310efa))
        self.alternate_services()
        self.slice(SELECT_ALT+1, LOOP)
        v.require(state(self) == (1, 1, 0, 2) and self.load(RECORD+36) == 1
                  and not self.load(RECORD+32) and not self.load(RECORD+44)
                  and self.load(DONE+8) == 1 and not self.state_dispatches, "alternate before resume")


if __name__ == "__main__":
    run("v187", exercise, [Switched], "4 alternate selections and 8 task wakes before explicit resume")
