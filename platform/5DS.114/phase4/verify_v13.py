"""Pinned idle shutdown application and executable replay record."""
from pathlib import Path
import sys

import verify_v10 as shared

TAG = "v13"
PACKAGE = "5DS-114-v13-static-menu.BIN"
OUTPUTS = {src: name.replace("v10", TAG) for src, name in shared.OUTPUTS.items()}
EXTRA = shared.EXTRA + ("underlay", "stage_window", "gui_wait", "owner", "backlog", "used", "stop_pending",
                        "wait_count", "previous_message")
PINS = {
    "v13.bin": "4732e5b552310a8e03ea98ed1315ec48e9e05875c2973aaba392da37ea06ab29",
    PACKAGE: "3343a9bf3dac4a756ffbf5b64c29b5126c4a31755fb533a8103a87f99c29c8d7",
}
RECORD_HASH = "5596a8c3fa59d6ae1a1a882e76985a5646bff324be21079aa50ce20452bd8522"

if __name__ == "__main__":
    shared.verify(Path(sys.argv[1]), Path(sys.argv[2]), profile=sys.modules[__name__])
