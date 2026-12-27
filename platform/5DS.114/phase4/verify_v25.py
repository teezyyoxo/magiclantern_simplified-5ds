"""Pinned queued cancellation application and executable replay record."""
from pathlib import Path
import sys

import verify_v10 as shared

TAG = "v25"
PACKAGE = "5DS-114-v25-static-menu.BIN"
OUTPUTS = {src: name.replace("v10", TAG) for src, name in shared.OUTPUTS.items()}
EXTRA = shared.EXTRA + ("underlay", "stage_window", "gui_wait", "owner", "backlog", "used", "stop_pending",
                        "wait_count", "previous_message", "watch", "media_hold", "v17_gui_timeout", "deferred")
PINS = {
    "v25.bin": "33bdff92428ef3c712aae19fc6e862f532e6ddcb5e5c7a6593d164d903e3e1cf",
    PACKAGE: "5ea35309f921415c2a68d3633d402554be7c23b1b235cfde181b028588340804",
}
RECORD_HASH = "fd686a165a14e3d2fdf6a02c073d9beefe68bffbfcdd95202f40351013f49305"

if __name__ == "__main__":
    shared.verify(Path(sys.argv[1]), Path(sys.argv[2]), profile=sys.modules[__name__])
