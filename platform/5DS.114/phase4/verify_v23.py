"""Pinned first menu guard application and executable replay record."""
from pathlib import Path
import sys

import verify_v10 as shared

TAG = "v23"
PACKAGE = "5DS-114-v23-static-menu.BIN"
OUTPUTS = {src: name.replace("v10", TAG) for src, name in shared.OUTPUTS.items()}
EXTRA = shared.EXTRA + ("underlay", "stage_window", "gui_wait", "owner", "backlog", "used", "stop_pending",
                        "wait_count", "previous_message", "watch", "media_hold", "v17_gui_timeout", "deferred")
PINS = {
    "v23.bin": "6b65841e0bc537e0d9d44b93758b10f937664adbf26322f375828ac53709e4f1",
    PACKAGE: "a7a2ba2a0e1fcc807a7dac474e06fb13ec51b87761a62bcbd8df85f9409bc414",
}
RECORD_HASH = "bf44fde845353b772428565d1478c6509f9df8f62279380f7909aec587e994d9"

if __name__ == "__main__":
    shared.verify(Path(sys.argv[1]), Path(sys.argv[2]), profile=sys.modules[__name__])
