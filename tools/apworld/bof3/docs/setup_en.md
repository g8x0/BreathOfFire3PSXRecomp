# Breath of Fire III Setup Guide

## You need

- [Breath of Fire III Recomp](https://github.com/rages4calm/BreathOfFire3PSXRecomp/releases)
- your own disc of Breath of Fire III, PlayStation, USA (SLUS-00422), as `.cue` with `.bin`, or `.chd`
- to generate rooms: [Archipelago](https://github.com/ArchipelagoMW/Archipelago/releases) 0.6.8 or newer

The client is part of the game. No emulator is used.

## Making a room

1. Start the **Breath of Fire III Companion** and choose your disc.
2. On the **Archipelago** page, press *Install Breath of Fire III into Archipelago*. (Or put `archipelago/bof3.apworld` from the game's folder into
   Archipelago's `custom_worlds` folder yourself.)
3. Choose a *Slot name*, set *Story items*, *Others' progression items here* and *DeathLink* as you like, and press *Save player YAML*.
4. Put every player's YAML into Archipelago's `Players` folder and choose *Generate* in the Archipelago Launcher.
5. Host the room from the Archipelago Launcher, or upload the zip from `output` to archipelago.gg.

## Joining a room

1. On the **Archipelago** page, fill in *Server* (for example `archipelago.gg:12345`), *Slot name* and, if there is one, *Password*.
2. *Test connection* says whether the room lets you in.
3. Turn *Archipelago* on and press *Play*. The game says "Archipelago: connected as ..." at the top.

The room has its own saves. The Esc menu's Archipelago page shows the connection, how many places you searched, and the story items that wait.

## If something does not work

- **The number after the colon changed.** archipelago.gg gives a room a new one when it wakes up. The room's page shows it.
- **"nobody in this room is called ..."** The slot name must be spelled as in the YAML, capitals too.
- **An item does not arrive.** Items come while you can walk about, and wait while the bag is full.
