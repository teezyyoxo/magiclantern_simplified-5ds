"""Build the first menu guard variant using the shared staged build."""
from pathlib import Path
import sys

import build_v10
import verify_v23

if __name__ == "__main__":
    build_v10.main(Path(sys.argv[1]).absolute(), Path(sys.argv[2]), verify_v23)
