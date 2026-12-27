# SPDX-License-Identifier: GPL-2.0-or-later
"""5DS.114. Return the delayed file manager request through its state handler."""
from pathlib import Path
import sys

from test_late_replies import Replies
from test_v13 import FM
from test_v15 import LOG, base, expected_pixels, profile, stock, v


def media_return(r):
    # FE5A8286 has already queued message 4 with callback and mask.
    # Model service delivery and the non-recording state query. The
    # stock handler dispatches the callback and clears its own busy flag.
    v.require(r.media == (0xfe0f2a9d, 0x80) and r.load(FM+0x208) == 1 and
              r.load(FM+0x210) == 1 and r.load(r.seq+32) == 0x8000, "media precondition")
    lock, state = 0x156, 0x158
    r.store(FM+20, lock)
    r.store(FM+8, state)
    r.code += [(0xfe31d6a0, 0xfe31d6fe), (0xfe31d74c, 0xfe31d774)]
    info = (LOG, (0x24, 3), 0)

    def release(*_):
        v.require(r.load(FM+0x208) == 1 and not r.fifo, "media cleared before release")
        return 0

    r.call(0xfe31d6a1, (FM, *r.media), state, info, (0xfe3f44e0, (lock, 0), 0), info,
           (0xfe3fb3d8, (), 0), (0xfe3f4488, (state,), 0), info,
           (LOG, (0, 2), 0), (LOG, (0, 0x16), 0),
           (0xfe3fb3f6, (), 0), (0xfe3f4480, (lock,), release))
    r.media = None
    v.require(not r.load(FM+0x208) and not r.fifo and not r.writes and
              r.load(r.seq+32) == 0x8000, "media callback advanced GUI")
    print("PASS: delayed file manager returned, busy cleared after callback, GUI still pending")


def run(out, rom_path):
    rom, core, symbols, _, _ = base.bundle(out, rom_path, profile)
    pixels = expected_pixels(core, symbols)
    r = Replies(rom, core, symbols, stock(rom))
    r.start(pixels)
    r.prepare(rom, True)
    r.use_timer = r.overdue_media = True
    r.begin()
    media_return(r)


if __name__ == "__main__":
    run(Path(sys.argv[1]), Path(sys.argv[2]))
