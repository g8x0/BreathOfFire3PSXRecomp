"""Writes tools/apworld/bof3/data.py: every place with the item the original has there, so that Archipelago needs no disc.

    python tools/apworld/gen_data.py DISC.cue|DISC.bin             write it
    python tools/apworld/gen_data.py DISC.cue --check              only say whether it is up to date

The places come from src/bof3_places.inc, the list the game itself is built with. When each can be reached first, and
whether it stays open until the end, comes from stages.json: tools/robot/reach.py walked every map it could get to at each
gate of the story. Of the disc only item names are taken."""
from __future__ import annotations

import json
import re
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE.parent / "rando"))
from check import emi_slots, read_disc_file  # noqa: E402

OUT = HERE / "bof3/data.py"
BASE, MONEY, GENES, KEYS = 0x0B3F0000, 0x400, 0x500, 0x600
CHEST, HIDDEN, GENE, KEY = 1, 2, 3, 4
TABLES = ((0x801C8964, 18), (0x801C90DC, 24), (0x801C98A4, 22), (0x801C9E7C, 20))       # items, weapons, armour, accessories
GENE_PLACES = {1: ("Frost", "Maekyss Gorge"), 2: ("Thunder", "Lonely house by the sea near Rhapala"), 4: ("Radiance", "Container Yard"),
               5: ("Force", "The Plant"), 7: ("Eldritch", "The lighthouse"), 8: ("Miracle", "Mount Zublo"), 9: ("Gross", "Tidal caves"),
               10: ("Thorn", "Where the rocket comes down"), 11: ("Reverse", "Small woods below Mount Boumore"), 12: ("Mutant", "Steel Beach"),
               13: ("???", "Master fisherman's hut"), 14: ("Trance", "The big tree near Kombinat"), 15: ("Failure", "The Colony")}
KEY_PLACES = {1: ("Passport", "Wyndia Castle"), 2: ("Guild Letter", "Rhapala"), 3: ("New Passport", "Wyndia Castle"), 4: ("Sea Charts", "Parch")}


def main() -> None:
    game = read_disc_file(sys.argv[1], "BIN/ETC/GAME.EMI")
    at, _size, load = emi_slots(game)[0]

    def name(type_: int, item: int) -> str:
        if type_ == 255:
            return f"{item * 40} Zenny"
        start, size = TABLES[type_]
        raw = game[at + start - load + size * item:][:12].split(b"\0")[0]
        return bytes(raw).replace(b"\xff", b" ").replace(b"\x8e", b"'").replace(b"\x3e", b".").replace(b"=", b"-").decode("ascii").strip()

    source = (ROOT / "src/bof3_places.inc").read_text(encoding="utf-8")
    places = re.findall(r"\{([01]), (\d+), (\d+), (\d+), (\d+)\}", source.split("kFoes")[0])
    maps = dict(re.findall(r'\{(\d+), "([^"]+)"\}', source.split("kMapNames")[1]))
    stages = json.loads((HERE / "stages.json").read_text(encoding="utf-8"))
    rows, names = [], {}
    for hidden, number, type_, item, map_ in places:
        type_, item = int(type_), int(item)
        id_ = (MONEY if type_ == 255 else type_ << 8) + item
        names[id_] = name(type_, item)
        kind = HIDDEN if hidden == "1" else CHEST
        rows.append([kind, int(number), f"{maps[map_]} - {'Hidden' if hidden == '1' else 'Chest'}: {names[id_]}", id_])
    for gene, (what, where) in GENE_PLACES.items():
        names[GENES + gene] = f"{what} Gene"
        rows.append([GENE, gene, f"{where} - Dragon gene: {what}", GENES + gene])
    for key, (what, where) in KEY_PLACES.items():
        names[KEYS + key] = what
        rows.append([KEY, key, f"{where} - Story: {what}", KEYS + key])
    again, seen = Counter(r[2] for r in rows), Counter()
    for r in rows:
        if again[r[2]] > 1:
            seen[r[2]] += 1
            r[2] += f" {seen[r[2]]}"
    if len({r[2] for r in rows}) != len(rows) or len(set(names.values())) != len(names):
        raise SystemExit(f"two places or two items share a name: {[n for n, c in Counter(names.values()).items() if c > 1]}")
    body = ['"""Made by tools/apworld/gen_data.py. Do not edit."""', "", "# item number: name", "ITEMS: dict[int, str] = {"]
    body += [f"    0x{i:03X}: {json.dumps(names[i])}," for i in sorted(names)]
    body += ["}", "", "# id, name, the story's stretch it can be reached from, can be missed, the item the original has there",
             "LOCATIONS: list[tuple[int, str, int, bool, int]] = ["]
    for kind, number, text, item in sorted(rows):
        stage, missable = (number - 1, False) if kind == KEY else stages[" chg"[kind] + str(number)]
        body.append(f"    (0x{BASE + (kind << 12) + number:08X}, {json.dumps(text)}, {stage}, {bool(missable)}, 0x{item:03X}),")
    text = "\n".join(body + ["]", ""])
    if "--check" in sys.argv:
        if OUT.read_text(encoding="utf-8") != text:
            raise SystemExit("data.py is out of date: run gen_data.py")
        print("data.py is up to date")
        return
    OUT.write_text(text, encoding="utf-8", newline="\n")
    print(f"{OUT}: {len(rows)} places, {sum(', True, ' in line for line in body)} of them only for things nobody needs")


if __name__ == "__main__":
    main()
