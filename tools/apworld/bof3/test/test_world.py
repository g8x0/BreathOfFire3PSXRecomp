from BaseClasses import CollectionState, Item, ItemClassification

from . import Bof3TestBase
from .. import BASE, GATES, KEY_ITEM, STAGES, data


def state_without(test: Bof3TestBase, *without: str) -> CollectionState:
    state = CollectionState(test.multiworld)
    for item in test.multiworld.itempool:
        if item.player == test.player and item.name not in without:
            state.collect(item, True)
    state.sweep_for_advancements()
    return state


class TestShuffled(Bof3TestBase):
    def test_ids_and_names(self) -> None:
        self.assertEqual(len({row[0] for row in data.LOCATIONS}), len(data.LOCATIONS))
        self.assertEqual(len({row[1] for row in data.LOCATIONS}), len(data.LOCATIONS))
        for id_, name, stage, _missable, item in data.LOCATIONS:
            self.assertTrue(BASE <= id_ < BASE + 0x5000, name)
            self.assertIn(" - ", name)
            self.assertIn(item, data.ITEMS)
            self.assertLess(stage, len(STAGES))

    def test_pool_fills_every_place(self) -> None:
        places = [loc for loc in self.multiworld.get_locations(self.player) if loc.address is not None]
        self.assertEqual(len(places), len(data.LOCATIONS))
        self.assertEqual(len(self.multiworld.itempool), len(places))
        self.assertEqual(sorted(i.name for i in self.multiworld.itempool if i.advancement), sorted(GATES))

    def test_each_gate_closes_what_follows(self) -> None:
        for n, gate in enumerate(GATES):
            state = state_without(self, gate)
            self.assertFalse(self.multiworld.can_beat_game(state), gate)
            for id_, name, stage, _missable, _item in data.LOCATIONS:
                self.assertEqual(self.multiworld.get_location(name, self.player).can_reach(state), stage <= n, f"{name} without {gate}")
        self.assertTrue(self.multiworld.can_beat_game(state_without(self)))

    def test_missable_refuses_progression(self) -> None:
        for player in (self.player, self.player + 1):
            item = Item("Sea Charts", ItemClassification.progression, None, player)
            for _id, name, _stage, missable, _item in data.LOCATIONS:
                self.assertEqual(self.multiworld.get_location(name, self.player).item_rule(item), not missable, name)

    def test_key_places_cannot_be_missed(self) -> None:
        self.assertEqual([row[3] for row in data.LOCATIONS if row[4] >= KEY_ITEM], [False] * len(GATES))


class TestOwnProgressionOnly(Bof3TestBase):
    options = {"progression_in_world": False}

    def test_only_own(self) -> None:
        own = Item("Sea Charts", ItemClassification.progression, None, self.player)
        other = Item("Sea Charts", ItemClassification.progression, None, self.player + 1)
        for _id, name, _stage, missable, _item in data.LOCATIONS:
            location = self.multiworld.get_location(name, self.player)
            self.assertFalse(location.item_rule(other), name)
            self.assertEqual(location.item_rule(own), not missable, name)


class TestVanilla(Bof3TestBase):
    options = {"story_items": "vanilla", "death_link": True}

    def test_nothing_from_the_pool_is_needed(self) -> None:
        self.assertFalse(any(i.advancement for i in self.multiworld.itempool))
        ids = {loc.address for loc in self.multiworld.get_locations(self.player) if loc.address is not None}
        self.assertEqual(ids, {row[0] for row in data.LOCATIONS if row[4] < KEY_ITEM})
        state = CollectionState(self.multiworld)
        state.sweep_for_advancements()
        self.assertTrue(self.multiworld.can_beat_game(state))

    def test_slot_data(self) -> None:
        slot = self.world.fill_slot_data()
        self.assertEqual((slot["story_items"], slot["death_link"]), ("vanilla", True))
