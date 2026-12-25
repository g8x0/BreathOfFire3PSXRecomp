"""Breath of Fire III (PlayStation, USA) for Archipelago, played with the Breath of Fire III recomp's built-in client.

Locations are the chests, the hiding places, the dragon genes that lie somewhere, and the four points where the game hands
over a story item that opens the way (data.py, made by tools/apworld/gen_data.py; no disc is needed to generate). The story
is a line, and those four items are its gates: each was read in the game's code and tried in the running game
(docs/ARCHIPELAGO.md). Everything else the story needs is given by the story itself and stays where it is. The goal is
winning the last battle, against Myria."""
from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from BaseClasses import Item, ItemClassification, Location, Region, Tutorial
from worlds.AutoWorld import WebWorld, World

from . import data
from .options import Bof3Options, StoryItems

GAME = "Breath of Fire III"
BASE = 0x0B3F0000        # src/bof3_ap.c has the same
MONEY, GENES, KEY_ITEM = 0x400, 0x500, 0x600
WORLD_VERSION = "0.1.0"

# The story's stretches. Each needs the item before it, and everything the stretches before it need.
STAGES = ("From Dauna Mine to Wyndia", "The western road", "Beyond Mount Zublo", "Ryu grown up", "Across the ocean")
GATES = ("Passport", "Guild Letter", "New Passport", "Sea Charts")

# Items that raise something for good.
LASTING = frozenset(("Life Shard", "Magic Shard", "Swallow Eye", "Protein", "Soul Gem", "Shaman'sRing"))


def kind(item: int) -> str:
    return ("Items", "Weapons", "Armor", "Accessories", "Zenny", "Dragon Genes", "Story Items")[item >> 8]


def classification_of(item: int) -> ItemClassification:
    if item >= KEY_ITEM:
        return ItemClassification.progression
    if kind(item) in ("Weapons", "Armor", "Accessories", "Dragon Genes") or data.ITEMS[item] in LASTING:
        return ItemClassification.useful
    return ItemClassification.filler


NUMBER_OF = {name: item for item, name in data.ITEMS.items()}


def _groups(pairs: list[tuple[str, str]]) -> dict[str, set[str]]:
    out: dict[str, set[str]] = {}
    for group, name in pairs:
        out.setdefault(group, set()).add(name)
    return out


class Bof3Item(Item):
    game = GAME


class Bof3Location(Location):
    game = GAME


class Bof3Web(WebWorld):
    theme = "stone"
    tutorials = [Tutorial(
        "Setup Guide", "Playing Breath of Fire III in Archipelago with the Breath of Fire III recomp's built-in client.",
        "English", "setup_en.md", "setup/en", ["Breath of Fire III Recomp"])]


class Bof3World(World):
    """Ryu, last of a dragon clan, looks for his two brothers from the woods of McNeil, and years later for the reason why
    a goddess wanted his people gone."""
    game = GAME
    web = Bof3Web()
    options_dataclass = Bof3Options
    options: Bof3Options
    item_name_to_id = {name: BASE + item for item, name in data.ITEMS.items()}
    location_name_to_id = {row[1]: row[0] for row in data.LOCATIONS}
    item_name_groups = _groups([(kind(item), name) for item, name in data.ITEMS.items()])
    location_name_groups = _groups([(row[1].split(" - ")[0], row[1]) for row in data.LOCATIONS])
    required_client_version = (0, 6, 8)
    topology_present = True

    def _shuffled(self) -> bool:
        return self.options.story_items.value == StoryItems.option_shuffled

    def _event(self, region: Region, name: str, item: str) -> None:
        location = Bof3Location(self.player, name, None, region)
        location.place_locked_item(Bof3Item(item, ItemClassification.progression, None, self.player))
        region.locations.append(location)

    def create_regions(self) -> None:
        player = self.player
        menu = Region("Menu", player, self.multiworld)
        stages = [Region(name, player, self.multiworld) for name in STAGES]
        self.multiworld.regions += [menu, *stages]
        menu.connect(stages[0])
        for i, gate in enumerate(GATES):
            stages[i].connect(stages[i + 1], f"{gate} opens {STAGES[i + 1]}", lambda state, gate=gate: state.has(gate, player))

        others = bool(self.options.progression_in_world)
        for id_, name, stage, missable, item in data.LOCATIONS:
            region = stages[stage]
            if item >= KEY_ITEM and not self._shuffled():    # it stays: an event, not a location
                self._event(region, f"{name} (vanilla)", data.ITEMS[item])
                continue
            location = Bof3Location(player, name, id_, region)
            if missable:
                location.item_rule = lambda item: not item.advancement
            elif not others:
                location.item_rule = lambda item: not item.advancement or item.player == player
            region.locations.append(location)
        self._event(stages[-1], "Last battle won", "Victory")

    def create_item(self, name: str) -> Bof3Item:
        return Bof3Item(name, classification_of(NUMBER_OF[name]), self.item_name_to_id[name], self.player)

    def create_items(self) -> None:
        self.multiworld.itempool += [self.create_item(data.ITEMS[item]) for *_, item in data.LOCATIONS
                                     if item < KEY_ITEM or self._shuffled()]

    def set_rules(self) -> None:
        self.multiworld.completion_condition[self.player] = lambda state: state.has("Victory", self.player)

    def get_filler_item_name(self) -> str:
        return "Healing Herb"

    def fill_slot_data(self) -> Mapping[str, Any]:
        return {
            "world_version": WORLD_VERSION,
            "story_items": "shuffled" if self._shuffled() else "vanilla",
            "progression_in_world": bool(self.options.progression_in_world),
            "death_link": bool(self.options.death_link),
        }
