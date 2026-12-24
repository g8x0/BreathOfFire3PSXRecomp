#!/usr/bin/env python3
"""Write aot/overlays.json: every code file the game loads from the disc.

    python tools/make_code_map.py --decomp path/to/bof3-decomp --disc "Breath of Fire III (USA).cue"

Load addresses, code ranges and function starts come from bof3-decomp (CC0). Each one is checked
against the disc before it is written. The output holds names, addresses, sizes and hashes only.
Needs PyYAML.
"""
import argparse
import hashlib
import json
from pathlib import Path
import re
import struct
import tomllib

import yaml

ROOT = Path(__file__).resolve().parents[1]
SECTOR = 2048
CODE = {"c", "asm", "hasm"}


def sha(data, name="sha256"):
    return hashlib.new(name, data).hexdigest()


def emi_slots(data):
    count, _, magic = struct.unpack_from("<II8s", data)
    assert magic == b"MATH_TBL"
    at, slots = SECTOR, []
    for i in range(count):
        size, load = struct.unpack_from("<II", data, 16 + 16 * i)
        slots.append((at, size, load))
        at += size + -size % SECTOR
    return slots


def code_run(segments):
    """The one contiguous [start, end) of code in an image, or None for data only."""
    runs = []
    for i, seg in enumerate(segments):
        if not isinstance(seg, dict):
            continue
        after = segments[i + 1]
        seg_end = after["start"] if isinstance(after, dict) else after[0]
        rows = seg.get("subsegments", [])
        for j, row in enumerate(rows):
            if row[1] in CODE:
                end = rows[j + 1][0] if j + 1 < len(rows) else seg_end
                if runs and runs[-1][1] == row[0]:
                    runs[-1][1] = end
                else:
                    runs.append([row[0], end])
    assert len(runs) <= 1, runs
    return runs[0] if runs else None


def merge_copies(images):
    """Keep one of each piece of code. Several areas carry the same bytes at the same address, and
    some images are a piece of a larger one. Compiled code is matched by content, so one copy
    serves every area; the function starts known for any copy are kept."""
    kept = []
    for image in sorted(images, key=lambda i: -len(i["body"])):
        for other in kept:
            at = image["load"] - other["load"]
            if at >= 0 and other["body"][at:at + len(image["body"])] == image["body"]:
                other["entries"] |= image["entries"]
                break
        else:
            kept.append(image)
    return sorted(kept, key=lambda i: (i["file"], i["at"]))


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--decomp", type=Path, required=True)
    p.add_argument("--disc", type=Path, required=True)
    p.add_argument("--out", type=Path, default=ROOT / "aot" / "overlays.json")
    p.add_argument("--only", help="regular expression on the disc path, for a small test map")
    a = p.parse_args()

    manifest = tomllib.loads((a.decomp / "config/disc.toml").read_text(encoding="utf-8"))
    files = {f["path"]: f for f in manifest["iso"]["files"]}
    archives = {Path(name).stem.lower(): name for name in files if name.endswith(".EMI")}
    track = a.disc.parent / re.search(r'FILE "([^"]+)"', a.disc.read_text())[1]

    images, cache = [], {}
    with track.open("rb") as image:
        def read(name):
            if name not in cache:
                size = files[name]["size"]
                image.seek(files[name]["lba"] * 2352)
                raw = image.read((size + SECTOR - 1) // SECTOR * 2352)
                data = b"".join(raw[i + 24:i + 24 + SECTOR] for i in range(0, len(raw), 2352))[:size]
                assert sha(data, "sha1") == files[name]["sha1"], name
                cache.clear()
                cache[name] = data
            return cache[name]

        for path in sorted((a.decomp / "config/emi").rglob("splat.yaml")):
            image_id = path.parent.relative_to(a.decomp / "config").as_posix()
            name = archives[path.parts[-3]]
            if a.only and not re.search(a.only, name):
                continue
            config = yaml.safe_load(path.read_text(encoding="utf-8"))
            at, size, load = emi_slots(read(name))[int(path.parts[-2])]
            body = read(name)[at:at + size]
            assert sha(body, "sha1") == config["sha1"], image_id
            assert load == min(s["vram"] for s in config["segments"] if isinstance(s, dict)), image_id
            run = code_run(config["segments"])
            if not run:
                continue
            start, end = run
            symbols = tomllib.loads((a.decomp / "config/symbols" / (image_id.replace("/", "+") + ".toml"))
                                    .read_text(encoding="utf-8"))[image_id]
            entries = {s["addr"] for s in symbols.values()
                       if s.get("type") == "func" and load + start <= s["addr"] < load + end}
            images.append({"file": name, "at": at + start, "load": load + start,
                           "body": body[start:end], "entries": set(entries)})

    extents = []
    for image in merge_copies(images):
        row = {"file": image["file"], "address": hex(image["at"]), "size": hex(len(image["body"])),
               "load_addr": hex(image["load"]), "sha256": sha(image["body"])}
        if image["entries"]:
            row["entries"] = [hex(e) for e in sorted(image["entries"])]
        extents.append(row)

    profile = {
        "schema": "psxrecomp AOT methods v1",
        "game_id": "SLUS-00422",
        "disc_hashes": {"sha1": manifest["disc"]["tracks"][0]["sha1"]},
        "static_output": "build/generated/game/overlays_static.c",
        "cross_image_call_roots": True,
        "strict_bounds": True,
        "images": [
            # The Capcom logo player, a separate program with its own load address in its header.
            {"method": "psx_exe", "files": ["LOGO/LOGO.EXE"]},
            {"method": "fixed_address_extents", "allow_missing": True, "extents": extents},
        ],
        "expected_records": len(extents) + 1,
    }
    a.out.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(profile, indent=1)
    text = re.sub(r'\[\s+("0x[^\]]*?)\s+\]', lambda m: "[" + re.sub(r"\s+", " ", m[1]) + "]", text)
    a.out.write_text(text + "\n", encoding="utf-8", newline="\n")
    print(f"{len(images)} code images, {len(extents)} different, {sum(int(e['size'], 16) for e in extents)} bytes, "
          f"{sum(len(e.get('entries', [])) for e in extents)} function starts -> {a.out}")


if __name__ == "__main__":
    main()
