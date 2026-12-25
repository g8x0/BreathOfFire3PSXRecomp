#!/usr/bin/env python3
"""The keys for marking bugs (src/bof3_playtest.cpp): nothing without diagnostics/on.txt, complete with it. Hidden and silent.

usage: check_playtest.py --exe DEBUG_EXE --disc CUE --work DIR

Two copies start and the same keys are pressed in both: B, N, comma, and B again over the settings menu. The work folder
gets save states and pictures, which are game data: keep it outside the repo.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
import os
import re
from pathlib import Path
import shutil
import struct
import sys
import threading
import time

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "robot"))
import bof3  # noqa: E402

bad = False
PRESSING = threading.Lock()


def say(ok, what):
    global bad
    bad |= not ok
    print(("PASS " if ok else "FAIL ") + what)


def copy_of_the_game(exe, to, on):
    """The build's own files, without its settings or saves."""
    to.mkdir(parents=True)
    for name in (exe.name, exe.stem + ".execution.json", "SDL3.dll", "game.toml"):
        shutil.copy2(exe.parent / name, to / name)
    shutil.copytree(exe.parent / "bios", to / "bios")
    if on:
        (to / "diagnostics").mkdir()
        (to / "diagnostics/on.txt").write_text("on\n")
    return to / exe.name


def play(a, name, on):
    folder = a.work / name
    exe = copy_of_the_game(a.exe, folder / "game", on)
    keys = folder / "keys.txt"

    def press(which):
        (folder / "next.txt").write_text(which)
        os.replace(folder / "next.txt", keys)
        end = time.monotonic() + 10
        while keys.exists() and time.monotonic() < end:
            time.sleep(0.05)
        time.sleep(0.5)
        return not keys.exists()

    with PRESSING:                             # the game takes these from the environment it is started in
        os.environ.update(BOF3_MENU_KEYS=str(keys), BOF3_DIAG_NOTE="the well is odd")
        g = bof3.Game(exe, a.disc, folder / "work")
    with g:
        g.step(2600)
        g.cmd("turbo", enabled=0)
        g.cmd("continue")
        time.sleep(4)                          # the clip: 3 seconds
        taken = [press(k) for k in ("B", "N", ",", "Escape", "B", "Escape")]
        time.sleep(1)
        g.cmd("pause")
        back = {}
        for state in sorted((exe.parent / "diagnostics").glob("mark-*.pst")):
            (g.work / "states").mkdir(exist_ok=True)
            shutil.copy2(state, g.work / "states" / state.name)
            g.load(state.stem)
            back[state.stem] = g.u32(0x801856C4)
    return exe.parent, all(taken), back


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    for o in ("exe", "disc", "work"):
        ap.add_argument("--" + o, type=Path, required=True)
    a = ap.parse_args()
    a.exe, a.disc, a.work = a.exe.resolve(), a.disc.resolve(), a.work.resolve() / "check-playtest"
    shutil.rmtree(a.work, ignore_errors=True)
    with ThreadPoolExecutor(2) as pool:
        (off, off_taken, _), (on, on_taken, back) = pool.map(lambda j: play(a, *j), (("off", False), ("on", True)))
    say(off_taken and on_taken, "both copies took the keys")
    say(not (off / "diagnostics").exists() and not list(off.parent.rglob("mark-*")), "without on.txt: no folder, no file")
    d = on / "diagnostics"
    marks = sorted(p for p in d.glob("mark-*.pst") if "before" not in p.name)
    log = "".join(p.read_text(errors="replace") for p in d.glob("session-*.txt"))
    say(len(marks) == 2 and all(m.stat().st_size > 200000 for m in marks), f"{len(marks)} marks with their save states")
    say(all((d / (m.stem + "-before.pst")).exists() for m in marks), "each with a state from before")
    at = {m[2]: int(m[1]) for m in re.finditer(r"^(\d+) MARK .* (mark-\d+) #", log, re.M)}
    say(bool(at) and all(0 <= back.get(k, 0) - at[k] < 20 for k in at), "a mark's state loads and is the moment of the mark")
    say(bool(at) and all(0 < at[k] - back.get(k + "-before", 0) < 3700 for k in at), "the state from before loads too, and is from up to a minute earlier")
    say("#1\n" in log and "#2 over menu page" in log and " MAP " in log and "# version " in log, "the session file: version, map, both marks, the second over the menu")
    for m in marks:
        raw = m.with_suffix(".png").read_bytes() if m.with_suffix(".png").exists() else bytes(24)
        clip = [p.stat().st_size for p in sorted((d / (m.stem + "-motion")).glob("f*.png"))]
        say(raw[:4] == b"\x89PNG" and len(clip) == 90 and min(clip) > 200, f"{m.stem}: picture {struct.unpack('>II', raw[16:24])}, {len(clip)} pictures before it, {sum(clip) >> 10} KB")
    text = "".join(p.read_text(errors="replace") for p in d.glob("mark-*-prompt.md"))
    say("the well is odd" in text and bool(marks) and marks[0].name in text, "the text to copy has the note and the files")
    say(any(p.stat().st_size > 60 for p in d.glob("buttons-*.txt")), "the buttons are written down")
    print("FAIL playtest" if bad else "PASS playtest")
    sys.exit(bad)


if __name__ == "__main__":
    main()
