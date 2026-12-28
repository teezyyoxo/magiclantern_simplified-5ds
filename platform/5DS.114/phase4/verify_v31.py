"""Pinned GUI record ownership application and executable replay record."""
from pathlib import Path
import sys

import verify_v10 as shared

TAG = "v31"
PACKAGE = "5DS-114-v31-static-menu.BIN"
OUTPUTS = {src: name.replace("v10", TAG) for src, name in shared.OUTPUTS.items()}
EXTRA = shared.EXTRA + ("underlay", "stage_window", "gui_wait", "owner", "backlog", "used", "stop_pending",
                        "wait_count", "previous_message", "watch", "media_hold", "v17_gui_timeout", "deferred",
                        "lifecycle", "observe_power", "stop_reply", "stage_one", "register_power",
                        "publish_power", "machine", "actions", "v30_ml_pre_init", "stop_records")
PINS = {
    "v31.bin": "76c19506810db3024c896fdd975197129a5e0618e73d816d9098d37a34751166",
    PACKAGE: "115f5dcce0eca6e9d5b0e929aeff614579c05085d92b32e285772aee91f363f8",
}
RECORD_HASH = "c1ac90df66a71a170756878fccd2d79478d5c0c5dd1c722d718ff131211c33ff"

if __name__ == "__main__":
    shared.verify(Path(sys.argv[1]), Path(sys.argv[2]), profile=sys.modules[__name__])
