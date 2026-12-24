"""The whole game, a little of everywhere: from every saved step of the story, talk to everyone in the area and go through
every way out, and look for a crash, a hang, or a place where the player never gets control back.

  python tools/robot/sweep.py GAME.exe DISC.cue WORK [--every N] [--again]

WORK/states holds the states the story robot left (st-000.pst ...). What was done goes to WORK/sweep.jsonl, one line per
thing tried, and a second start goes on after the last one. The options of the game are those of the bof3.ini beside
GAME.exe: run it once with everything off and once with everything on.
"""
import argparse
import json
import sys
import time
from pathlib import Path

from bof3 import Game, Stuck


class TooFar(Exception):
    """Not reached in time: people walk about, and some doors are shut at this point of the story."""


class Timed(Game):
    until_frame = None

    def step(self, frames=1, *buttons):
        if self.until_frame and self.frame > self.until_frame:
            self.until_frame = None
            raise TooFar
        return super().step(frames, *buttons)


def trouble(g):
    """What can be seen from outside when something went wrong, or None."""
    if g.process.poll() is not None:
        return f"the game closed with code {g.process.returncode}"
    before = g.cmd("frame")["frame"]
    g.step(3)
    return None if g.cmd("frame")["frame"] > before else "the game stands still"


def tries(g):
    """What there is to do here: people one can talk to, and the ways out."""
    seen = {}
    for p in g.people():                     # one of each kind of talk is enough: crowds share theirs
        if p["slot"] < 30 and p["talk"]:
            seen.setdefault((p["talk"], p["script"]), p["slot"])
    out = [("talk", slot) for slot in seen.values()]
    ways = {}
    for row in g.exits():
        ways.setdefault(row["to"], row)
    return out + [("leave", row) for row in ways.values()]


def main():
    args = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    args.add_argument("game"); args.add_argument("disc"); args.add_argument("work")
    args.add_argument("--every", type=int, default=1, help="only every Nth state")
    args.add_argument("--again", action="store_true", help="forget what was done before")
    a = args.parse_args()
    work = Path(a.work)
    report = work / "sweep.jsonl"
    if a.again:
        report.unlink(missing_ok=True)
    done = {json.loads(line)["state"] for line in report.read_text().splitlines()} if report.exists() else set()
    states = [p.stem for p in sorted((work / "states").glob("st-*.pst"))][::a.every]
    game, start = None, time.time()

    def fresh(state):
        nonlocal game
        if game and game.process.poll() is None:
            try:
                game.load(state)
                return
            except (Stuck, OSError):
                pass
        if game:
            game.close()
        game = Timed(a.game, a.disc, a.work, state)
        game.cheat = True

    try:
        for state in states:
            if state in done:
                continue
            fresh(state)
            game.step(10)
            game.play_on(1500)
            s = game.state()
            found = tries(game) if s["free"] else []
            lines, words = [dict(state=state, area=s["area"], story=s["scenario"], what="arrive", ok=s["free"])], ""
            for kind, what in found:
                begin = time.time()
                line = dict(state=state, area=s["area"], story=s["scenario"], what=kind,
                            to=what if kind == "talk" else what["to"])
                try:
                    fresh(state)
                    game.step(10)
                    game.play_on(1500)
                    game.until_frame = game.frame + 2500
                    try:
                        line["did"] = bool(game.talk(what) if kind == "talk" else game.leave(what))
                    except TooFar:
                        line["did"] = False
                    game.until_frame = None
                    if not line["did"]:
                        line["ok"] = True
                        lines.append(line)
                        continue
                    line["ok"] = game.play_on(5000)
                    if not line["ok"]:                   # a long scene goes on; what is stuck looks the same for a while
                        looks = set()
                        for _ in range(5):
                            looks.add(repr([game.state()["message"], game.state()["mode"], [(p["x"], p["y"], p["z"]) for p in game.people()]]))
                            if game.play_on(400):
                                line["ok"] = True
                                break
                        if len(looks) > 1:
                            line.update(ok=True, long=True)
                    now = game.state()
                    line["then"] = [now["area"], now["mode"]]
                    bad = trouble(game)
                    if bad:
                        line.update(ok=False, bad=bad)
                except (Stuck, OSError) as error:
                    line.update(ok=False, bad=str(error)[:200])
                if not line["ok"]:
                    name = f"sweep-{state}-{kind}-{line['to']}"
                    try:
                        game.shot(name)
                    except (Stuck, OSError):
                        pass
                    print("   ", json.dumps(line), flush=True)
                line["s"] = round(time.time() - begin, 1)
                lines.append(line)
            with report.open("a") as f:
                f.writelines(json.dumps(line) + "\n" for line in lines)
            did = sum(line.get("did", False) for line in lines)
            print(f"[{time.time() - start:5.0f}s] {state} story {s['scenario']} area {s['area']}: {did} of {len(found)} done", flush=True)
    finally:
        if game:
            game.close()
    rows = [json.loads(line) for line in report.read_text().splitlines()]
    print(len(rows), "tries,", sum(not r["ok"] for r in rows), "to look at")
    return 0


if __name__ == "__main__":
    sys.exit(main())
