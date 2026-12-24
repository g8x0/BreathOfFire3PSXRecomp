"""clean_kit_paths.py OUT_FOLDER DLL...

Copies the Companion Launcher packages' DLLs without the full path of their builder's .pdb files, which only debuggers read.
"""
from pathlib import Path
import re
import sys


def clean(data):
    return re.sub(rb"[A-Za-z]:[\\/][^\0]{1,400}?[\\/]([^\\/\0]+\.pdb)\0", lambda m: m[1].ljust(len(m[0]), b"\0"), data)


if __name__ == "__main__":
    out = Path(sys.argv[1])
    out.mkdir(parents=True, exist_ok=True)
    for name in sys.argv[2:]:
        (out / Path(name).name).write_bytes(clean(Path(name).read_bytes()))
