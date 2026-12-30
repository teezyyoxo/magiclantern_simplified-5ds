# SPDX-License-Identifier: GPL-2.0-or-later
"""V186. Carry the outstanding close through client release before resuming setup."""
from test_startup_usb_client_reopen import CLEAN, DISCONNECT
from test_startup_usb_delayed_client import OBJ
from test_startup_usb_enable_idle import IdleEnable
from test_startup_usb_resume_sources import DEFAULTS, slots
from test_startup_usb_stop_review import (DONE, RECORD, SET_MODE, STOP, TABLE,
                                          SelectedStop, exercise)
from test_usb_replay import run, v

SELECT_ALT = 0xfe572408


class Cleanup(SelectedStop):
    expected_mode = 0

    def stop_wait(self):
        super().stop_wait()
        self.cleanup_context = self.cpu.context_save()

    def cleanup(self):
        self.resources.update({pc: value for pc, _, value in [*DISCONNECT, *CLEAN]})
        self.code.extend([(0xfe3111a2, 0xfe3111c0), (0xfe571dfa, 0xfe571e4c), (0xfe571b66, 0xfe571b84),
                          (0xfe572f0c, 0xfe572f1c)])
        self.store(RECORD, 0)
        self.slice(0xfe49d7b5, SELECT_ALT)
        v.require(not self.load(RECORD+32) and not self.load(OBJ+80)
                  and self.load(TABLE) == 2 and not self.load(TABLE+4)
                  and not self.load(TABLE+8) and self.load(DONE+8) == 1
                  and slots(self) == DEFAULTS, "client retired before alternate")

    def consume_pair(self):
        super().consume_pair()
        manager = self.cpu.context_save()
        self.cpu.context_restore(self.cleanup_context)
        self.consuming_client = True
        self.cleanup()
        self.consuming_client = False
        self.cpu.context_restore(manager)

    def release_sender(self):
        self.expire_sender()
        self.finish_work()
        self.observe_late()
        self.register_client()
        self.code.append((SET_MODE, SET_MODE+6))
        v.require(self.client_posts == [3, 2] and not self.load(TABLE)
                  and self.inject(SET_MODE+1, 2) == STOP, "supplied selector")
        self.consume_pair()
        IdleEnable.check_recovery(self, self.expected_mode)
        self.resume_control()
        v.require(self.state_dispatches == 1 and self.client_posts[-1] == 2
                  and self.load(DONE+8) == 1, "explicit resume")
        self.watching = False


if __name__ == "__main__":
    run("v186", exercise, [Cleanup], "4 client releases with 8 task wakes before explicit resume")
