"""Pinned power request queue replay application and executable replay record."""
from pathlib import Path
import sys

import verify_v10 as shared

TAG = "v21"
PACKAGE = "5DS-114-v21-static-menu.BIN"
OUTPUTS = {src: name.replace("v10", TAG) for src, name in shared.OUTPUTS.items()}
EXTRA = shared.EXTRA + ("underlay", "stage_window", "gui_wait", "owner", "backlog", "used", "stop_pending",
                        "wait_count", "previous_message", "watch", "media_hold", "v17_gui_timeout")
PINS = {
    "v21.bin": "6b8e07baf7f66e75e0b7a6955c07a0c48ff5527e338dc0fab7aedc50df2b1864",
    PACKAGE: "a9ddb0c5122f58b29ca3e460bb26516f1b23cfede92232e106859c4a14e170ce",
}
RECORD_HASH = "f589045adc8fef1760249ce059436b7109ff1135f38275717c17b1558d210117"

if __name__ == "__main__":
    shared.verify(Path(sys.argv[1]), Path(sys.argv[2]), profile=sys.modules[__name__])
