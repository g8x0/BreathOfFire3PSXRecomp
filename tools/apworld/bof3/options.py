from dataclasses import dataclass

from Options import Choice, DeathLink, DefaultOnToggle, PerGameCommonOptions


class StoryItems(Choice):
    """Shuffled: the four story items that open the way (Passport, Guild Letter, New Passport and Sea Charts) go into the
    multiworld, and the points where the game hands them over become locations. The logic follows the story, so every
    seed can be finished.
    Vanilla: they stay where the game puts them."""
    display_name = "Story Items"
    option_shuffled = 0
    option_vanilla = 1
    default = 0


class ProgressionInWorld(DefaultOnToggle):
    """Let other games' progression items be placed in Breath of Fire III. Off keeps them out; Breath of Fire III's own
    story items are placed either way. Places that can be missed, or that are not proven to stay open, never hold one."""
    display_name = "Progression Items in Breath of Fire III"


@dataclass
class Bof3Options(PerGameCommonOptions):
    story_items: StoryItems
    progression_in_world: ProgressionInWorld
    death_link: DeathLink
