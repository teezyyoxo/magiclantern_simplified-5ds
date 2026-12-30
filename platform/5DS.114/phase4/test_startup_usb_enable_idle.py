# SPDX-License-Identifier: GPL-2.0-or-later
"""V129. Check signal delivery and task wake with the original caller suspended."""
from test_startup_usb_channel_schedule import CURRENT, IDLE, MUTEX, POSTER, SENDER, STOP, TIMERS
from test_startup_usb_client_duplicate import exercise
from test_startup_usb_enable_credit import DONE, DRIVER, Enable, QUEUE
from test_startup_usb_exchange import MSG, TAKE
from test_startup_usb_recovery_handoff import WAKE
from test_startup_usb_resume_sources import TABLE
from test_usb_replay import run, v


class IdleEnable(Enable):
    def check_recovery(self, mode):
        self.code.append((0x800018c6, 0x80001900))
        for task in (SENDER, POSTER):
            v.require(self.cpu.mem_read(task+76, 1) == bytes([0])
                      and self.inject(WAKE, task) == STOP, "wake task")
        for delta in (1, 10000, 15000, 180000):
            self.now += delta
            self.tick()
            self.inject(0x80000a97)
            v.require(self.load(CURRENT) == IDLE and not self.load(self.row) and not self.load(TIMERS)
                      and not self.load(MUTEX+8) and not self.returns and not self.callbacks
                      and self.load(TABLE+4) == mode and self.load(DONE+8) == 1
                      and self.load(QUEUE+16) == 10 and self.load(DRIVER+28) == 2
                      and all(self.cpu.mem_read(task+73, 1) == bytes([2])
                              and self.cpu.mem_read(task+76, 1) == bytes([1])
                              for task in (SENDER, POSTER)), "no independent continuation")

    def release_sender(self):
        self.expire_sender()
        self.finish_work()
        self.observe_late()
        self.code.append((0xfe49d738, 0xfe49d782))
        v.require(not self.load(TABLE) and not self.load(DRIVER+8), "inactive driver")
        # Direct entry is a supplied comparison with the selector still zero.
        prior = len(self.actions)
        v.require(self.inject(0xfe49d739) == STOP and not self.load(DONE+8)
                  and self.load(MSG) == 22 and (TAKE, self.done, 10000) in self.actions[prior:],
                  "enable took the setup signal")
        self.enable_turn()
        self.check_suspension()
        self.check_recovery(0)
        self.check_suspension()
        self.resume_control()


if __name__ == "__main__":
    run("v129", exercise, [IdleEnable], "4 direct enable completions and 8 task wakes before explicit resume")
