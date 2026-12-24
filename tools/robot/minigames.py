"""The games inside the game that cannot be passed by pressing CROSS. Each looks at the game's own counters and
presses at the right moment. `play(game)` returns True when one was on."""

FLAGS = 0x801448D8 + 0x5B0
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


def bell(g):
    """The bell in the manor garden calls the guard away from the dog's yard. Ryu or Teepo can hit it."""
    from bof3 import WAYS
    for _ in range(4):
        if g.leader() in (0, 3):
            break
        g.switch()
    for spot, way in (((69, 63), (0, -1)), ((70, 62), (-1, 0))):
        if g.go(spot):
            g.step(4, *WAYS[way])
            g.step(8)
            g.tap("TRIANGLE", 4, 40)
            if not g.state()["free"]:
                return


# Two guards in the manor garden never move and always turn the party back: ways round them.
POSTS = {(x, y) for x in range(36, 41) for y in (75, 76)} | {(x, y) for x in (52, 53) for y in (76, 77)}


def guarded(g):
    return g.u16(0x80143F00) == 26 and g.u8(0x80146870) == 2


def blind(g, on):
    """The other guards look about in turn. A cheat, like the one for battles: they see nothing while the robot walks
    (story flag 2.63, which the game sets itself once the sneaking is over)."""
    at = FLAGS + 2 * 8 + 7
    was = g.u8(at)
    g.w8(at, was | 0x80 if on else was & 0x7F)
    return was >> 7


# (area, scenario, step of the scene, parts of that step) -> who plays it
GAMES = {(8, 1, 6): ((18, 19), chop)}


def play(g):
    s = g.state()
    found = GAMES.get((s["area"], s["scenario"], s["scene"][3]))
    if not found or s["scene"][4] not in found[0]:
        return False
    found[1](g)
    return True
