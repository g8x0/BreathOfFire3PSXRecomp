"""Writes stages.json, "when can this place be reached", from what tools/robot/reach.py found.

    python tools/apworld/gen_stages.py REACH_FOLDER GATE0 GATE1 GATE2 GATE3 END

Each argument after the folder is one or more runs, joined by "+" (reach-<run>.jsonl): what can be walked to while the
player still lacks the Passport, the Guild Letter, the New Passport, the Sea Charts, and at the end of the story.

The runs of the last argument all have the story of one late save, so what they reach is open when everything else is over.

A place's stage is the first one from which it was reached every time, up to the end: from there on it is safe to need it.
A place the end does not reach counts as missable, and Archipelago puts nothing needed there.
Dragon genes always count as missable, because the walk does not prove that a scene hands them over."""
from __future__ import annotations

import json
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent


def reached(folder: Path, runs: str) -> set[str]:
    out = set()
    for run in runs.split("+"):
        for line in (folder / f"reach-{run}.jsonl").read_text(encoding="utf-8").splitlines():
            row = json.loads(line)
            if "area" in row and "places" in row:
                out |= {"ch"[hidden] + str(number) for hidden, number in row["places"]}
    return out


def main() -> None:
    folder, gates = Path(sys.argv[1]), sys.argv[2:]
    if len(gates) != 5:
        raise SystemExit(__doc__)
    sets = [reached(folder, runs) for runs in gates]
    old = json.loads((HERE / "stages.json").read_text(encoding="utf-8"))
    new = {}
    for place in old:
        stage = 5
        while stage and place in sets[stage - 1]:
            stage -= 1
        new[place] = [4, 1] if stage == 5 or place[0] == "g" else [stage, 0]
    (HERE / "stages.json").write_text("{\n" + ",\n".join(f'"{k}": {json.dumps(v)}' for k, v in new.items()) + "\n}\n", encoding="utf-8", newline="\n")
    print("reached at each point:", [len(s) for s in sets])
    print("safe from stage:", dict(sorted(Counter(s for s, m in new.values() if not m).items())), " only for things nobody needs:", sum(m for _, m in new.values()))


if __name__ == "__main__":
    main()
