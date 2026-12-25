"""The Archipelago client in the running game, against tools/test/ap/room.py on 127.0.0.1.

    python tools/test/ap/ap_test.py GAME.exe DISC.cue WORK STATE [scenario ...] [--fight STATE] [--port 38290]

The build needs the debug server (docs/BUILDING.md). WORK is a folder of the robot's (tools/robot) with states/STATE.pst in
it: anywhere the player can walk, with room in the bag. Hidden and silent, one game at a time. Every scenario is a new room;
all run when none is named. bof3.ini beside the game is replaced for the test and put back."""
from __future__ import annotations

import argparse
import base64
import contextlib
import ctypes
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.dont_write_bytecode = True
sys.path[:0] = [str(HERE.parents[1] / "robot")]
from bof3 import ENEMIES, GAME, MEMBER, SAVE, WAYS, Stuck, Game as Robot  # noqa: E402
from reach import places  # noqa: E402

CHEST, HIDDEN, GENE, KEY = 0x1000, 0x2000, 0x3000, 0x4000
BLOCK, CHESTS, SPOTS, VITAL, GENES, ZENNY, BAG = SAVE + 0x1040, SAVE + 0x72C, SAVE + 0x6EC, SAVE + 0xB74, SAVE + 0xC70, SAVE + 0x678, SAVE + 0x774
SHOWN, RESULT, MODE = 0x801490D8, 0x80146328, 0x80143B90
A: argparse.Namespace
FAILED: list[str] = []
STARTED: list[subprocess.Popen] = []


def check(what: str, ok: object, detail: object = "") -> None:
    print(f"  {'PASS' if ok else 'FAIL'} {what}{f' ({detail})' if detail != '' and not ok else ''}", flush=True)
    if not ok:
        FAILED.append(what)


class Room:
    def __init__(self, *args: str, port: int = 0) -> None:
        self.dir = Path(A.work) / "ap" / f"room{port}"
        shutil.rmtree(self.dir, ignore_errors=True)
        self.proc = subprocess.Popen([sys.executable, "-B", str(HERE / "room.py"), "--port", str(A.port + port), "--dir", str(self.dir), *args],
                                     creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        STARTED.append(self.proc)
        if not self.wait("listening"):
            raise RuntimeError("the test room did not start")

    def log(self) -> list[str]:
        try:
            return (self.dir / "room.log").read_text(encoding="utf-8").splitlines()
        except OSError:
            return []

    def has(self, text: str) -> bool:
        return any(text in line for line in self.log())

    def wait(self, text: str, n: int = 1, seconds: float = 10) -> bool:
        end = time.monotonic() + seconds
        while time.monotonic() < end:
            if sum(text in line for line in self.log()) >= n:
                return True
            time.sleep(0.05)
        return False

    def order(self, *lines: str) -> None:
        tmp, cmd = self.dir / "room.tmp", self.dir / "room.cmd"
        tmp.write_text("\n".join(lines), encoding="utf-8")
        while cmd.exists():
            time.sleep(0.02)
        tmp.rename(cmd)
        while cmd.exists():
            time.sleep(0.02)
        time.sleep(0.2)

    def stop(self) -> None:
        self.proc.kill()
        self.proc.wait()


def encrypted(text: str) -> str:
    """What the launcher writes: base64 of the text encrypted for this Windows user."""
    class Blob(ctypes.Structure):
        _fields_ = [("n", ctypes.c_uint32), ("p", ctypes.POINTER(ctypes.c_char))]
    a, b = Blob(len(text), ctypes.create_string_buffer(text.encode())), Blob()
    ctypes.windll.crypt32.CryptProtectData(ctypes.byref(a), None, None, None, None, 1, ctypes.byref(b))
    return base64.b64encode(ctypes.string_at(b.p, b.n)).decode()


class Game(Robot):
    words = ""
    lose = False

    def __init__(self, slot: str = "Ryu", deathlink: bool = False, password: str = "", state: str | None = "", port: int = 0, on: bool = True) -> None:
        folder = Path(A.exe).parent
        (folder / "bof3.ini").write_text(f"[archipelago]\nenabled = {str(on).lower()}\nserver = 127.0.0.1:{A.port + port}\nslot = {slot}\n"
                                         f"deathlink = {str(deathlink).lower()}\n", newline="\n")
        key = folder / "archipelago.key"
        key.write_text(encrypted(password) + "\n") if password else key.unlink(missing_ok=True)
        super().__init__(A.exe, A.disc, A.work, None if state is None else state or A.state)
        STARTED.append(self.process)
        if state is not None:
            if state != A.fight:
                self.no_battles()
            self.write(SPOTS, bytes(CHESTS + 14 - SPOTS))        # nothing opened yet

    def text(self) -> str:
        self.log.flush()
        return (self.work / "game.log").read_text(encoding="utf-8", errors="replace")

    def soon(self, test, seconds: float = 12) -> bool:
        """The network needs real time, the game frames."""
        end = time.monotonic() + seconds
        while time.monotonic() < end:
            if test():
                return True
            self.step(10)
            time.sleep(0.02)
        return False

    def said(self, text: str, n: int = 1, seconds: float = 12) -> bool:
        return self.soon(lambda: sum(text in line for line in self.text().splitlines() if line.startswith("[ap]")) >= n, seconds)

    def bag(self, item: int) -> int:
        kind, item = item >> 8, item & 0xFF
        ids, counts = (self.read(BAG + 0x80 * kind + more, 0x80) for more in (0, 0x200))
        return sum(n for i, n in zip(ids, counts) if i == item)

    def taken(self) -> int:
        return self.u16(BLOCK + 4)

    def vital(self) -> list[int]:
        return [i for i in self.read(VITAL, 32) if i]

    def shown(self) -> str:
        return bytes(self.read(SHOWN, 13)).split(b"\0")[0].replace(b"\xff", b" ").replace(b"\x8e", b"'").decode("latin1")

    def open(self, place: int, area: int) -> bool:
        """Opens a chest or looks into a hiding place, standing next to it."""
        hidden, flag = place >= HIDDEN, place & 0xFF
        self.warp(area, 20, 20)
        self.step(20)
        at = [p[2:] for p in places(self) if p[:2] == (int(hidden), flag)]
        bit = lambda: self.u8((SPOTS if hidden else CHESTS) + flag // 8) >> flag % 8 & 1  # noqa: E731
        for x, y in at:
            for dx, dy in ((0, 1), (1, 0), (-1, 0), (0, -1)):
                self.warp(area, max(0, x + dx), max(0, y + dy))
                self.no_battles()
                self.step(20)
                if not self.state()["free"]:
                    continue
                self.step(6, *WAYS[-dx, -dy])
                self.step(4)
                self.tap("CROSS", 4, 30)
                for _ in range(8):
                    if bit():
                        break
                    self.tap("CROSS", 3, 10)
                if not bit():
                    continue
                self.words = self.shown()
                for _ in range(40):
                    self.tap("CROSS", 3, 10)
                    if self.state()["free"]:
                        break
                return True
        return False


def items() -> None:
    """Own item, somebody else's, hiding place, full bag, money, genes, an older state, a lost connection, a hint, the goal."""
    room = Room("--place", f"{CHEST | 1}=0x40F", f"{CHEST | 2}=901@2", f"{CHEST | 3}=0x11C", f"{HIDDEN | 1}=0x319")
    with Game() as g:
        check("connects", room.wait("connect Ryu ok") and g.said("connected as Ryu"))
        purse, start = g.u32(ZENNY), g.taken()
        check("a chest opens", g.open(CHEST | 1, 0))
        check("it names what lies there", g.words == "600 Zenny", g.words)
        check("the place is told", g.soon(lambda: room.has(f"Ryu check {CHEST | 1} item {0x40F} for Ryu")))
        check("the money comes once, from the server", g.soon(lambda: g.taken() == start + 1) and g.u32(ZENNY) == purse + 600, g.u32(ZENNY) - purse)
        had = [g.read(BAG, 0x400)]
        check("another player's item: opens", g.open(CHEST | 2, 0))
        check("a short name", g.words.startswith("Pr") and len(g.words) <= 12, g.words)
        check("told, and said in full", g.said("Sent Progressive Sword Upgrade to Pal") and room.wait(f"Ryu check {CHEST | 2} item 901 for Pal"))
        check("nothing goes into the bag", g.read(BAG, 0x400) == had[0] and g.taken() == start + 1)
        sword, ring = g.bag(0x11C), g.bag(0x319)
        check("a weapon", g.open(CHEST | 3, 0) and g.words == "Bent Sword" and g.soon(lambda: g.bag(0x11C) == sword + 1), g.words)
        check("a hiding place", g.open(HIDDEN | 1, 0) and g.soon(lambda: g.bag(0x319) == ring + 1), g.words)

        herb, genes = g.bag(3), g.u32(GENES)
        g.w32(GENES, genes & ~2)
        room.order("send 3", "send 0x501", "send 0x40A")
        check("three from Pal", g.soon(lambda: g.taken() == start + 6) and g.bag(3) == herb + 1 and g.u32(GENES) & 2 and g.u32(ZENNY) == purse + 1000,
              (g.taken(), g.bag(3), g.u32(ZENNY) - purse))
        check("with the names", g.said("Got Healing Herb from Pal") and g.said("Got the Frost Gene from Pal") and g.said("Got 400 Zenny from Pal"))

        row = g.read(BAG + 0x100, 0x80), g.read(BAG + 0x300, 0x80)
        g.write(BAG + 0x100, b"\1" * 0x80)
        g.write(BAG + 0x300, b"\x63" * 0x80)
        room.order("send 0x202")
        check("a full bag waits", g.said("Your bag is full. Make room for") and g.taken() == start + 6)
        g.step(400)
        check("and says it once", g.text().count("bag is full") == 1)
        g.write(BAG + 0x100, bytes(row[0]))
        g.write(BAG + 0x300, bytes(row[1]))
        check("then it comes", g.soon(lambda: g.taken() == start + 7) and g.bag(0x202))

        g.save("ap-test")
        herb = g.bag(3)
        room.order("send 3", "send 3")
        check("two more", g.soon(lambda: g.taken() == start + 9) and g.bag(3) == herb + 2)
        g.load("ap-test")
        g.no_battles()
        check("an older state gets them again, once", g.taken() == start + 7 and g.soon(lambda: g.taken() == start + 9) and g.bag(3) == herb + 2)

        room.order("drop")
        check("a lost connection is said", g.said("connection lost"))
        check("and comes back", g.said("connected as Ryu", 2, 30))
        room.order("close")
        check("a place found without a server", g.open(HIDDEN | 4, 6) and not room.has(f"check {HIDDEN | 4} "))
        room.order("open")
        check("is told when the server is back", g.soon(lambda: room.has(f"check {HIDDEN | 4} "), 45))
        check("and nobody is told that it was sent", "to Ryu" not in g.text())
        check("and its item comes", g.soon(lambda: g.taken() == start + 10), g.taken())
        room.order(f"hint {CHEST | 9}")
        check("a hint names item and place", g.said("Hint: your Bent Sword is at Nue's cave"))
        check("nothing went wrong meanwhile", "dispatch miss" not in g.text().lower())
    room.stop()


def saves() -> None:
    """What was taken is in the save itself: after a restart only the rest comes. A new game starts from the first item."""
    room = Room()
    with Game() as g:
        g.said("connected as Ryu")
        room.order("send 3", "send 4")
        check("two items before saving", g.soon(lambda: g.taken() == 2))
        herb = g.bag(3), g.bag(4)
        g.w8(0x8014865C, 0xFE)                      # what an inn's bed does: the save screen
        g.w8(0x80148698, 1)
        g.w8(0x80148650, 0)
        g.w8(0x80148699, 0)
        g.w16(MODE, 7)
        check("the game is saved", g.save_game(1))
        room.order("send 0x202")
        check("one after it", g.soon(lambda: g.taken() == 3))
    with Game(state=None) as g:
        g.load_game(1)
        check("the save remembers", g.soon(lambda: g.taken() == 3) and (g.bag(3), g.bag(4)) == herb and g.bag(0x202) == 1, (g.taken(), g.bag(3), g.bag(4), herb))
    with Game(state=None) as g:
        g.new_game()
        check("a new game starts from the first item", g.soon(lambda: g.taken() == 3, 40) and g.bag(3) >= 1 and g.bag(0x202) == 1, g.taken())
    room.stop()


def goal() -> None:
    """Winning the last battle is the goal; winning another one is not."""
    room = Room()
    with Game(state=A.fight or A.state) as g:
        g.cheat = True
        g.said("connected as Ryu")
        if A.fight:
            check("an ordinary battle: it starts", g.random_battle(200) and g.fight())
            check("  it is not the goal", not g.soon(lambda: room.has("status 30"), 4))
        g.warp(198, 20, 20)
        g.battle("myria")
        check("the last battle: it starts", g.until(lambda: g.u16(MODE) == 5, 900), g.u16(MODE))
        g.fight()
        check("  the goal is told", g.soon(lambda: room.has("status 30")))
        check("  and said", g.said("Your goal is complete"))
    room.stop()


def off() -> None:
    """Off, everything is the game's own again."""
    with Game(on=False) as g:
        herb = g.bag(3)
        check("a chest gives its own item", g.open(CHEST | 2, 0) and g.words == "Healing Herb" and g.bag(3) == herb + 1, g.words)
        check("and nothing is written into the save", g.u32(BLOCK) == 0)


def death() -> None:
    """A real loss is sent; one from outside ends the battle, now or in the next one."""
    room = Room("--death-link")
    with Game(state=A.fight) as g:
        check("the room's own choice counts", g.said("DeathLink is on") and room.wait("tags", 1, 10))

        def lost() -> bool:
            for _ in range(900):
                if g.u16(MODE) != 5:
                    return True
                if g.lose:                                   # nobody left standing, and enemies that last
                    for e in g.enemies():
                        g.w16(ENEMIES + e["slot"] * 0x118 + 0x94, 50000)
                    for i in range(3):
                        g.w16(GAME + i * MEMBER + 0x88, min(1, g.u16(GAME + i * MEMBER + 0x88)))
                g.step(6)
                g.tap("CROSS", 2, 4)
            return False
        g.save("ap-test")
        for where in ("at the menu", "at once"):
            g.load("ap-test")
            room.order("death hit a mine")
            check(f"{where}: it waits for a battle", g.said("your party falls in the next battle", 1 if where == "at the menu" else 2))
            g.until(lambda: g.state()["free"], 600)
            check("  a battle starts", g.random_battle(200))
            if where == "at the menu":
                g.step(420)
            check("  the battle is lost", g.soon(lambda: g.u8(RESULT) & 1, 20) and lost(), (g.u8(RESULT), g.u16(MODE)))
            g.step(300)
            check("  the game goes on", g.soon(lambda: g.u16(MODE) in (0, 1, 2), 20), g.u16(MODE))
            check("  and nothing is sent back", not room.has("bounce"))
        g.load("ap-test")
        g.lose = True
        check("a real loss: a battle starts", g.random_battle(200))
        check("  it is told", lost() and g.soon(lambda: room.has("bounce DeathLink"), 20) and room.has("Ryu's party fell in battle"))
    room.stop()


def refused() -> None:
    """Wrong password, wrong name, no server: said in plain words, and the game can be played."""
    room = Room("--password", "kipw")
    with Game(password="wrong") as g:
        check("a wrong password", g.said("the password is wrong"))
    with Game(password="kipw") as g:
        check("the right one", g.said("connected as Ryu"))
        check("is never written to the log", "kipw" not in g.text())
    with Game(slot="Nobody", password="kipw") as g:
        check("a wrong name", g.said("nobody in this room is called Nobody"))
    room.stop()
    with Game() as g:
        check("without a server the game plays", g.open(CHEST | 2, 0) and g.words == "a thing", g.words)
        check("and the place is kept for later", g.u8(CHESTS) & 4 and g.taken() == 0)


@contextlib.contextmanager
def settings():
    """Puts bof3.ini back when the test is over."""
    ini, key = Path(A.exe).parent / "bof3.ini", Path(A.exe).parent / "archipelago.key"
    old = ini.read_bytes() if ini.exists() else None
    try:
        yield
    finally:
        ini.write_bytes(old) if old is not None else ini.unlink(missing_ok=True)
        key.unlink(missing_ok=True)


def main() -> None:
    global A
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    for name in ("exe", "disc", "work", "state"):
        ap.add_argument(name)
    ap.add_argument("scenario", nargs="*")
    ap.add_argument("--port", type=int, default=38290)
    ap.add_argument("--fight", default="", help="a state where random fights start, for the scenario death")
    A = ap.parse_args()
    A.exe, A.disc, A.work = (str(Path(p).resolve()) for p in (A.exe, A.disc, A.work))
    os.environ["PSX_X_STATE_ALLOW_PROFILE_MISMATCH"] = "1"        # states of an earlier build are good enough here
    with settings():
        for f in [globals()[n] for n in A.scenario] or [items, saves, goal, off, refused] + [death] * bool(A.fight):
            print(f"{f.__name__}: {f.__doc__}", flush=True)
            try:
                f()
            except Exception as e:  # noqa: BLE001
                check(f"{f.__name__} runs to its end", False, f"{type(e).__name__}: {e}")
            for p in STARTED:
                p.kill()
    print("FAILED: " + ", ".join(FAILED) if FAILED else "all passed")
    raise SystemExit(bool(FAILED))


if __name__ == "__main__":
    main()
