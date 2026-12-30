# SPDX-License-Identifier: GPL-2.0-or-later
"""V159. Re-enable with the stop signal pending and setup still suspended."""
from test_startup_usb_stop_resume import DONE, DRIVER, MSG, STOP, SuspendedStop, TABLE, TAKE, exercise
from test_usb_replay import run, v


class Repeated(SuspendedStop):
    def after_enable(self):
        super().after_enable()
        prior = len(self.actions)
        v.require(self.inject(0xfe49d739) == STOP and not self.load(DONE+8)
                  and self.load(MSG) == 22 and self.load(DRIVER+8) == 1
                  and self.actions[prior:].count((TAKE, self.done, 10000)) == 1,
                  "second enable consumed the stop completion")
        self.enable_turn()
        prior = len(self.actions)
        v.require(self.inject(0xfe49d739) == STOP and not self.load(TABLE)
                  and self.load(DONE+8) == 1 and len(self.actions) == prior,
                  "active enable skipped without consuming the new signal")


if __name__ == "__main__":
    run("v159", exercise, [Repeated], "4 re-enables took stop signals and 4 active repeats left signals intact")
