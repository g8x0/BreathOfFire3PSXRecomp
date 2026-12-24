#!/usr/bin/env python3
"""Generate and build Breath of Fire III Recomp from your own disc.

    python tools/build.py --disc "path/to/Breath of Fire III (USA).cue"

The disc is only read. The toolkit's own `title.py` is not used: it adds
recomp-ui, and its normal disc preparation copies the whole disc into the
project. Here only the boot program is extracted, into the ignored build/.
"""
import argparse
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
ENGINE = ROOT / "psxrecomp"
BOOT = ROOT / "build" / "disc" / "SLUS_004.22"


def run(*argv):
    argv = [str(a) for a in argv]
    print("+ " + subprocess.list2cmdline(argv), flush=True)
    subprocess.run(argv, cwd=ROOT, check=True)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--disc", type=Path, required=True)
    p.add_argument("--mode", choices=("quick", "release", "debug"), default="release")
    p.add_argument("--jobs", type=int, default=8)
    p.add_argument("--linux", action="store_true", help="the Linux game, made on another system: cmake/linux_x64_toolchain.cmake")
    p.add_argument("--step", choices=("all", "generate", "build"), default="all")
    a = p.parse_args()
    disc = a.disc.resolve(strict=True)
    os.environ["CMAKE_BUILD_PARALLEL_LEVEL"] = str(a.jobs)
    os.environ["PSXRECOMP_AOT_WORKERS"] = str(min(a.jobs, 4))
    cli = ENGINE / "psxrecomp_cli.py"
    common = ("--project-root", ROOT, "--config", ROOT / "game.toml", "--disc", disc)
    if a.step != "build":
        if not BOOT.is_file():
            BOOT.parent.mkdir(parents=True, exist_ok=True)
            run(sys.executable, ENGINE / "tools/new_project_layout/probe_disc.py", disc,
                "--identity-only", "--write-boot-exe", BOOT.parent, "--json-out", BOOT.parent / "probe.json")
        run(sys.executable, cli, "generate", *common, "--no-toolchain-download")
    if a.step != "generate":
        # The debug build is the one tools/robot drives: full speed, with the toolkit's remote control in.
        options = ("-DPSX_RECOMP_UI=OFF", "-DPSX_DEBUG_TOOLS=" + ("ON" if a.mode == "debug" else "OFF"),
                   "-DPSX_BUILD_MODE=" + a.mode, "-DPSX_HOST_OSD=ON",
                   "-DCMAKE_BUILD_TYPE=" + ("Debug" if a.mode == "quick" else "Release"),
                   "-DPSXRECOMP_ROOT=" + ENGINE.as_posix(),
                   "-DPython3_EXECUTABLE=" + Path(sys.executable).as_posix())
        if a.linux:
            options += ("-DCMAKE_TOOLCHAIN_FILE=" + (ROOT / "cmake/linux_x64_toolchain.cmake").as_posix(),
                        *(f"-D{name}={os.environ[name]}" for name in ("PKG_CONFIG_EXECUTABLE", "WAYLAND_SCANNER") if name in os.environ))
        run(sys.executable, cli, "rebuild", *common, "--build-dir", ROOT / "build" / (a.mode + "-linux" * a.linux), "--no-pgo",
            "--no-toolchain-download", *("--cmake-extra=" + o for o in options))


if __name__ == "__main__":
    main()
