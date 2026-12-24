#!/usr/bin/env python3
"""Write recomplauncher.json, which lets RecompLauncher (recomplauncher.com) set up and start the game.

    python tools/make_recomplauncher.py OUT.json

RecompLauncher checks the player's disc by its size and CRC32 (game.toml), then starts the game with its own data folder
(--data-dir), which an update never replaces. The settings it shows come from options/options.json, like the launcher's and
the in-game menu's. The file with the RetroAchievements sign-in is not listed as a save, because saves can be uploaded.
"""
import json
from pathlib import Path
import sys
import tomllib

ROOT = Path(__file__).resolve().parents[1]
SHOWN = ("video.fullscreen", "video.vsync", "picture.shape", "video.internal_resolution", "video.smooth_motion",
         "video.geometry_correction", "screen.glow", "audio.volume", "comfort.text_speed", "comfort.battle_speed",
         "comfort.run", "comfort.encounters", "comfort.flashing")


def main(out):
    disc = tomllib.loads((ROOT / "game.toml").read_text(encoding="utf-8"))["prepare_disc"]
    options = json.loads((ROOT / "options/options.json").read_text(encoding="utf-8"))
    pages = {p["id"]: p["label"] for p in options["pages"]}
    options = {o["id"]: o for o in options["options"]}

    def stored(option, value):
        """As the file has it: settings.toml puts words in quotes, bof3.ini nothing."""
        bare = option["store"] == "game" or option["kind"] == "bool" or option.get("number")
        return value if bare else f'"{value}"'

    def setting(option):
        key = option["id"].replace(".", "/")
        choices = option.get("choices") or [["false", "Off"], ["true", "On"]]
        return {"id": option["id"].replace(".", "_"), "in": "own" if option["store"] == "game" else "main",
                "label": option["label"], "help": option["help"], "group": pages[option["page"]],
                "choices": [{"label": label, "set": {key: stored(option, value)}} for value, label in choices],
                "defaults": {key: stored(option, option["default"])}}

    first = {o["id"].replace(".", "/"): stored(o, o["default"]) for o in options.values()
             if o["store"] == "settings" and o["default"]}
    manifest = {
        "$schema": "https://recomplauncher.com/schema/recomplauncher.json",
        "format": 1,
        "name": "Breath of Fire III",
        "repo": "rages4calm/BreathOfFire3PSXRecomp",
        "inputs": [{
            "id": "game",
            "label": "Your own copy of the Breath of Fire III (USA) disc for the PlayStation: pick the .cue file, with its .bin "
                     "tracks beside it. It is only read. Other regions and patched discs do not work here.",
            "formats": [{"type": "file", "extensions": ["cue"]}],
            "check": {"iso9660": disc["boot_exe"]},
            "dumps": [{"name": "USA", "size": disc["known_sizes"][0], "crc32": disc["known_crc32"][0]}],
        }],
        "start": {
            "program": ["BreathOfFire3PSXRecomp.exe", "BreathOfFire3-Linux-x64.AppImage", "BreathOfFire3PSXRecomp"],
            "args": ["--no-launcher", "--data-dir", "{data}", "--disc", "{input:game}"],
        },
        "config": [
            {"id": "main", "format": "toml", "file": [{"path": "{data}/settings.toml"}], "new": {"settings_format": "2", **first}},
            {"id": "own", "format": "ini", "file": [{"path": "{data}/bof3.ini"}]},
        ],
        "saves": ["{data}/saves", "{data}/stats.json", "{data}/speedrun"],
        "folders": {"saves": [{"path": "{data}/saves"}]},
        "exit_codes": {"0": "ok"},
        "settings": [setting(options[name]) for name in SHOWN],
    }
    Path(out).write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main(sys.argv[1])
