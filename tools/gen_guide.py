#!/usr/bin/env python3
"""Writes src/bof3_guide_steps.inc from tools/robot/story.json: the same route the test robot walks tells the player what
to do next. Run it after changing a hint or a step."""
import json
import pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent


def number(flag):
    """"2.5" is row 2, bit 5 of the story flags; "e39" is one of the event flags after them."""
    return 1280 + int(flag[1:]) if flag[0] == "e" else int(flag.split(".")[0]) * 64 + int(flag.split(".")[1])


out = ["/* Made by tools/gen_guide.py from tools/robot/story.json. {flag, only believed when its turn has come, map it leads to when it has no flag, hint} */"]
for step in json.loads((ROOT / "tools/robot/story.json").read_text("utf8"))["guide"]:
    flag = step.get("flag")
    shy = bool(flag) and (flag.startswith("20.") or step.get("early", False))
    hint = step.get("hint")
    out.append("{%d, %d, %d, %s}," % (number(flag) if flag else -1, shy, -1 if flag else step.get("to", -1),
                                       json.dumps(hint, ensure_ascii=True) if hint else "nullptr"))
(ROOT / "src/bof3_guide_steps.inc").write_text("\n".join(out) + "\n", "utf8", newline="\n")
print(len(out) - 1, "steps")
