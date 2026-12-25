<h1 align="center"><img src="docs/images/logo.png" alt="Breath of Fire III Recomp" width="720"></h1>

**Breath of Fire III** (PlayStation, USA, SLUS-00422, version 1.0) as a native game, built on [psxrecomp](https://github.com/RetroPortingToolKit/psxrecomp) from your own disc.

**Status: early.** It runs on Windows 10 and 11 (64-bit) and on 64-bit Linux, where nobody has played it yet beyond the start. Every one of the game's 200 areas loads, saving and loading work, and an automatic player has reached the ending, with shortcuts: weak enemies, few random battles and some restarts from saved points. No person has played it from start to finish yet, so keep more than one save.

> **Bring your own disc.** No game data, BIOS, music, hack or translation is in this repository or will be in any release.

## Playing it

1. Download the zip from the [releases page](https://github.com/rages4calm/BreathOfFire3PSXRecomp/releases) and unpack it into a folder of its own, one you can write to (not Program Files). On Linux, take the AppImage or the Linux zip instead.
2. Start **Breath of Fire III Companion**. It needs the [.NET 8 Desktop Runtime](https://dotnet.microsoft.com/download/dotnet/8.0) (x64); Windows offers the download if it is missing. The Linux version has it inside.
3. Choose your disc: the `.cue` file with its `.bin` files beside it, or a `.chd`. It must be the USA version. The launcher checks it once and never changes it.
4. Press Play. In the game, Esc (on a controller: the guide button, or both sticks pressed in) opens the settings. Alt+Enter switches to full screen.

The game saves on its own memory cards, in the `saves` folder. An update keeps your saves and settings. You need a graphics card with OpenGL 3.3.

If something goes wrong, please [open an issue](https://github.com/rages4calm/BreathOfFire3PSXRecomp/issues) and say where you were in the story, but don't attach disc files or saves with other people's data in them.

## Works now

- Widescreen up to 32:9 with real picture at the sides, 3D up to 16 times sharper, and smooth motion at 60 pictures a second
- Rewind, fast-forward and save states (a save state may not load after an update; the saves you make at a diary always do)
- The changes of Definitive Edition, each with its own switch
- Whole hacks and fan translations from your own files: add the patch in the launcher (`.xdelta`, `.ppf`, a `.zip` or `.7z`, or a disc you patched). Each has its own saves, and your disc is not changed
- A guard at McNeil's manor who freezes the original game when spoken to now answers
- Correct directions for the Desert of Death, a compass and a short way
- The mouse: point and click in every menu and in battle, hold to walk. Circle or cross for yes and back
- Always run (or run twice as fast), a bag that keeps itself in order, experience for the characters who stay behind
- Less flashing, filters for colour-blind players, brightness and colour, a soft glow, and old-screen looks
- Field Guide in the settings menu: what to do next, where the dragon genes, masters and fish are, and what can be lost for good. It reads your own game
- [Lifetime numbers and a speedrun timer](docs/STATS.md) with splits, for those who want them
- [Text read aloud and large captions](docs/READ_ALOUD.md): conversations, battles and level-ups, with any voice installed in Windows (on Linux, the desktop's own voice)
- [RetroAchievements](docs/RETROACHIEVEMENTS.md) in Casual mode (new: not yet proven with a real unlock)
- [Picture packs](docs/PICTURES.md) and [music packs](docs/MUSIC.md) made by players, and a jukebox with every song of the game
- [Randomizer](docs/RANDOMIZER.md): chests, hiding places, shops, enemy drops, dragon genes, spells, lessons, enemy groups and music, each with its own switch. Story items never move, so every seed can be finished
- [Archipelago](docs/ARCHIPELAGO.md) built in: share the items of chests, hiding places, dragon genes and four story items with players of other games
- Clearer descriptions, treasure hints, help with the minigames, studying with masters from the menu

## Planned

- An Android version with buttons on the screen. It starts and plays in an emulator; nobody has tried it on a real phone yet

It plays like the original until you turn something on. Every option is in the Breath of Fire III Companion launcher and in the in-game menu.

[RecompLauncher](https://recomplauncher.com) can start the game too: the download has the `recomplauncher.json` it reads. `--data-dir FOLDER` keeps saves, settings and packs in another folder than the program.

## Building (developers, Windows)

You need Git, Python 3.11 or newer, and the toolkit's [Windows compiler package](https://github.com/RetroPortingToolKit/RetroPorting-Toolchains/releases) with its `bin` folder on PATH.

```
git clone --recurse-submodules https://github.com/rages4calm/BreathOfFire3PSXRecomp.git
cd BreathOfFire3PSXRecomp
python tools/build.py --disc "path/to/Breath of Fire III (USA).cue"
```

Your disc is only read, never copied or changed. No BIOS file is needed: the build uses the toolkit's free OpenBIOS. The game is written to `build/release`.

`python tools/package.py` then makes the player zip in `dist`. It also builds the launcher, which needs the .NET 8 SDK and the Companion Launcher packages (see [launcher/README.md](launcher/README.md)).

## Credits

- [psxrecomp](https://github.com/RetroPortingToolKit/psxrecomp) by mstan and contributors: the toolkit
- [bof3-decomp](https://github.com/raulcorreia7/bof3-decomp) by raulcorreia7 and contributors: the decompilation used as a map
- [bof3-notes](https://github.com/glitch-in-the-herring/bof3-notes) by glitch-in-the-herring: game formulas and file notes
- [bof3-wiki](https://github.com/kerokline/bof3-wiki) by kerokline: file formats and sound
- Breath of Fire III: Definitive Edition by TheGreatBen, with Faster Learning by RoSoDude: the changes on the Definitive page, rebuilt from their numbers. No file of the hack is included
- [rcheevos](https://github.com/RetroAchievements/rcheevos) by the RetroAchievements team: checking achievements
- [dr_libs](https://github.com/mackron/dr_libs) by David Reid and [stb_vorbis](https://github.com/nothings/stb) by Sean Barrett: reading the sound files of music packs
- [font8x8](https://github.com/d7samurai/font8x8): the public-domain letters of the in-game settings menu

Breath of Fire belongs to Capcom. This is an unofficial fan project.

## Community and contact

Discord: **chrono.trigger**

[**R.A.I.D. — Retro AI Development**](https://discord.gg/Ad9BwSzctP) · a Discord for AI-assisted retro reverse-engineering, decomp & recomp. I post my work there; join to discuss this project and the others.

[**Gaia Labs**](https://discord.gg/kmcDSSrYXD) · prefer games the old-fashioned way, with disassembly and ROM hacks? Check out my friends' Discord.

## License

This project's own source is under the license in `LICENSE`. The toolkit and other components have their own terms. None of them covers the game data, which is not distributed here.
