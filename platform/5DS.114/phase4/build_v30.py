"""Build the registration-time callback ownership variant using the shared staged build."""
from pathlib import Path
import sys

import build_v10
import verify_v30

if __name__ == "__main__":
    build_v10.main(Path(sys.argv[1]).absolute(), Path(sys.argv[2]), verify_v30)
