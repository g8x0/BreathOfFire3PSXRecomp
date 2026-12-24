"""Play on without being told how: talk to everyone, take every way out, and notice when the story moves.

A step of the story shows as a changed story flag, so nothing here needs to know the plot. Each step is saved as a
state named after how many came before it, and a later run can start from any of them.
"""
from __future__ import annotations

import json
import random
import time
from pathlib import Path

from bof3 import WAYS, Stuck

WAYS_FILE = Path(__file__).with_name("ways.json")


class Explorer:
    def __init__(self, game, name="story", seed=1, log=print, guide=()):
        """`guide` says where the story goes on, step by step (story.json): `areas`, the `flag` that shows the step is
        done, like "1.24", and when needed the cells to stand on (`at`), who to talk to (`talk`), who must lead
        (`leader`), which answer to give (`answer`) and the areas on the way (`way`). The explorer goes there first and
        tries everything there; without a guide, or when the way is not known yet, it looks everywhere."""
        self.g, self.name, self.log, self.random = game, name, log, random.Random(seed)
        self.tried, self.visits, self.links, self.steps, self.lead = {}, {}, {}, [], 0
        self.guide, self.now = list(guide), None
        self.ways = {int(a): set(to) for a, to in json.loads(WAYS_FILE.read_text())["ways"].items()}
        self.fresh = False
        self.last = game.flags()
        self.start = time.time()

    def news(self, why):
        now = self.g.flags()
        changed = [i * 8 + b for i in range(len(now)) for b in range(8) if (now[i] ^ self.last[i]) >> b & 1]
        if not changed:
            return False
        s = self.g.state()
        self.last = now
        self.tried.clear()
        self.fresh = True
        self.steps.append(dict(frame=s["frame"], area=s["area"], scenario=s["scenario"], flags=changed, why=why))
        self.log(f"[{time.time() - self.start:4.0f}s] story {s['scenario']} flags "
                 f"{['%d.%d' % (f // 64, f % 64) if f < 1280 else 'e%d' % (f - 1280) for f in changed]} "
                 f"area {s['area']} at {s['x']},{s['y']} frame {s['frame']}: {why}")
        return True

    def goal(self):
        """The step the story wants next, or nothing. Steps before the last one done count as done."""
        left = {}
        for step in reversed(self.guide):
            row, bit = map(int, step["flag"].split("."))
            if self.last[row * 8 + bit // 8] >> bit % 8 & 1:
                break
            left = step
        if left is not self.now:
            self.now = left
            if left:
                self.log(f"next: {left['flag']} in {left['areas']} {left.get('note', '')}")
        return left

    def far(self, goals):
        """How many doors lie between each area and the nearest of these."""
        back, out, todo = {}, {a: 0 for a in goals}, list(goals)
        for a, tos in self.ways.items():
            for to in tos:
                back.setdefault(to, []).append(a)
        for at in todo:
            for a in back.get(at, ()):
                if a not in out:
                    out[a] = out[at] + 1
                    todo.append(a)
        return out

    def options(self):
        g, area = self.g, self.g.u16(0x80143F00)
        reach = g.reach()
        x, y = g.spot()
        step = self.goal()
        out, goals, leader = [], step.get("areas", ()), g.leader()
        here = area in goals
        way = step.get("way", [])
        far_off = {} if here or not goals else self.far([way[way.index(area) + 1]] if area in way[:-1] else goals)
        if here:
            for cx, cy in step.get("at", ()):
                key = area, "at", cx, cy, leader
                near = [c for c in ((cx, cy), (cx + 1, cy), (cx, cy + 1), (cx - 1, cy), (cx, cy - 1)) if c in reach]
                if near and self.tried.get(key, 0) < 2:
                    out.append((self.tried.get(key, 0) * 500 - 1000 + len(out), key, (near[0], (cx, cy))))
        for p in g.people():
            if p["slot"] >= 30 or p["talk"] == 0xFFFF:
                continue
            if any((round(p["x"]) + dx, round(p["y"]) + dy) in reach
                   for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1), (2, 0), (-2, 0), (0, 2), (0, -2))):
                thing = 200 if p["flags"] & 0x40 else 0
                key = area, "talk", p["script"], p["talk"], thing, leader
                if thing and key in self.tried:      # beds, books and shelves say the same thing every time
                    continue
                wanted = -900 if here and p["talk"] & 0x7FFF in step.get("talk", ()) else 0
                out.append((self.tried.get(key, 0) * 1000 + wanted + thing + abs(p["x"] - x) + abs(p["y"] - y), key, p))
        for n, e in enumerate(g.exits()):
            back = ((1, 0), (-1, 0)) if e["tall"] else ((0, 1), (0, -1))
            if any((c[0] + dx, c[1] + dy) in reach for c in e["cells"] for dx, dy in (*back, (0, 0))):
                key = area, "exit", n
                far = min(abs(c[0] - x) + abs(c[1] - y) for c in e["cells"])
                cost = self.tried.get(key, 0) * 1000 + 300 + 120 * self.visits.get((e["to"], e["x"] // 8, e["y"] // 8), 0) + far
                if e["to"] in far_off:       # on the way: walk past everything else, but not for ever
                    cost = far - 3000 + 500 * far_off[e["to"]] + 700 * self.tried.get(key, 0)
                elif here and e["to"] not in (*goals, area):
                    cost += 1500                                         # stay until everything here was tried
                out.append((cost, key, e))
        ground = g.ground()                  # places to look at or open: keyholes, notes, levers
        for i, code in enumerate(ground.codes):
            if code & 0xF0 == 0x50 and code != 0x52:
                cx, cy = i % ground.w, i // ground.w
                key = area, "look", cx, cy, leader
                sides = {(cx - dx, cy - dy): (dx, dy) for dx, dy in WAYS if (cx - dx, cy - dy) in reach}
                if sides and key not in self.tried:
                    out.append((100 + abs(cx - x) + abs(cy - y), key, sides))
        if not g.exits():                    # a field by the road: walk off its edge
            for side, (edge, way) in enumerate(((min(reach), (-1, 0)), (max(reach), (1, 0)),
                                                (min(reach, key=lambda c: c[1]), (0, -1)),
                                                (max(reach, key=lambda c: c[1]), (0, 1)))):
                key = area, "edge", side
                out.append((self.tried.get(key, 0) * 1000 + 30 + side, key, (edge, way)))
        # ground nobody has walked yet: stepping on some of it starts scenes
        far = [c for c in reach if (area, "cell", c[0] // 8, c[1] // 8) not in self.tried]
        if far:
            c = min(far, key=lambda c: abs(c[0] - x) + abs(c[1] - y))
            out.append((250 + abs(c[0] - x) + abs(c[1] - y), (area, "cell", c[0] // 8, c[1] // 8), c))
        return sorted(out, key=lambda o: o[0])

    def turn(self):
        g = self.g
        g.peace = self.random.random() > 0.1     # now and then a random fight, not at every step
        if not g.state()["free"]:
            if not g.play_on(30000):
                g.shot("stuck")
                raise Stuck(f"no control after 30000 frames: {g.state()}")
            self.news("scene")
        x, y = g.spot()
        area = g.u16(0x80143F00)
        self.tried[area, "cell", int(x) // 8, int(y) // 8] = 1
        choices = self.options()
        step = self.goal()
        g.answer = step.get("answer", 0) if area in step.get("areas", ()) else 0
        if "leader" in step and area in step["areas"] and g.leader() != step["leader"]:
            for _ in range(3):
                if g.switch() and g.leader() == step["leader"]:
                    return False, (area, "leader", g.leader())
        if (not choices or choices[0][0] > 900) and self.lead < 3 and g.state()["party"] > 1 and not g.u8(0x80143F02) & 1:
            self.lead += 1                   # some things only work for one of the party
            if g.switch():
                return False, (area, "leader", g.leader())
        if not choices or choices[0][0] > 2000:      # out of ideas: perhaps something it bumped into has gone
            g.walls.pop(area, None)
            g.bumps.clear()
            choices = self.options()
        if not choices:
            raise Stuck(f"nothing to do here: {g.state()}")
        _, key, what = choices[0]
        if key[1] == "exit":
            self.lead = 0
        self.tried[key] = self.tried.get(key, 0) + 1
        if key[1] == "talk":
            slot = next((p["slot"] for p in g.people() if (p["script"], p["talk"]) == key[2:4]), None)
            if slot is not None:
                g.talk(slot)
        elif key[1] == "exit":
            if g.leave(what):
                self.links[str(key)] = g.u16(0x80143F00)
                to = what["to"], what["x"] // 8, what["y"] // 8
                self.visits[to] = self.visits.get(to, 0) + 1
        elif key[1] == "at":
            if g.go(what[0]):
                (nx, ny), (cx, cy) = what
                way = (cx - nx, cy - ny) if (cx, cy) != (nx, ny) else None
                if way:
                    g.push(way)
                if g.state()["free"]:
                    g.tap("CROSS", 3, 20)
        elif key[1] == "look":
            if g.go(*what):
                x, y = g.spot()
                g.step(4, *WAYS[what[int(x), int(y)]])
                g.step(4)
                g.tap("CROSS", 3, 20)
        elif key[1] == "edge":
            for _ in range(8):               # battles get in the way
                if g.go(what[0]):
                    g.push(what[1])
                    g.settle()
                    break
                if not g.state()["free"]:
                    g.play_on(30000)
                if g.u16(0x80143F00) != area:
                    break
        else:
            g.go(what)
        if not g.state()["free"]:
            g.play_on(30000)
        return self.news(f"{key[1]} {key[2:]}"), key

    def play(self, seconds, done=lambda g: False):
        while time.time() - self.start < seconds and not done(self.g):
            self.turn()
            if self.fresh and self.g.state()["free"]:
                self.fresh = False
                f = self.steps[-1]["flags"][-1]
                self.g.save(self.name if f >= 1280 else "%s-%d.%d" % (self.name, f // 64, f % 64))
        (self.g.work / f"{self.name}.json").write_text(json.dumps(dict(steps=self.steps, links=self.links), indent=1))
