"""Pinned shutdown and display wake replay application and executable replay record."""
from pathlib import Path
import sys

import verify_v10 as shared

TAG = "v22"
PACKAGE = "5DS-114-v22-static-menu.BIN"
OUTPUTS = {src: name.replace("v10", TAG) for src, name in shared.OUTPUTS.items()}
EXTRA = shared.EXTRA + ("underlay", "stage_window", "gui_wait", "owner", "backlog", "used", "stop_pending",
                        "wait_count", "previous_message", "watch", "media_hold", "v17_gui_timeout")
PINS = {
    "v22.bin": "67926bd50df6813c1a9c9e91436eaeb148bb9fe03f04c7c51ab7f5dee0e4106b",
    PACKAGE: "b2140a5b562633abe36f1dd219195e58bf87d24fba2fc78ed86af790cc52a531",
}
RECORD_HASH = "e975189f9401ce46df312e59784bc1bffcc968c2fbc5d652a27c8e4a9b6de2c4"

if __name__ == "__main__":
    shared.verify(Path(sys.argv[1]), Path(sys.argv[2]), profile=sys.modules[__name__])
