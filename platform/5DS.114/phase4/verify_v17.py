"""Pinned deferred media application and executable replay record."""
from pathlib import Path
import sys

import verify_v10 as shared

TAG = "v17"
PACKAGE = "5DS-114-v17-static-menu.BIN"
OUTPUTS = {src: name.replace("v10", TAG) for src, name in shared.OUTPUTS.items()}
EXTRA = shared.EXTRA + ("underlay", "stage_window", "gui_wait", "owner", "backlog", "used", "stop_pending",
                        "wait_count", "previous_message", "watch", "media_hold", "v17_gui_timeout")
PINS = {
    "v17.bin": "c869c62f447b814162f8ce26869e189dedb47ccd3724cccba73df557641b002e",
    PACKAGE: "10c4349acf9a2af9433e15ae63087e5f4889a6875f189090134b20779082442a",
}
RECORD_HASH = "f93e0cc96bb4319357473b06f80edfe84170888ebd7d6aebe75744d778954968"

if __name__ == "__main__":
    shared.verify(Path(sys.argv[1]), Path(sys.argv[2]), profile=sys.modules[__name__])
