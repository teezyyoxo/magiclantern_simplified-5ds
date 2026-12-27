"""Pinned callback ownership application and executable replay record."""
from pathlib import Path
import sys

import verify_v10 as shared

TAG = "v29"
PACKAGE = "5DS-114-v29-static-menu.BIN"
OUTPUTS = {src: name.replace("v10", TAG) for src, name in shared.OUTPUTS.items()}
EXTRA = shared.EXTRA + ("underlay", "stage_window", "gui_wait", "owner", "backlog", "used", "stop_pending",
                        "wait_count", "previous_message", "watch", "media_hold", "v17_gui_timeout", "deferred",
                        "lifecycle", "observe_power", "stop_reply")
PINS = {
    "v29.bin": "db205198f0ec88edd23f327f7defe998742ee7abc43621298413892c45a45e0e",
    PACKAGE: "8056da6f4e795a9881925fd0552fb052814ef18e621a759ec620881629466b98",
}
RECORD_HASH = "047fe4b360b1a69c6d72fe02d92610488a2115b32aede7e45c450100f234fb70"

if __name__ == "__main__":
    shared.verify(Path(sys.argv[1]), Path(sys.argv[2]), profile=sys.modules[__name__])
