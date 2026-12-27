"""Pinned abort queue application and executable replay record."""
from pathlib import Path
import sys

import verify_v10 as shared

TAG = "v16"
PACKAGE = "5DS-114-v16-static-menu.BIN"
OUTPUTS = {src: name.replace("v10", TAG) for src, name in shared.OUTPUTS.items()}
EXTRA = shared.EXTRA + ("underlay", "stage_window", "gui_wait", "owner", "backlog", "used", "stop_pending",
                        "wait_count", "previous_message", "watch")
PINS = {
    "v16.bin": "ab058f14f72495874347151488942c58a9be1a95b8738f83a0f5a4fffce1bb71",
    PACKAGE: "b98f79beee66d87e30f7213d6acf009f2a8e3fa75ea48f60b5cfd064c7a4a561",
}
RECORD_HASH = "aebcc5ce335276a1b3a9d64e30e00d5ffe200f3006f090d34d944f1a20eac2e3"

if __name__ == "__main__":
    shared.verify(Path(sys.argv[1]), Path(sys.argv[2]), profile=sys.modules[__name__])
