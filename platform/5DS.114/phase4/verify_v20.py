"""Pinned power event replay application and executable replay record."""
from pathlib import Path
import sys

import verify_v10 as shared

TAG = "v20"
PACKAGE = "5DS-114-v20-static-menu.BIN"
OUTPUTS = {src: name.replace("v10", TAG) for src, name in shared.OUTPUTS.items()}
EXTRA = shared.EXTRA + ("underlay", "stage_window", "gui_wait", "owner", "backlog", "used", "stop_pending",
                        "wait_count", "previous_message", "watch", "media_hold", "v17_gui_timeout")
PINS = {
    "v20.bin": "0b377161ce70de4576e899a2d72eefff191331a716a853534eedcde45a4dc272",
    PACKAGE: "3d4b226d4477e8f1d8bed758a75b8f2a40271f54ecd651c77ad620797d818e3d",
}
RECORD_HASH = "b15edfe2103dd96cf367b6479b403401c0821864ea87624607738c35885e3edd"

if __name__ == "__main__":
    shared.verify(Path(sys.argv[1]), Path(sys.argv[2]), profile=sys.modules[__name__])
