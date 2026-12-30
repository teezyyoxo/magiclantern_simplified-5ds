# SPDX-License-Identifier: GPL-2.0-or-later
"""V194. Consume the alternate open in the suspended setup replay."""
from test_startup_usb_client_gate import DECODE, LOOP, RECORD
from test_startup_usb_delayed_client import OBJ, TEMPLATE
from test_startup_usb_exchange import GIVE, TAKE
from test_startup_usb_recovery_packet import ALT, DONE, OpenPacket, exercise
from test_startup_usb_selector_store import state
from test_usb_replay import run, v


class AlternateClient(OpenPacket):
    def cleanup(self):
        super().cleanup()
        self.code.extend([(0xfe32417e, 0xfe3241ac), (0xfe4d315a, 0xfe4d3176),
                          (0xfe323f48, 0xfe323f4e), (0xfe324030, 0xfe3240ce)])
        if not any(lo <= 0xd6000000 <= hi for lo, hi, _ in self.cpu.mem_regions()):
            self.cpu.mem_map(0xd6000000, 4096)
        self.store(ALT+8, 0)
        # Supply the alternate lock and device services on this client turn only.
        before = self.resources.copy()
        self.resources.update({TAKE: 0, GIVE: 0, 0xfe4dd2ca: 0, 0xfe3f4440: 7,
                               0xfe3f4448: 0, 0xfe3f3daa: 0})
        self.slice(LOOP+1, DECODE)
        self.slice(DECODE+1, LOOP)
        self.resources = before
        v.require(self.packet_index == 5 and self.load(RECORD+32) == OBJ
                  and self.load(OBJ+80) == self.load(TEMPLATE+80) and self.load(OBJ+64) == 42
                  and self.load(RECORD+36) == self.load(ALT+8) == self.load(DONE+8) == 1
                  and state(self) == (1, 1, 0, 2) and not self.state_dispatches,
                  "alternate enabled with setup still suspended")


if __name__ == "__main__":
    run("v194", exercise, [AlternateClient], "4 alternate client enables and 8 wake requests before resume")
