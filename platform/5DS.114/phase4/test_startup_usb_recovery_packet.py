# SPDX-License-Identifier: GPL-2.0-or-later
"""V188. Follow retained alternate initialization to a posted client open."""
from test_startup_usb_client_queue import ALT, CALLBACK
from test_startup_usb_recovery_switch import DONE, Switched, exercise
from test_usb_replay import run, v


class OpenPacket(Switched):
    def step(self, cpu, pc, size, data):
        # Use the firmware entries in place of the two V65 service returns.
        if self.consuming_client and pc in (0xfe323e6c, 0xfe3244e8):
            return
        super().step(cpu, pc, size, data)

    def alternate_services(self):
        for offset, value in ((12, 1), (16, 101), (20, 102), (24, 42), (28, 49)):
            self.store(ALT+offset, value)
        self.resources.update({0xfe4c3f74: 0, 0xfe4c3fc4: 0, 0xfe496ec2: 0})
        self.code.extend([(0xfe323e6c, 0xfe323edc), (0xfe3244e8, 0xfe324536),
                          (0xfe324212, 0xfe324248)])
        if not any(lo <= 0x32000 <= hi for lo, hi, _ in self.cpu.mem_regions()):
            self.cpu.mem_map(0x32000, 4096)
        self.cpu.mem_write(0x32f00, bytes(12))

    def cleanup(self):
        super().cleanup()
        v.require(self.load(ALT+48) == CALLBACK and self.load(ALT) == 1
                  and self.client_posts == [3, 2, 10, 3, 2] and self.packet_index == 4
                  and self.load(DONE+8) == 1, "alternate open pending before resume")

    def release_sender(self):
        super().release_sender()
        v.require(self.client_posts == [3, 2, 10, 3, 2, 2], "additional open after resume")


if __name__ == "__main__":
    run("v188", exercise, [OpenPacket], "4 alternate open posts followed by 4 more opens after explicit resume")
