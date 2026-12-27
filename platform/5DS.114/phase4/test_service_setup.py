# SPDX-License-Identifier: GPL-2.0-or-later
"""EOS 5DS 1.1.4. Distinguish GUI startup from injected shutdown services."""
from pathlib import Path
import sys

import test_v10
from test_early_shutdown import Early
from test_first_display import STAGES, Waiting
from test_gui_start import QUEUE
from test_v10 import GUI, READY
from test_v13 import CTRL, FM, PM, TOKEN
from test_v18 import SCHEDULES, bundle, expected_pixels, neutral, snapshot, stock, v
import verify_v19 as profile

# Shutdown registration token, file manager, property manager, control service.
SLOTS = (0x4914, 0x50b0, 0x511c, 0xd2a0)


def check_slots(r, injected=False):
    expected = (TOKEN, FM, PM, CTRL) if injected else (0, 0, 0, 0)
    v.require(tuple(r.load(a) for a in SLOTS) == expected, "service fixture changed")
    v.require(r.load(GUI + 0x30) == QUEUE and r.load(GUI + 0x28) == 1 and
              not r.load(GUI + 12), "GUI queue missing or unexpected key")


def main(out, rom_path, dest=None, *, profile=profile):
    if dest:
        neutral()
    data = bundle(out, rom_path, profile)
    pixels, packets = expected_pixels(*data[1:3]), stock(data[0])
    for thumb in (False, True):
        mode = "thumb" if thumb else "arm"
        for hold in (*STAGES, None):
            r = Early(data, packets, thumb, *SCHEDULES[0])
            r.hold = hold
            try:
                r.start(pixels)
            except Waiting:
                v.require(STAGES[r.index] == hold, "wrong display stop")
                check_slots(r)
                if dest and not thumb and hold == "frame":
                    snapshot(r, test_v10.BACKGROUND, dest, "before-services", profile.TAG)
                r.prepare(data[0])
                check_slots(r, injected=True)
                r.check_stage()
                print("PASS:", mode, hold, "GUI queue exists before shutdown fixture")
            else:
                v.require(hold is None and r.load(READY) == 1, "unexpected first paint")
                check_slots(r)
                if dest and not thumb:
                    snapshot(r, pixels, dest, "gui-only", profile.TAG)
                print("PASS:", mode, "Shoot reached without shutdown fixture")
    print("LIMIT: zero-initialized simulator slots say nothing about real service order.")


if __name__ == "__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))
