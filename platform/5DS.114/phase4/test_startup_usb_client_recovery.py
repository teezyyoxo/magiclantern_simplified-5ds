# SPDX-License-Identifier: GPL-2.0-or-later
"""V110. Run the two queued USB commands after reuse of the setup signal."""
from test_startup_usb_client_wait import Eleven, Ten
from test_startup_usb_driver_close import exercise, shutdown
from test_startup_usb_exchange import DONE, DRIVER, QUEUE
from test_startup_usb_late import SENDER
from test_startup_usb_status import PIN, services
from test_usb_replay import run, v


class Complete:
    def observe_late(self):
        super().observe_late()
        # The V100 client wait has returned with the command still queued.
        # Use the real worker and signal service. Supply only its input samples.
        if self.usb_command == 26:
            self.inputs = iter(services((2,)))
        else:
            samples = shutdown(True)[:-1]
            v.require(samples[0][0] == PIN, "direct line sample")
            self.inputs = iter(samples)
        setup_releases, self.frees = self.frees, []
        self.turn()
        command_releases, self.frees = self.frees, setup_releases
        v.require(command_releases == [self.usb_command] and next(self.inputs, None) is None
                  and self.load(QUEUE+16) == 10 and self.load(DONE+8) == 1
                  and self.load(DRIVER+28) == 2, "another unclaimed completion")
        self.tokens_left = 1
        for delta in (1, 10000, 15000, 180000):
            self.now += delta
            self.tick()
            self.inject(0x80000a97)
            self.check_suspension()
            v.require(self.cpu.mem_read(SENDER+73, 1) == bytes([2])
                      and self.load(QUEUE+16) == 10, "no independent return")


class Command26(Complete, Eleven):
    pass


class Command27(Complete, Ten):
    pass


if __name__ == "__main__":
    run("v110", exercise, [Command26, Command27],
        "8 client waits, 8 worker completions and 8 pending signals before explicit resume")
