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
    "v23.bin": "2c92641f3f962d757a6d73b5c782f97fa731d3646b61a1ec0ac66f2fc2c95331",
    PACKAGE: "fe9a6d5effb3fbdcd5688df89431dfcfb953c4ae7b5b90b953b87da6211180c5",
}
RECORD_HASH = "a439b918d3d0ab6be8816d8a1683f8b3ce676fca8bf9b9d5bda3927be8f8c754"

if __name__ == "__main__":
    shared.verify(Path(sys.argv[1]), Path(sys.argv[2]), profile=sys.modules[__name__])
