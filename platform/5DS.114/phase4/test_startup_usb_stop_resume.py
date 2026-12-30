# SPDX-License-Identifier: GPL-2.0-or-later
"""V158. Supply enable and stop while the original setup caller is suspended."""
from test_startup_usb_enable_idle import IdleEnable, TABLE
from test_startup_usb_exchange import DRIVER, MSG, STOP, TAKE
from test_startup_usb_stop_queue import DONE, StopWorker, exercise
from test_usb_replay import run, v


class SuspendedStop(StopWorker):
    final_sample = 0

    def after_enable(self):
        self.stop_entry()
        self.run_stop()
        v.require(self.load(DONE+8) == 1 and not self.load(DRIVER+8), "stop completed")
        self.tokens_left = 1

    def release_sender(self):
        self.expire_sender()
        self.finish_work()
        self.observe_late()
        self.code.append((0xfe49d738, 0xfe49d782))
        v.require(not self.load(TABLE) and not self.load(DRIVER+8), "inactive driver")
        prior = len(self.actions)
        v.require(self.inject(0xfe49d739) == STOP and not self.load(DONE+8)
                  and self.load(MSG) == 22 and (TAKE, self.done, 10000) in self.actions[prior:],
                  "direct enable consumed late setup")
        self.enable_turn()
        self.after_enable()
        self.check_suspension()
        IdleEnable.check_recovery(self, 0)
        self.check_suspension()
        self.resume_control()


if __name__ == "__main__":
    run("v158", exercise, [SuspendedStop], "4 enable and stop sequences with 8 wake requests before resume")
