"""Report the limits of the reviewed QEMU EOS tree without running a ROM."""
from pathlib import Path
import re
import subprocess
import sys

REVISION = "4b667a1d3c08ab7a55835d15ddbd884fa754946d"


def audit(root):
    def git(*args):
        return subprocess.check_output(["git", "-C", str(root), *args]).decode()

    def require(test, field):
        if not test:
            raise ValueError("review QEMU evidence for " + field)

    sha = git("rev-parse", "HEAD").strip()
    require(sha == REVISION, "revision " + sha)
    sources = ("hw/eos", "magiclantern/cam_config")
    files = git("ls-tree", "-r", "--name-only", sha, "--", *sources)
    matches = subprocess.run(["git", "-C", str(root), "grep", "-i", "-l",
                              "5ds", sha, "--", *sources], stdout=subprocess.PIPE)
    require(matches.returncode == 1 and "5ds" not in files.lower(), "5DS references")
    eos = git("show", sha + ":hw/eos/eos.c")
    models = git("show", sha + ":hw/eos/model_list.c")
    d6 = models.split("defaults for DIGIC 6 cameras", 1)[1].split("defaults for DIGIC 7 cameras")[0]
    require(re.findall(r"\.max_cpus\s*=\s*(\d+)", d6) == ["1"], "DIGIC 6 CPU count")
    for model in ("7D2", "7D2S"):
        name = "MODEL_NAME_" + model + ","
        require("DEFINE_MACHINE(" + name in eos and name in d6, model + " registration")
    require("eos_state->model->max_cpus > 1" in eos, "CPU creation")
    require(re.search(r'case 0xD0034020:\s*msg = "7D2 comm";\s*ret = rand\(\);', eos),
            "non-deterministic status read")
    require(not re.search(r"case\s+0x(?:d0034014|d20c0084)\b", eos, re.I),
            "explicit transmit or D20C0084 cases")
    print("LIMIT: no 5DS profile found, separate 7D2 variants, single CPU default, random status")


if __name__ == "__main__":
    audit(Path(sys.argv[1]))
