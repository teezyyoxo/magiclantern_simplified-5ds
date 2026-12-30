# SPDX-License-Identifier: GPL-2.0-or-later
"""V160. Run the posted client sequence before explicitly resuming setup."""
from test_startup_usb_delayed_client import OBJ, Returned
from test_startup_usb_driver_close import shutdown
from test_startup_usb_enable_handoff import PIN, REGISTERED, REPLY, read, reply
from test_startup_usb_enable_idle import IdleEnable, STOP, TABLE
from test_startup_usb_pair_state import exercise
from test_startup_usb_selector_store import SET_MODE
from test_startup_usb_stop_worker import DECODE, DONE, DRIVER, LOOP, MSG, Posted, QUEUE, RECORD
from test_usb_replay import run, v


class SelectedStop(Posted):
    def deliver_notice(self):
        self.code.extend([(0xfe49d0f2, 0xfe49d236), (0xfe572108, 0xfe5721c2),
                          (0xfe2dcfc8, 0xfe2dcfd4), (0xfe31161e, 0xfe311624)])
        for p, w in ((0x9f1c, 0), (0x9f20, 1), (RECORD+28, 0), (RECORD+60, 0)):
            self.store(p, w)
        self.checking = True
        self.drain_one(21, [read(24, REPLY), (PIN, (REGISTERED,), 1), read(24, REPLY),
                            *reply((1, 0, 0, 0)), read(29, 0)])
        self.checking = False
        v.require(self.load(QUEUE+16) == 10 and self.client_posts == [3, 2, 10]
                  and self.load(RECORD+60) == self.load(DONE+8) == 1, "notice before resume")

    def consume_pair(self):
        Returned.consume_pair(self)
        self.enable_turn()
        self.deliver_notice()
        saved = self.cpu.context_save()
        self.cpu.context_restore(self.client_context)
        self.consuming_client = True
        self.code.extend([(0xfe57289e, 0xfe572916), (0xfe310cde, 0xfe310d0c),
                          (0xfe49dd00, 0xfe49dd32)])
        self.slice(LOOP+1, DECODE)
        self.slice(DECODE+1, LOOP)
        self.consuming_client = False
        v.require(self.packet_index == 3 and self.client_posts == [3, 2, 10, 3]
                  and self.load(MSG) == 27 and not self.load(DONE+8), "posted close")
        self.drain_one(27, shutdown(True)[:-1])
        self.consuming_client = True
        self.client_stop()
        v.require(self.packet_index == 4 and self.load(RECORD+32) == OBJ
                  and not self.load(DRIVER+8) and not self.state_dispatches, "stopped before resume")
        self.cpu.context_restore(saved)

    def release_sender(self):
        self.expire_sender()
        self.finish_work()
        self.observe_late()
        self.register_client()
        v.require(self.client_posts == [3, 2] and not self.load(TABLE)
                  and self.load(DONE+8) == 1, "late registration")
        # Positive selector control from V130. Do not resume the sender yet.
        self.code.append((SET_MODE, SET_MODE+6))
        v.require(self.inject(SET_MODE+1, 2) == STOP and self.load(TABLE) == 2
                  and not self.load(TABLE+4), "selector only")
        self.consume_pair()
        IdleEnable.check_recovery(self, 2)
        self.resume_control()
        v.require(self.state_dispatches == 1 and self.client_posts == [3, 2, 10, 3, 2]
                  and self.load(DONE+8) == 1, "additional open after resume")
        self.watching = False


if __name__ == "__main__":
    run("v160", exercise, [SelectedStop], "4 posted stop sequences and 8 task wakes before explicit resume")
