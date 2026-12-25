"""A room for testing the Archipelago client without Archipelago: one game, two players, 127.0.0.1 only.

    python tools/test/ap/room.py --port 38290 --dir <folder> [--seed NAME] [--vanilla] [--death-link] [--password P]
                                 [--place <location number>=<item number>[@2] ...]

It speaks the part of Archipelago's network protocol the client uses, with the same permessage-deflate settings as the
real server. Slot 1 is "Ryu" (this game), slot 2 is "Pal", another game that nobody plays. Every place holds its own
original item unless --place says otherwise; "@2" makes it Pal's item 900-903.

With --room FILE it holds a generated room instead (tools/apworld/check_world.py --export FILE): every player there is
this game, and two copies of it can send each other items.

Everything the client says goes to <folder>/room.log, one line each. Lines put into <folder>/room.cmd are done and the
file is removed:
    send <item number>        Pal finds one of Ryu's items
    death <words>             a DeathLink from Pal
    hint <location number>    a hint about one of Ryu's places
    drop | close | open       cut the connection once | stop listening too | listen again
    room <seed>               from now on another room
"""
from __future__ import annotations

import argparse
import asyncio
import importlib.util
import json
import time
from pathlib import Path

import websockets
from websockets.extensions.permessage_deflate import ServerPerMessageDeflateFactory

ROOT = Path(__file__).resolve().parents[3]
BASE, KEY_ITEM = 0x0B3F0000, 0x600
GAME, OTHER = "Breath of Fire III", "Test Game"
PAL_ITEMS = {"Hookshot": 900, "Progressive Sword Upgrade": 901, "Red Key Card": 902, "50 Coins": 903}
VERSION = {"major": 0, "minor": 6, "build": 8, "class": "Version"}


def load_data():
    spec = importlib.util.spec_from_file_location("bof3_data", ROOT / "tools/apworld/bof3/data.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class Room:
    def __init__(self, a: argparse.Namespace) -> None:
        self.a, self.data = a, load_data()
        self.dir = Path(a.dir)
        self.dir.mkdir(parents=True, exist_ok=True)
        self.log = (self.dir / "room.log").open("w", encoding="utf-8")
        self.fresh(a.seed)
        self.clients: dict = {}       # connection: slot

    def fresh(self, seed: str) -> None:
        self.seed = seed
        self.items: dict[int, dict[int, tuple[int, int]]] = {1: {r[0]: (BASE + r[4], 1) for r in self.data.LOCATIONS if r[4] < KEY_ITEM or not self.a.vanilla}, 2: {}}
        self.players = [("Ryu", GAME, {"death_link": self.a.death_link}), ("Pal", OTHER, {})]
        for place in self.a.place:
            loc, item = place.split("=")
            item, _, who = item.partition("@")
            self.items[1][BASE + int(loc, 0)] = (int(item, 0), 2) if who else (BASE + int(item, 0), 1)
        if self.a.room:
            room = json.loads(Path(self.a.room).read_text(encoding="utf-8"))
            self.seed = room["seed"]
            self.players = [(p["name"], GAME, p["options"]) for p in room["players"]]
            self.items = {n: {} for n in range(1, len(self.players) + 1)}
            for slot, loc, item, owner in room["items"]:
                self.items[slot][loc] = (item, owner)
        self.checked: dict[int, set[int]] = {n: set() for n in self.items}
        self.received: dict[int, list[dict]] = {n: [] for n in self.items}

    def say(self, *words) -> None:
        print(*words, file=self.log, flush=True)

    @staticmethod
    def item(item: int, location: int, player: int, flags: int = 0) -> dict:
        return {"item": item, "location": location, "player": player, "flags": flags, "class": "NetworkItem"}

    async def tell(self, *packets: dict, slot: int = 0) -> None:
        for ws in [w for w, n in self.clients.items() if slot in (0, n)]:
            try:
                await ws.send(json.dumps(packets))
            except websockets.ConnectionClosed:
                pass

    async def give(self, item: int, location: int, finder: int, owner: int = 1) -> None:
        got = self.received[owner]
        got.append(self.item(item, location, finder))
        await self.tell({"cmd": "ReceivedItems", "index": len(got) - 1, "items": got[-1:]}, slot=owner)

    async def handler(self, ws, *_) -> None:
        self.say("open")
        await ws.send(json.dumps([{"cmd": "RoomInfo", "password": bool(self.a.password), "games": [GAME, OTHER, "Archipelago"],
            "tags": ["AP"], "version": VERSION, "generator_version": VERSION, "permissions": {}, "hint_cost": 10,
            "location_check_points": 1, "datapackage_checksums": {}, "seed_name": self.seed, "time": time.time()}]))
        try:
            async for text in ws:
                for p in json.loads(text):
                    await self.packet(ws, p)
        except websockets.ConnectionClosed:
            pass
        self.clients.pop(ws, None)
        self.say("closed")

    async def packet(self, ws, p: dict) -> None:
        cmd, me = p["cmd"], self.clients.get(ws, 0)
        if cmd == "GetDataPackage":
            ours = {"item_name_to_id": {n: BASE + i for i, n in self.data.ITEMS.items()},
                    "location_name_to_id": {r[1]: r[0] for r in self.data.LOCATIONS}, "checksum": "1"}
            other = {"item_name_to_id": PAL_ITEMS, "location_name_to_id": {"Pal's Cellar": 950}, "checksum": "2"}
            games = {g: v for g, v in {GAME: ours, OTHER: other}.items() if g in p.get("games", [GAME, OTHER])}
            await ws.send(json.dumps([{"cmd": "DataPackage", "data": {"games": games}}]))
        elif cmd == "Connect":
            error = ("InvalidPassword" if (p.get("password") or "") != self.a.password else
                     "InvalidSlot" if p["name"] not in (n for n, *_ in self.players) else
                     "InvalidGame" if (p["name"], p["game"]) not in ((n, g) for n, g, *_ in self.players) else None)
            self.say("connect", p["name"], error or "ok", "handling", p["items_handling"], "tags", *p["tags"])
            if error:
                await ws.send(json.dumps([{"cmd": "ConnectionRefused", "errors": [error]}]))
                return
            me = self.clients[ws] = next(n for n, q in enumerate(self.players, 1) if q[0] == p["name"])
            info = {str(n): {"name": q[0], "game": q[1], "type": 1, "group_members": [], "class": "NetworkSlot"} for n, q in enumerate(self.players, 1)}
            players = [{"team": 0, "slot": n, "alias": q[0], "name": q[0], "class": "NetworkPlayer"} for n, q in enumerate(self.players, 1)]
            packets = [{"cmd": "Connected", "team": 0, "slot": me, "players": players, "slot_info": info, "hint_points": 0,
                "missing_locations": sorted(set(self.items[me]) - self.checked[me]), "checked_locations": sorted(self.checked[me]),
                "slot_data": self.players[me - 1][2]}]
            if self.received[me]:
                packets.append({"cmd": "ReceivedItems", "index": 0, "items": self.received[me]})
            await ws.send(json.dumps(packets))
        elif cmd == "Sync":
            await ws.send(json.dumps([{"cmd": "ReceivedItems", "index": 0, "items": self.received[me]}]))
        elif cmd == "LocationScouts":
            await ws.send(json.dumps([{"cmd": "LocationInfo",
                "locations": [self.item(self.items[me][l][0], l, self.items[me][l][1]) for l in p["locations"] if l in self.items[me]]}]))
        elif cmd == "LocationChecks":
            for loc in p["locations"]:
                if loc not in self.items[me] or loc in self.checked[me]:
                    continue
                self.checked[me].add(loc)
                item, owner = self.items[me][loc]
                game = self.players[owner - 1][1] == GAME
                self.say(self.players[me - 1][0], "check", loc - BASE, "item", item - BASE if game else item, "for", self.players[owner - 1][0])
                if game:
                    await self.give(item, loc, me, owner)
        elif cmd == "StatusUpdate":
            self.say("status", p["status"])
        elif cmd == "ConnectUpdate":
            self.say("tags", *p["tags"])
        elif cmd == "Bounce":
            self.say("bounce", *p.get("tags", []), json.dumps(p.get("data", {})))
            await self.tell({"cmd": "Bounced", **{k: v for k, v in p.items() if k != "cmd"}})
        else:
            self.say("other", cmd)

    async def order(self, line: str) -> None:
        word, _, rest = line.partition(" ")
        if word == "send":
            await self.give(BASE + int(rest, 0), 950, 2)
        elif word == "death":
            await self.tell({"cmd": "Bounced", "tags": ["DeathLink"], "data": {"time": time.time(), "source": "Pal", "cause": rest}})
        elif word == "hint":
            loc = BASE + int(rest, 0)
            item, owner = self.items[1][loc]
            await self.tell({"cmd": "PrintJSON", "type": "Hint", "receiving": owner, "found": False,
                             "item": self.item(item, loc, 1), "data": [{"text": "[Hint]"}]})
        elif word == "room":
            self.fresh(rest)
        if word in ("drop", "close", "room"):
            for ws in list(self.clients):
                await ws.close(code=1001)
        if word in ("close", "open"):
            self.listen.set() if word == "open" else self.listen.clear()

    async def orders(self) -> None:
        file = self.dir / "room.cmd"
        while True:
            await asyncio.sleep(0.05)
            try:
                lines = file.read_text(encoding="utf-8").splitlines()
                file.unlink()
            except OSError:
                continue
            for line in lines:
                self.say("order", line)
                await self.order(line)

    async def main(self) -> None:
        self.listen = asyncio.Event()
        self.listen.set()
        task = asyncio.create_task(self.orders())
        ext = [ServerPerMessageDeflateFactory(server_max_window_bits=11, client_max_window_bits=11, compress_settings={"memLevel": 4})]
        while not task.done():
            await self.listen.wait()
            async with websockets.serve(self.handler, "127.0.0.1", self.a.port, max_size=None, extensions=ext):
                self.say("listening")
                while self.listen.is_set():
                    await asyncio.sleep(0.05)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=38290)
    ap.add_argument("--dir", required=True)
    ap.add_argument("--seed", default="TESTROOM1")
    ap.add_argument("--password", default="")
    ap.add_argument("--vanilla", action="store_true")
    ap.add_argument("--death-link", action="store_true")
    ap.add_argument("--room", default="")
    ap.add_argument("--place", nargs="*", default=[])
    asyncio.run(Room(ap.parse_args()).main())
