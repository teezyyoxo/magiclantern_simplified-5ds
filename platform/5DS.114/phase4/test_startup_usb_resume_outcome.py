# SPDX-License-Identifier: GPL-2.0-or-later
"""V199. Check dispatch, selector replacement, timer and queue after explicit resume."""
from test_startup_usb_channel_schedule import ARM_TIMER, MUTEX, OBJECT, WATCH
from test_startup_usb_recovery_order import AlternateClient, DONE, exercise, state
from test_usb_replay import run, v

DISPATCH, SELECT = 0xfe49d966, 0xfe310f1a


class ResumeTrace(AlternateClient):
    following = False

    def step(self, cpu, pc, size, data):
        if self.following and pc in (DISPATCH, SELECT, ARM_TIMER):
            self.sequence.append((pc, state(self), len(self.client_posts),
                                  self.load(DONE+8), self.load(OBJECT+16), self.load(MUTEX+8)))
        super().step(cpu, pc, size, data)

    def resume_control(self):
        v.require(not self.callbacks and not self.returns and self.packet_index == 5,
                  "client ran before resume")
        self.sequence = []
        self.following = True
        super().resume_control()
        self.following = False
        alternate = (1, 1, 0, 2)
        # Each sample is taken before the instruction. The manager still owns
        # its lock with four channel messages queued and one signal available.
        v.require(self.sequence == [
            (DISPATCH, alternate, 5, 1, 0x4000a, 0),
            (SELECT, alternate, 6, 1, 0x4000a, 0),
            (ARM_TIMER, (2, 2, 2, 2), 6, 1, 0x4000a, 0),
        ], "dispatch, publication and timer order")
        v.require(self.callbacks == [(ARM_TIMER, 2)] and self.load(WATCH) == 59
                  and self.client_posts == [3, 2, 10, 3, 2, 2] and self.packet_index == 5,
                  "new open pending after timer registration")

    def drain_manager(self, count):
        super().drain_manager(count)
        v.require(count == 4 and self.load(OBJECT+16) == 10 and self.load(DONE+8) == 1
                  and self.load(MUTEX+8) == 1 and self.packet_index == 5
                  and state(self) == (2, 2, 2, 2), "channel queue drained separately")


if __name__ == "__main__":
    run("v199", exercise, [ResumeTrace], "4 explicit resumes with 4 timer registrations and 16 channel deliveries")
