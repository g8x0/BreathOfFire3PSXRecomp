"""The four story items of Archipelago in the running game: the robot plays the story up to the point where the game hands
one over, finds the way shut without it, and goes on once it came.

    python tools/test/ap/story_test.py GAME.exe DISC.cue WORK 1:STATE 2:STATE 3:STATE 4:STATE [--early] [--port 38290]

1 Passport, 2 Guild Letter, 3 New Passport, 4 Sea Charts; the state is one from a little before that point, made by the
robot (tools/robot). With --early the item is sent first and has to wait for its point in the story. goal:STATE plays the
end of the story, from the hall before the station's garden or later: only the last fight may count as the goal."""
from __future__ import annotations

import argparse
import json
import os
import re
import time
from pathlib import Path

import ap_test as T
from ap_test import BLOCK, KEY, Game, Room, check
from explore import Explorer
from minigames import afloat

ITEM = {1: 4, 2: 5, 3: 4, 4: 10}
NAME = {1: "Passport", 2: "Guild Letter", 3: "New Passport", 4: "Sea Charts"}
BEHIND = {1: (60, 87, 57), 2: (102, 103), 3: (60, 87, 82), 4: (104, 105, 101)}      # maps on the other side
NEXT = {1: "6.60", 2: "e35", 3: "9.36", 4: "11.14"}                                 # the step of the story that needs it
AREA, FLAGS = 0x80143F00, 0x801448D8 + 0x5B0


def play(g: Game, guide: list, seconds: float, done) -> bool:
    robot = Explorer(g, "ap", guide=guide, log=lambda *_: None)
    turn, been = robot.turn, []

    def watched():
        out = turn()
        been.append(g.u16(AREA))
        g.step(30)
        return out
    robot.turn = watched
    end = time.time() + seconds
    while time.time() < end and not done():
        try:
            robot.play(time.time() - robot.start + min(20.0, end - time.time()), done=lambda _g: done())     # its clock runs from the start
        except T.Stuck as error:
            print("    stuck:", str(error)[:100])
            break
    g.been = been
    return done()


def one(n: int, state: str, early: bool) -> None:
    guide = json.loads((Path(T.__file__).parents[2] / "robot/story.json").read_text(encoding="utf-8"))["guide"]
    rest = guide[next(i for i, step in enumerate(guide) if step.get("flag") == NEXT[n]):]
    print(f"{NAME[n]}, from {state}{', sent early' if early else ''}", flush=True)
    room = Room("--place", f"{KEY | n}=3")              # a Healing Herb lies there; the test itself sends the item
    with Game(state=state) as g:
        g.cheat = True
        g.said("connected as Ryu")
        had = g.vital().count(ITEM[n])
        if early:
            room.order(f"send {0x600 + n}")
            check("it waits, and says for what", g.said("It waits until") and g.vital().count(ITEM[n]) == had, g.vital())
        reached = lambda: g.u8(BLOCK + 7) >> (n - 1) & 1  # noqa: E731
        check("the story comes to its point", play(g, guide, 1000, reached), (g.state()["area"], g.state()["scenario"]))
        if early:
            check("now it is in the bag", g.soon(lambda: ITEM[n] in g.vital(), 30) and g.said(f"The {NAME[n]} is in your bag now"), g.vital())
        else:
            check("the game itself gives nothing", ITEM[n] not in g.vital(), g.vital())
            check("the place is told", g.soon(lambda: room.has(f"Ryu check {KEY | n} "), 30))
            play(g, rest, 60, lambda: g.u16(AREA) in BEHIND[n])
            check("the way is shut", not set(BEHIND[n]) & set([*g.been, g.u16(AREA)]), g.been)
            end = time.time() + 30
            moves = lambda: g.state()["free"] or afloat(g)  # noqa: E731
            while not moves() and time.time() < end:      # a message may be on the screen: it has to go when the player confirms
                g.tap("CROSS", 4, 30)
            check("and the player can walk about, or steer the ship", moves(), g.state())
            room.order(f"send {0x600 + n}")
            check("it comes", g.soon(lambda: ITEM[n] in g.vital(), 30), g.vital())
        check("one, and no old passport beside a new one", g.vital().count(ITEM[n]) == 1 and not (n == 3 and 14 in g.vital()), g.vital())
        # The New Passport's guards are behind when their part of the story is done: the road goes on only with Garr in the party.
        flags = 0x8014686C
        passed = (lambda: bool(g.u8(g.u32(flags) + 0x24 // 8) >> 0x24 % 8 & 1)) if n == 3 else (lambda: g.u16(AREA) in BEHIND[n])
        check("the way is open", play(g, rest, 300, passed), g.been[-6:])
        check("nothing went wrong meanwhile", not re.search("dispatch miss", g.text(), re.I))
    room.stop()


def goal(state: str) -> None:
    guide = json.loads((Path(T.__file__).parents[2] / "robot/story.json").read_text(encoding="utf-8"))["guide"]
    print(f"The goal, from {state}", flush=True)
    room = Room()
    with Game(state=state) as g:
        g.cheat = True
        done = lambda flag: g.u8(FLAGS + 8 * int(flag.split(".")[0]) + int(flag.split(".")[1]) // 8) >> int(flag.split(".")[1]) % 8 & 1  # noqa: E731
        rest = guide[next(i for i, step in enumerate(guide) if step.get("do") == "shells"):]
        while "flag" not in rest[0] or done(rest[0]["flag"]):
            rest = rest[1:]
        party = list(g.read(0x80144F5A, 3))
        if rest[0].get("flag") == "20.121" and not {4, 5} <= set(party):                        # Rei and Momo have to open the way
            g.party(party[0], 5, 4)
        g.said("connected as Ryu")
        check("the story comes to the last fight", play(g, rest, 1500, lambda: done("15.16")), g.been[-6:])
        check("no goal before it", not room.has("status 30"))
        while "flag" not in rest[0] or done(rest[0]["flag"]):
            rest = rest[1:]
        check("the ending is reached", play(g, rest, 600, lambda: g.u16(AREA) == 199), g.been[-6:])
        check("the goal is told", g.soon(lambda: room.has("status 30")) and g.said("Your goal is complete"))
    room.stop()


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    for name in ("exe", "disc", "work"):
        ap.add_argument(name)
    ap.add_argument("items", nargs="+")
    ap.add_argument("--early", action="store_true")
    ap.add_argument("--port", type=int, default=38290)
    T.A = a = ap.parse_args()
    a.exe, a.disc, a.work = (str(Path(p).resolve()) for p in (a.exe, a.disc, a.work))
    a.state = a.fight = ""
    os.environ["PSX_X_STATE_ALLOW_PROFILE_MISMATCH"] = "1"
    with T.settings():
        for item in a.items:
            n, _, state = item.partition(":")
            try:
                goal(state) if n == "goal" else one(int(n), state, a.early)
            except Exception as error:  # noqa: BLE001
                check(f"item {n} runs to its end", False, repr(error))
            for p in T.STARTED:
                p.kill()
    print("FAILED: " + ", ".join(T.FAILED) if T.FAILED else "all passed")
    raise SystemExit(bool(T.FAILED))


if __name__ == "__main__":
    main()
