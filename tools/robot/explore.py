"""Play on without being told how: talk to everyone, take every way out, and notice when the story moves.

A step of the story shows as a changed story flag, so nothing here needs to know the plot. Each step is saved as a
state named after how many came before it, and a later run can start from any of them.
"""
from __future__ import annotations

import json
import random
import time

from bof3 import SAVE, Stuck


class Explorer:
    def __init__(self, game, name="story", seed=1, log=print):
        self.g, self.name, self.log, self.random = game, name, log, random.Random(seed)
        self.tried, self.visits, self.links, self.steps = {}, {}, {}, []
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
        self.steps.append(dict(frame=s["frame"], area=s["area"], scenario=s["scenario"], flags=changed, why=why))
        self.log(f"[{time.time() - self.start:4.0f}s] story {s['scenario']} flags "
                 f"{['%d.%d' % (f // 64, f % 64) if f < 1280 else 'e%d' % (f - 1280) for f in changed]} "
                 f"area {s['area']} at {s['x']},{s['y']} frame {s['frame']}: {why}")
        return True

    def options(self):
        g, area = self.g, self.g.u16(0x80143F00)
        reach = g.reach()
        x, y = g.spot()
        out = []
        for p in g.people():
            if p["slot"] >= 30 or p["talk"] == 0xFFFF:
                continue
            if any((round(p["x"]) + dx, round(p["y"]) + dy) in reach
                   for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1), (2, 0), (-2, 0), (0, 2), (0, -2))):
                thing = 200 if p["flags"] & 0x40 else 0
                key = area, "talk", p["script"], p["talk"], thing
                if thing and key in self.tried:      # beds, books and shelves say the same thing every time
                    continue
                out.append((self.tried.get(key, 0) * 1000 + thing + abs(p["x"] - x) + abs(p["y"] - y), key, p))
        for n, e in enumerate(g.exits()):
            back = ((1, 0), (-1, 0)) if e["tall"] else ((0, 1), (0, -1))
            if any((c[0] + dx, c[1] + dy) in reach for c in e["cells"] for dx, dy in (*back, (0, 0))):
                key = area, "exit", n
                far = min(abs(c[0] - x) + abs(c[1] - y) for c in e["cells"])
                out.append((self.tried.get(key, 0) * 1000 + 300 + 120 * self.visits.get((e["to"], e["x"] // 8, e["y"] // 8), 0) + far, key, e))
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
        if not choices or choices[0][0] > 2000:      # out of ideas: perhaps something it bumped into has gone
            g.walls.pop(area, None)
            g.bumps.clear()
            choices = self.options()
        if not choices:
            raise Stuck(f"nothing to do here: {g.state()}")
        _, key, what = choices[0]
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
            moved, key = self.turn()
            if moved:
                self.g.save(self.name)
        (self.g.work / f"{self.name}.json").write_text(json.dumps(dict(steps=self.steps, links=self.links), indent=1))
