# Breath of Fire III Recomp

**Breath of Fire III** (PlayStation, USA, SLUS-00422, version 1.0) as a native game, built on [psxrecomp](https://github.com/RetroPortingToolKit/psxrecomp) from your own disc.

**Status: early.** It builds and runs on Windows. Every one of the game's 200 areas loads, saving and loading work, and an automatic player is working its way through the story. Nobody has played it from start to finish yet, and there is nothing to download.

> **Bring your own disc.** No game data, BIOS, music, hack or translation is in this repository or will be in any release.

## Planned

- Widescreen, sharper 3D and smooth motion
- Correct directions for the Desert of Death, with an optional compass and skip
- Definitive Edition changes as separate switches
- Faster text and battles, encounter and experience options, minigame help
- Music packs, hacks and translations from your own files
- Randomizer, then Archipelago

It will play like the original until you turn something on. Every option will be in the Breath of Fire III Companion launcher and in the in-game menu.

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
- [font8x8](https://github.com/d7samurai/font8x8): the public-domain letters of the in-game settings menu

Breath of Fire belongs to Capcom. This is an unofficial fan project.

## Community and contact

Discord: **chrono.trigger**

[**R.A.I.D. — Retro AI Development**](https://discord.gg/Ad9BwSzctP) · a Discord for AI-assisted retro reverse-engineering, decomp & recomp. I post my work there; join to discuss this project and the others.

[**Gaia Labs**](https://discord.gg/kmcDSSrYXD) · prefer games the old-fashioned way, with disassembly and ROM hacks? Check out my friends' Discord.

## License

This project's own source is under the license in `LICENSE`. The toolkit and other components have their own terms. None of them covers the game data, which is not distributed here.
