"""Pinned startup service replay application and executable replay record."""
from pathlib import Path
import sys

import verify_v10 as shared

TAG = "v19"
PACKAGE = "5DS-114-v19-static-menu.BIN"
OUTPUTS = {src: name.replace("v10", TAG) for src, name in shared.OUTPUTS.items()}
EXTRA = shared.EXTRA + ("underlay", "stage_window", "gui_wait", "owner", "backlog", "used", "stop_pending",
                        "wait_count", "previous_message", "watch", "media_hold", "v17_gui_timeout")
PINS = {
    "v19.bin": "371dd8a7a88dc9a61612867ab8871a70be10f4b4ac413bffd6b4ee871afe3b41",
    PACKAGE: "c67e743e7484d80d06a369429420fbbaf68382e1538be1c58d5fa4e40a335510",
}
RECORD_HASH = "09a1a9be41211f8c8569e7c15b242e7ae3682c226378d23059667f5b86cd29ea"

if __name__ == "__main__":
    shared.verify(Path(sys.argv[1]), Path(sys.argv[2]), profile=sys.modules[__name__])
