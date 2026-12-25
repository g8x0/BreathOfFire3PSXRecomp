#!/usr/bin/env python3
"""Checks the randomizer's shuffle for many seeds.   python tools/rando/check.py DISC.cue|DISC.bin [SEEDS]

Reads the shops, levels and abilities from your own disc, builds tools/rando/check.cpp with clang++ and runs it. Nothing of
the disc is kept."""
import re
import shutil
import struct
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from make_code_map import emi_slots  # noqa: E402

PARTS = [(0x801CA28C, 920), (0x801CB8DC, 7 * 99 * 8), (0x801CA70C, 228 * 20)]


def read_disc_file(disc, wanted):
    disc = Path(disc)
    if disc.suffix.lower() == ".cue":
        disc = disc.parent / re.search(r'FILE "([^"]+)"', disc.read_text())[1]
    with disc.open("rb") as image:
        def read(at, size):
            image.seek(at * 2352)
            raw = image.read((size + 2047) // 2048 * 2352)
            return b"".join(raw[i + 24:i + 24 + 2048] for i in range(0, len(raw), 2352))[:size]

        at, size = struct.unpack("<I4xI", read(16, 2048)[158:170])
        for name in wanted.split("/"):
            folder, p = read(at, (size + 2047) // 2048 * 2048), 0
            while p < len(folder):
                length = folder[p]
                if not length:
                    p = (p // 2048 + 1) * 2048
                    continue
                entry = folder[p:p + length]
                if entry[33:33 + entry[32]].decode("latin1").split(";")[0] == name:
                    at, size = struct.unpack("<I4xI", entry[2:14])
                    break
                p += length
            else:
                sys.exit(name + " is not on this disc")
        return read(at, size)


def main(disc, seeds="5000"):
    game = read_disc_file(disc, "BIN/ETC/GAME.EMI")
    at, size, load = emi_slots(game)[0]
    tables = b"".join(game[at + a - load:at + a - load + n] for a, n in PARTS)
    compiler = shutil.which("clang++") or next(iter(Path.home().glob(".local/share/retcomm/toolchains/*/latest/bin/clang++.exe")), None)
    if not compiler:
        sys.exit("clang++ was not found")
    with tempfile.TemporaryDirectory() as folder:
        data, program = Path(folder, "tables.bin"), Path(folder, "check.exe")
        data.write_bytes(tables)
        subprocess.run([str(compiler), "-std=c++20", "-O2", "-static", str(HERE / "check.cpp"), str(HERE.parent.parent / "src/bof3_rando_gen.cpp"),
                        "-o", str(program)], check=True)
        sys.exit(subprocess.run([str(program), str(data), seeds]).returncode)


if __name__ == "__main__":
    main(*sys.argv[1:])
