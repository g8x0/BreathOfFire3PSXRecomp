"""Checks the world without Archipelago: its own tests, then many generated rooms.

    python tools/apworld/check_world.py [--seeds 2000]

Archipelago is not needed: the small stand-ins below have the few classes the world uses, with the same names and
meaning. They cannot replace a test in Archipelago itself (tools/apworld/bof3/test runs there unchanged); they prove the
world's data and logic.

Each room has two to four Breath of Fire III players with their own options and, in half of them, a player of a made-up
game with 20 places and 6 items it needs. Progression is placed the way Archipelago's fill does it (each item only where
it can be reached with all the items not placed yet), the rest at random, item rules obeyed. Then a solver that knows
nothing of the fill plays the room from the start, sphere by sphere. Every player must reach the goal, every item must
be collected, and no needed item may lie in a place that can be missed."""
from __future__ import annotations

import argparse
import enum
import json
import random
import sys
import types
import unittest
from dataclasses import fields, make_dataclass
from pathlib import Path

HERE = Path(__file__).resolve().parent


# ---- stand-ins

class ItemClassification(enum.IntFlag):
    filler = 0
    progression = 1
    useful = 2


class Item:
    def __init__(self, name, classification, code, player):
        self.name, self.classification, self.code, self.player = name, classification, code, player

    @property
    def advancement(self):
        return bool(self.classification & ItemClassification.progression)


class Location:
    def __init__(self, player, name="", address=None, parent=None):
        self.player, self.name, self.address, self.parent_region = player, name, address, parent
        self.item, self.locked = None, False
        self.access_rule = lambda state: True
        self.item_rule = lambda item: True

    def place_locked_item(self, item):
        self.item, self.locked = item, True

    def can_reach(self, state):
        return self.parent_region in state.regions(self.player) and self.access_rule(state)


class Region:
    def __init__(self, name, player, multiworld):
        self.name, self.player, self.multiworld, self.locations, self.exits = name, player, multiworld, [], []

    def connect(self, other, name=None, rule=None):
        self.exits.append((other, rule or (lambda state: True)))


class CollectionState:
    def __init__(self, multiworld):
        self.multiworld, self.items, self.seen = multiworld, {}, set()

    def collect(self, item, prevent_sweep=False):
        if item.advancement:
            self.items[item.player, item.name] = self.items.get((item.player, item.name), 0) + 1

    def has(self, name, player, count=1):
        return self.items.get((player, name), 0) >= count

    def has_all(self, names, player):
        return all(self.has(name, player) for name in names)

    def regions(self, player):
        start = self.multiworld.menus[player]
        found, todo = {start}, [start]
        while todo:
            for other, rule in todo.pop().exits:
                if other not in found and rule(self):
                    found.add(other)
                    todo.append(other)
        return found

    def sweep_for_advancements(self):
        """Collects every filled place that can be reached. Returns the spheres."""
        spheres = []
        left = [loc for loc in self.multiworld.get_locations() if loc.item and loc not in self.seen]
        while True:
            open_ = {p: self.regions(p) for p in self.multiworld.menus}
            now = [loc for loc in left if loc.parent_region in open_[loc.player] and loc.access_rule(self)]
            if not now:
                return spheres
            for loc in now:
                self.seen.add(loc)
                self.collect(loc.item)
            left = [loc for loc in left if loc not in self.seen]
            spheres.append(now)


class MultiWorld:
    def __init__(self):
        self.regions, self.itempool, self.completion_condition, self.menus, self.worlds = [], [], {}, {}, {}

    def get_locations(self, player=None):
        return [loc for r in self.regions if player in (None, r.player) for loc in r.locations]

    def get_location(self, name, player):
        return next(loc for loc in self.get_locations(player) if loc.name == name)

    def can_beat_game(self, state):
        copy = CollectionState(self)
        copy.items, copy.seen = dict(state.items), set(state.seen)
        copy.sweep_for_advancements()
        return all(done(copy) for done in self.completion_condition.values())


class Option:
    default = 0

    def __init__(self, value):
        self.value = getattr(self, f"option_{value}") if isinstance(value, str) else int(value)

    def __bool__(self):
        return bool(self.value)


class World:
    def __init__(self, multiworld, player, options):
        self.multiworld, self.player = multiworld, player
        cls = self.options_dataclass
        self.options = cls(**{f.name: OPTIONS[f.name](options.get(f.name, OPTIONS[f.name].default)) for f in fields(cls)})


def add_player(room, world, player, options):
    w = world(room, player, options)
    room.worlds[player] = w
    w.create_regions()
    room.menus[player] = next(r for r in room.regions if r.player == player and r.name == "Menu")
    w.create_items()
    w.set_rules()
    return w


class WorldTestBase(unittest.TestCase):
    options: dict = {}

    def setUp(self):
        self.player, self.multiworld = 1, MultiWorld()
        self.world = add_player(self.multiworld, WORLD, 1, self.options)


def module(name, **what):
    sys.modules[name] = types.ModuleType(name)
    sys.modules[name].__dict__.update(what)


module("BaseClasses", ItemClassification=ItemClassification, Item=Item, Location=Location, Region=Region,
       CollectionState=CollectionState, Tutorial=lambda *a: a)
module("Options", Choice=Option, DeathLink=type("DeathLink", (Option,), {}), DefaultOnToggle=type("DefaultOnToggle", (Option,), {"default": 1}),
       PerGameCommonOptions=make_dataclass("PerGameCommonOptions", []))
module("worlds", __path__=[str(HERE)])
module("worlds.AutoWorld", World=World, WebWorld=object)
module("test", __path__=[])
module("test.bases", WorldTestBase=WorldTestBase)
import worlds.bof3 as bof3  # noqa: E402
from worlds.bof3 import options as bof3_options  # noqa: E402

WORLD = bof3.Bof3World
EARLY = (0x1001, 0x1002, 0x1003)          # three chests in one village, for tools/test/ap
OPTIONS = {"story_items": bof3_options.StoryItems, "progression_in_world": bof3_options.ProgressionInWorld, "death_link": sys.modules["Options"].DeathLink}


# ---- rooms

def add_other(room, player):
    """A made-up game: 20 places, each group of five behind one more of its first three keys."""
    regions = [Region("Menu", player, room)] + [Region(f"Part {n}", player, room) for n in range(4)]
    regions[0].connect(regions[1])
    for n in range(3):
        regions[n + 1].connect(regions[n + 2], "", lambda state, n=n: state.has(f"Key {n}", player))
    for n in range(20):
        regions[1 + n // 5].locations.append(Location(player, f"Place {n}", n, regions[1 + n // 5]))
    room.regions += regions
    room.menus[player] = regions[0]
    room.itempool += [Item(f"Key {n}", ItemClassification.progression, n, player) for n in range(6)]
    room.itempool += [Item("Junk", ItemClassification.filler, 99, player) for _ in range(14)]
    room.completion_condition[player] = lambda state: state.has_all([f"Key {n}" for n in range(6)], player)


def fill(room, rnd):
    """Assumed fill. False when it painted itself into a corner (Archipelago then swaps or starts again)."""
    places = [loc for loc in room.get_locations() if not loc.item]
    needed = [i for i in room.itempool if i.advancement]
    rest = [i for i in room.itempool if not i.advancement]
    rnd.shuffle(needed)
    while needed:
        item = needed.pop()
        state = CollectionState(room)
        for other in needed:
            state.collect(other)
        state.sweep_for_advancements()
        open_ = {p: state.regions(p) for p in room.menus}
        spots = [loc for loc in places if loc.parent_region in open_[loc.player] and loc.access_rule(state) and loc.item_rule(item)]
        if not spots:
            return False
        spot = rnd.choice(spots)
        spot.item = item
        places.remove(spot)
    rnd.shuffle(rest)
    for loc, item in zip(places, rest, strict=True):
        loc.item = item
        if not loc.item_rule(item):
            raise AssertionError(f"{loc.name} refuses {item.name}")
    return True


def generate(seed):
    rnd = random.Random(seed)
    settings = [{"story_items": rnd.choice(("shuffled", "shuffled", "vanilla")), "progression_in_world": rnd.random() < 0.7, "death_link": rnd.random() < 0.5}
                for _ in range(rnd.randint(2, 4))]
    other = rnd.random() < 0.5
    for attempt in range(20):
        room = MultiWorld()
        for n, options in enumerate(settings, 1):
            add_player(room, WORLD, n, options)
        if other:
            add_other(room, len(settings) + 1)
        if fill(room, rnd):
            return room, attempt
    raise AssertionError(f"seed {seed}: no room in 20 tries")


def solve(room, seed):
    state = CollectionState(room)
    spheres = state.sweep_for_advancements()
    everything = room.get_locations()
    assert sum(map(len, spheres)) == len(everything), f"seed {seed}: places nobody can reach"
    assert all(done(state) for done in room.completion_condition.values()), f"seed {seed}: a goal is out of reach"
    can_miss = {row[1] for row in bof3.data.LOCATIONS if row[3]}
    for loc in everything:
        assert not (loc.item.advancement and loc.name in can_miss), f"seed {seed}: {loc.item.name} at {loc.name}, which can be missed"
    return len(spheres)


def export(path):
    """The first seed in which each of the two finds something for the other in the three chests the test opens."""
    early = [bof3.BASE + n for n in EARLY]
    for seed in range(10000):
        room = MultiWorld()
        for n in (1, 2):
            add_player(room, WORLD, n, {})
        if not fill(room, random.Random(seed)):
            continue
        solve(room, seed)
        places = [loc for loc in room.get_locations() if loc.address is not None]
        if all(any(loc.player == n != loc.item.player for loc in places if loc.address in early) for n in (1, 2)):
            break
    path.write_text(json.dumps({"seed": f"CHECKWORLD{seed}", "players": [{"name": name, "options": dict(room.worlds[n].fill_slot_data())} for n, name in ((1, "Ryu"), (2, "Nina"))],
        "items": [[loc.player, loc.address, loc.item.code, loc.item.player] for loc in places]}), encoding="utf-8")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", type=int, default=2000)
    ap.add_argument("--export", type=Path, help="only write one room of two players, Ryu and Nina, for tools/test/ap/room.py")
    a = ap.parse_args()
    seeds = a.seeds
    if a.export:
        export(a.export)
        return
    from worlds.bof3.test import test_world
    result = unittest.TextTestRunner(verbosity=1).run(unittest.defaultTestLoader.loadTestsFromModule(test_world))
    if not result.wasSuccessful():
        sys.exit(1)
    players = retries = deepest = 0
    for seed in range(seeds):
        room, attempts = generate(seed)
        deepest = max(deepest, solve(room, seed))
        players += len(room.menus)
        retries += attempts
    print(f"{seeds} rooms, {players} players: every goal and every place reached; {retries} fills started again, longest {deepest} spheres")


if __name__ == "__main__":
    main()
