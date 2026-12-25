"""Packs tools/apworld/bof3 into bof3.apworld, the file Archipelago's custom_worlds folder takes.

    python tools/apworld/build_apworld.py [--out dist/bof3.apworld]

Tests and caches stay out. The same sources always give the same bytes."""
from __future__ import annotations

import argparse
import json
import os
import zipfile
from pathlib import Path

SRC = Path(__file__).resolve().parent / "bof3"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", type=Path, default=SRC.parents[2] / "dist" / "bof3.apworld")
    out = ap.parse_args().out.resolve()
    out.parent.mkdir(parents=True, exist_ok=True)
    tmp = out.with_suffix(".tmp")
    manifest = json.loads((SRC / "archipelago.json").read_text(encoding="utf-8"))
    with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as z:
        for path in sorted(p for p in SRC.rglob("*") if p.is_file()):
            rel = path.relative_to(SRC)
            if "test" in rel.parts or "__pycache__" in rel.parts:
                continue
            info = zipfile.ZipInfo("bof3/" + rel.as_posix(), date_time=(2026, 1, 1, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o644 << 16
            body = path.read_bytes().replace(b"\r\n", b"\n")
            if rel.as_posix() == "archipelago.json":   # a packed world also names its container's format
                body = (json.dumps({**manifest, "version": 7, "compatible_version": 7}, indent=4) + "\n").encode()
            z.writestr(info, body)
    os.replace(tmp, out)
    print(f"bof3.apworld {manifest['world_version']} -> {out}")


if __name__ == "__main__":
    main()
