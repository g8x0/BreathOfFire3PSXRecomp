# Breath of Fire III Companion

The launcher: it checks the player's disc, changes the game's settings, keys and controller buttons, backs up saves,
moves memory cards and installs updates. It is built on the shared Companion Launcher library
(`Companion.Launcher.*` packages) and needs the .NET 8 SDK; the Linux version needs .NET 10.

The packages come from a local folder, named in `nuget.config` and `desktop/nuget.config`.

```sh
# from launcher/
dotnet build Game.Companion.csproj -c Release -m:4
dotnet run -c Release --project tests/Bof3Companion.Tests.csproj     # checks on made-up files
"bin/Release/net8.0-windows/Breath of Fire III Companion.exe" --game <game folder> --smoke-test <new folder>   # every page as a PNG, no window
dotnet build desktop/Game.Companion.Desktop.csproj -c Release -m:4   # the Linux version
```

`COMPANION_DATA_ROOT` moves the launcher's own files, for trying things out. With `BOF3_DISC=<your .cue>` the checks
also read a real disc, in place.

## Adding an option

Add it to `options/options.json`, which the in-game settings are made from too. The launcher needs no change: pages,
rows, defaults, greyed-out rows, `settings.toml` and `bof3.ini` all follow that file. Only the two presets
(`GameAdapter.EnhancedValues`) are named here.

## Files

| File | What it does |
| --- | --- |
| `GameAdapter.cs` | The game for the library: pages, reading and saving, starting, controllers, saves, updates |
| `GameAdapter.Cards.cs` | Memory card tools |
| `GameOptions.cs` | Reads `options/options.json` |
| `NativeConfig.cs` | `settings.toml`, `bof3.ini`, `keybinds.ini`; keeps what it does not know |
| `DiscCheck.cs` | Whether the disc is the one in `game.toml`, and what to tell the player |
| `GameProcess.cs` | Whether the game is running: its files are not written then |
| `FileQuestions.cs`, `windows/` | File windows |
| `desktop/` | The Linux version |
| `tests/` | The checks |

The launcher keeps the disc path, the folder, the controller profiles and the save backups in its own data folder.
Everything else is in the game's files beside its program. A release must not contain a file that players change
(`settings.toml`, `bof3.ini`, `input.ini`, `keybinds.ini`, `saves/`): an update carries those over.
