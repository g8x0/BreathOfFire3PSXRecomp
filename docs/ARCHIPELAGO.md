# Archipelago

[Archipelago](https://archipelago.gg) mixes the items of several games into one shared room: a chest of yours may hold something a friend
needs in another game, and the other way round. The game has the client built in. No emulator, script or second program is needed.

## Playing

Everything is on the **Archipelago** page of the Companion. *What to do next* looks at your computer and names the next step.

1. **Whoever makes the room** needs Archipelago 0.6.8 or newer, and presses *Install Breath of Fire III into Archipelago* once.
   On another computer, the file is `archipelago/bof3.apworld` in the game's folder.
2. **Every player** chooses a *Slot name* and presses *Save player YAML*. The files go into Archipelago's `Players` folder.
3. Choose *Generate* in the Archipelago Launcher and host the room there, or upload it to archipelago.gg.
4. Fill in *Server* (with its number after the colon) and, if the room has one, *Password*. *Test connection* tries them without starting the game.
5. Turn *Archipelago* on and press Play.

Each room has saves of its own in `saves/ap`. Your normal saves are not touched, and come back when you turn Archipelago off.

## What is a check, and what is an item

| Checks | How many |
|---|---|
| Chests | 104 |
| Cupboards, barrels, pots and other places to search | 163 |
| Dragon genes that lie somewhere | 13 |
| Moments where the game hands over a story item that opens the way | 4 |

The items are the same things: what lies in those places in the original game. A place shows the name of what is in it and whose it is.
What others find for you comes into your bag one thing at a time while you can walk or steer the ship. If the bag is full it waits until there is room.

The goal is winning the last battle.

**DeathLink** (off at first): when your party falls in battle, everybody with DeathLink falls, and the other way round. A death that arrives
outside a battle takes effect in the next one, so a scene is never cut off.

**Without a connection** the game goes on. What you find is sent as soon as the server answers again, also after a restart.

## The four story items

| Item | The game gives it | What needs it |
|---|---|---|
| Passport | Wyndia Castle, Ryu as a child | the guards on the road west |
| Guild Letter | the guild of Rhapala | the way over Mount Zublo |
| New Passport | Wyndia Castle, Ryu grown up | the same guards, years later |
| Sea Charts | the people of Parch | sailing out onto the ocean |

With *Story items: Shuffled* they go into the room. Until yours arrives, you can walk back through everything that is open and look for
other things. One that arrives early waits, and the game says for what: the story takes its own steps in its own order.
With *Vanilla* they stay where the game gives them.

Everything else the story hands over (keys, cards, the flier and so on) stays where it is.

## Why a room can always be finished

- **The gates are the game's own.** Each was found in the code of the game, then tried in the running game: without the item the way is
  shut and the player can still walk about; when it arrives the way opens and the story goes on
  (`tools/test/ap/story_test.py`).
- **What can be reached was walked, not guessed.** `tools/robot/reach.py` went through every door it could, from a save at each gate and from
  the end of the game, and noted every place it could stand next to. `tools/apworld/stages.json` is the result, written by `gen_stages.py`.
- **A place counts as safe only if it was reached at its gate and at every later point.** All the others can hold useful things, but never
  something somebody needs: places that close for good, and places the walk did not prove. 115 of the 284 are safe.
- **A solver plays rooms.** `tools/apworld/check_world.py` makes thousands of rooms with different options and plays each from the start,
  knowing nothing about how it was made.

## With other options

The randomizer and achievements are off while Archipelago is on. It runs with the original game only, not with a hack or a translation.
The other options work, those of the Definitive Edition too.

## For developers

- `src/bof3_ap.cpp` is the game's side, `src/bof3_ap_net.c` the protocol. Encrypted (`wss`) and plain rooms both work.
- `python tools/apworld/gen_data.py DISC.cue` writes the world's list of places, `python tools/apworld/build_apworld.py` packs the world.
- `tools/test/ap/room.py` is a small room for tests on this computer.
