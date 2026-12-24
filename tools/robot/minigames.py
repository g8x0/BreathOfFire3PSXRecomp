"""The games inside the game that cannot be passed by pressing CROSS. Each looks at the game's own counters and
presses at the right moment. `play(game)` returns True when one was on."""

VARS = 0x80146864       # the small numbers a scene keeps for itself


def chop(g):
    """Bunyan's wood: Teepo throws a log, Ryu has to hit it in the air. 16 of them in 30 seconds."""
    for _ in range(1500):
        swung, thrown, count = g.read(VARS + 1, 3)
        if count & 0x80:
            g.step(4)
            return
        if thrown == 2 and swung == 0:
            g.tap("TRIANGLE", 3, 1)
        else:
            g.step(1)


# (area, scenario, step of the scene, parts of that step) -> who plays it
GAMES = {(8, 1, 6): ((18, 19), chop)}


def play(g):
    s = g.state()
    found = GAMES.get((s["area"], s["scenario"], s["scene"][3]))
    if not found or s["scene"][4] not in found[0]:
        return False
    found[1](g)
    return True
