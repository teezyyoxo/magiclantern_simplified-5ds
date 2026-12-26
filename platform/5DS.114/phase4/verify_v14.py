"""Pinned guarded idle shutdown application and executable replay record."""
from pathlib import Path
import sys

import verify_v10 as shared

TAG = "v14"
PACKAGE = "5DS-114-v14-static-menu.BIN"
OUTPUTS = {src: name.replace("v10", TAG) for src, name in shared.OUTPUTS.items()}
EXTRA = shared.EXTRA + ("underlay", "stage_window", "gui_wait", "owner", "backlog", "used", "stop_pending",
                        "wait_count", "previous_message", "watch")
PINS = {
    "v14.bin": "2f3daaf2726361bca1cdece8e1988ff59cb5ab963b0af063c20feafc17063eb4",
    PACKAGE: "2699eea945b62a4fb2375b8f6756f5efd45827fd8c6cf1a008c1c2d706942f86",
}
RECORD_HASH = "a88da09aefd73aa9c3a73a7e8ff8071e4fa76ab51c88aa151d6c8a06aaf5bfc1"

if __name__ == "__main__":
    shared.verify(Path(sys.argv[1]), Path(sys.argv[2]), profile=sys.modules[__name__])
