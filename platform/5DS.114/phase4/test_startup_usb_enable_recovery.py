# SPDX-License-Identifier: GPL-2.0-or-later
"""V130. Can a published selector and completed enable independently recover setup?"""
from test_startup_usb_client_duplicate import exercise
from test_startup_usb_client_gate import RECORD
from test_startup_usb_delayed_client import Returned
from test_startup_usb_enable_idle import DONE, IdleEnable, STOP, TABLE
from test_startup_usb_selector_store import SET_MODE
from test_usb_replay import run, v


class Selected(IdleEnable):
    def release_sender(self):
        self.expire_sender()
        self.finish_work()
        self.observe_late()
        self.register_client()
        v.require(self.client_posts == [3, 2] and not self.load(TABLE) and not self.load(TABLE+4)
                  and self.load(DONE+8) == 1, "late registration while suspended")
        # Supply the setter as a comparison. The initial setup caller has not returned.
        self.code.append((SET_MODE, SET_MODE+6))
        v.require(self.inject(SET_MODE+1, 2) == STOP and self.load(TABLE) == 2
                  and not self.load(TABLE+4), "only selector published")
        self.consume_pair()
        v.require(self.load(RECORD+36) == 1 and self.client_posts == [3, 2]
                  and self.load(TABLE+4) == 2 and not self.state_dispatches, "client enabled")
        self.check_recovery(2)
        self.resume_control()
        v.require(self.state_dispatches == 1 and self.client_posts == [3, 2, 2]
                  and self.load(DONE+8) == 1, "additional open only after explicit resume")
        self.watching = False

    def consume_pair(self):
        # Use the V110 client while the setup sender is suspended.
        Returned.consume_pair(self)
        self.enable_turn()


if __name__ == "__main__":
    run("v130", exercise, [Selected], "4 selected clients completed enable with setup still suspended")
