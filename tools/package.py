#!/usr/bin/env python3
"""Make the player zip from a finished release build: dist/breathoffire3-<VERSION>-windows-x64.zip (+ .sha256).

    python tools/build.py --disc <your .cue> --mode release
    python tools/package.py

Only the files named here go in: the game, the launcher, the free OpenBIOS, licences. Nothing from a disc, no saves
and nobody's settings; `check` refuses the folder if something does not belong. Needs the .NET 8 SDK.
"""
import hashlib
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import zipfile

import make_recomplauncher

ROOT = Path(__file__).resolve().parents[1]
BUILD = ROOT / "build" / "release"
ENGINE = ROOT / "psxrecomp"
EXE = "BreathOfFire3PSXRecomp.exe"
LAUNCHER = "Breath of Fire III Companion"

GAME = [EXE, "BreathOfFire3PSXRecomp.execution.json", "SDL3.dll", "game.toml", "assets/psxrecomp.png",
        "bios/openbios.bin", "bios/OpenBIOS.LICENSE"]
PLAYERS = {"settings.toml", "bof3.ini", "input.ini", "keybinds.ini"}      # an update must not replace these
DISC = {".cue", ".bin", ".chd", ".iso", ".img", ".mcd", ".mcr", ".srm", ".sav", ".pst", ".ppf", ".xdelta", ".ips",
        ".bps", ".emi", ".str", ".xa", ".c", ".pdb", ".log", ".psxrpl"}


def licences(to):
    to.mkdir()
    for f in (ENGINE / "runtime/licenses").iterdir():
        shutil.copy2(f, to / f.name)
    shutil.copy2(ENGINE / "LICENSE", to / "psxrecomp-LICENSE.txt")
    shutil.copy2(ROOT / "third_party/audio/LICENSE-dr_libs", to / "dr_libs-LICENSE.txt")
    shutil.copy2(ROOT / "third_party/rcheevos/LICENSE", to / "rcheevos-LICENSE.txt")
    shutil.copy2(ENGINE / "THIRD_PARTY_ATTRIBUTION.md", to / "psxrecomp-THIRD_PARTY_ATTRIBUTION.md")
    for core in sorted((BUILD / "shared-cores").iterdir()):
        source = shared_core(core)
        for f in sorted([*source.glob("LICENSE*"), *source.glob("LICENSES/*"), *source.glob("third_party/*/LICENSE*")]):
            if f.is_file():
                name = f"{core.name}-{f.parent.name + '-' if 'third_party' in f.parts else ''}{f.name}"
                shutil.copy2(f, to / (name if name.endswith((".txt", ".md")) else name + ".txt"))
    tools = Path(cache("CMAKE_C_COMPILER")).parents[1]
    shutil.copy2(tools / "deps/share/licenses/SDL3/LICENSE.txt", to / "SDL3-LICENSE.txt")
    shutil.copy2(tools / "LICENSE.TXT", to / "llvm-mingw-LICENSE.txt")
    shutil.copy2(launcher_library() / "LICENSE", to / "CompanionLauncher-LICENSE.txt")


def cache(key):
    return re.search(rf"^{key}:[A-Z]+=(.*)$", (BUILD / "CMakeCache.txt").read_text(), re.M)[1]


def shared_core(core):
    """The source folder of a shared core of the toolkit."""
    found = [p for p in ENGINE.glob(f"**/{core.name}") if (p / "LICENSE").is_file()]
    if not found:
        sys.exit(f"no source folder with a LICENSE for {core.name}")
    return found[0]


def launcher_library():
    """Where the launcher's packages come from (launcher/nuget.config)."""
    folder = re.search(r'value="([^"]*CompanionLauncher[^"]*)"', (ROOT / "launcher/nuget.config").read_text())[1]
    return (ROOT / "launcher" / folder).resolve().parent


def clean_paths(folder):
    """The launcher library names its builder's .pdb files by full path. Only debuggers read that name."""
    for dll in folder.glob("Companion.*.dll"):
        data = dll.read_bytes()
        dll.write_bytes(re.sub(rb"[A-Za-z]:[\\/][^\0]{1,400}?[\\/]([^\\/\0]+\.pdb)\0",
                               lambda m: m[1].ljust(len(m[0]), b"\0"), data))


def check(folder):
    bad = []
    names = {os.environ.get("USERNAME", ""), Path.home().name} - {""}
    home = [re.compile(rb"[\\/]Users[\\/]" + re.escape(n.encode()), re.I) for n in names]
    wide = [("\\" + n + "\\").encode("utf-16-le").lower() for n in names]
    for f in folder.rglob("*"):
        if f.is_dir():
            continue
        rel = f.relative_to(folder).as_posix()
        if (f.suffix.lower() in DISC and rel != "bios/openbios.bin") or f.name in PLAYERS or "saves/" in rel:
            bad.append(f"{rel}: does not belong in a release")
        data = f.read_bytes()
        if any(p.search(data) for p in home) or any(w in data.lower() for w in wide):
            bad.append(f"{rel}: has a path of this PC in it")
        if re.search(rb"gh[pousr]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{30,}", data):
            bad.append(f"{rel}: has a login token in it")
        if b"dear imgui" in data.lower():        # the toolkit's own launcher; this project never ships it
            bad.append(f"{rel}: has recomp-ui in it")
    for need in (*GAME, LAUNCHER + ".exe", "recomplauncher.json", "README.md", "LICENSE", "licenses/psxrecomp-LICENSE.txt"):
        if not (folder / need).is_file():
            bad.append(f"{need}: missing")
    if bad:
        sys.exit("not a release:\n  " + "\n  ".join(bad))


def main():
    version = (ROOT / "VERSION").read_text().strip()
    built = (BUILD / "psx_game_version.txt").read_text().strip()
    if version not in built:
        sys.exit(f"the game in build/release is version {built}, VERSION says {version}: build it again")
    name = f"breathoffire3-{version}-windows-x64"
    stage, archive = ROOT / "dist" / name, ROOT / "dist" / (name + ".zip")
    shutil.rmtree(stage, ignore_errors=True)
    stage.mkdir(parents=True)
    for f in GAME:
        (stage / f).parent.mkdir(exist_ok=True)
        shutil.copy2(BUILD / f, stage / f)
    subprocess.run(["dotnet", "publish", "launcher/Game.Companion.csproj", "-c", "Release", "-o", str(stage),
                    "--nologo", "-v", "quiet", "-m:4"], cwd=ROOT, check=True)
    for f in stage.glob("*.pdb"):
        f.unlink()
    clean_paths(stage)
    shutil.copytree(ROOT / "docs", stage / "docs")
    for f in ("README.md", "LICENSE"):
        shutil.copy2(ROOT / f, stage / f)
    make_recomplauncher.main(stage / "recomplauncher.json")
    licences(stage / "licenses")
    check(stage)
    archive.unlink(missing_ok=True)
    with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for f in sorted(stage.rglob("*")):
            if f.is_file():
                z.write(f, f"{name}/{f.relative_to(stage).as_posix()}")
    digest = hashlib.sha256(archive.read_bytes()).hexdigest()
    (ROOT / "dist" / (name + ".zip.sha256")).write_text(f"{digest}  {archive.name}\n")
    print(f"{archive} {archive.stat().st_size / 1e6:.1f} MB\n{digest}")


if __name__ == "__main__":
    main()
