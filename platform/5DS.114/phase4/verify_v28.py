"""Pinned shutdown ordering application and executable replay record."""
from pathlib import Path
import sys

import verify_v10 as shared

TAG = "v28"
PACKAGE = "5DS-114-v28-static-menu.BIN"
OUTPUTS = {src: name.replace("v10", TAG) for src, name in shared.OUTPUTS.items()}
EXTRA = shared.EXTRA + ("underlay", "stage_window", "gui_wait", "owner", "backlog", "used", "stop_pending",
                        "wait_count", "previous_message", "watch", "media_hold", "v17_gui_timeout", "deferred")
PINS = {
    "v28.bin": "2403fe18a3c96fdddfd7f487a46e907ae5aa962ad48e1a28f1d935a22ec4353a",
    PACKAGE: "d719d4ec3a6d0fcc76c1692e1acbf63fc171eacca61b787525d5a5e2f089071c",
}
RECORD_HASH = "bbf0d8883ce90e464db7b9cd9a4dc3dfce7fe937f7611fb3c845de8d3f200ba7"

if __name__ == "__main__":
    shared.verify(Path(sys.argv[1]), Path(sys.argv[2]), profile=sys.modules[__name__])
