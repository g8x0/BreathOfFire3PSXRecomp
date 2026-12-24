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


# Light beams at the top of Momo's tower throw the party back; the last column is free.
TRAPS = {48: {(x, y) for x in range(97, 107) for y in (13, 17, 21)}}


def guarded(g):
    return g.u16(0x80143F00) == 26 and g.u8(0x80146870) == 2


def blind(g, on):
    """The other guards look about in turn. A cheat, like the one for battles: they see nothing while the robot walks
    (story flag 2.63, which the game sets itself once the sneaking is over)."""
    at = FLAGS + 2 * 8 + 7
    was = g.u8(at)
    g.w8(at, was | 0x80 if on else was & 0x7F)
    return was >> 7


def turn(g, way):
    """Face a way without taking a step."""
    from bof3 import WAYS
    if g.u8(0x80145E98) != {(0, -1): 1, (1, 0): 3, (0, 1): 5, (-1, 0): 7}[way]:
        g.step(3, *WAYS[way])
    g.step(4)


def use(g, spot, way, button="CROSS"):
    """Stand on a cell, face a way and press: CROSS looks or talks, TRIANGLE is the leader's own action."""
    from bof3 import WAYS
    if not g.go(spot):
        return False
    g.step(4, *WAYS[way])
    g.step(6)
    g.tap(button, 4, 30)
    if not g.state()["free"]:
        g.play_on(6000)
    return True


def gate(g):
    """Momo's tower: of the four levers only the first and the third may be down. Leaving the room resets them."""
    for bit, y in ((8, 2), (10, 8)):
        if not g.u8(FLAGS + 4 * 8 + bit // 8) >> bit % 8 & 1:
            use(g, (70, y), (-1, 0))


def platforms(g):
    """Momo's tower: Nina's wind on the first switch, once, joins the ledges."""
    if g.u8(VARS + 3) == 0x22:
        use(g, (55, 10), (-1, 0), "TRIANGLE")
        g.step(240)
    if g.u8(VARS + 3) & 0x33 == 0:
        use(g, (55, 8), (-1, 0), "TRIANGLE")
        g.step(240)


def lift(g):
    """Momo's tower: a platform that flies as far as Nina's wind has wound it up. Two gusts and six lead to chests,
    eight to the way out."""
    from bof3 import WAYS
    def ride(spot):
        g.go(spot)
        for _ in range(6):
            if g.play_on(1500):
                return
    if (8, 3) not in g.reach():
        ride((23, 13))
    if not g.go((8, 3)):
        return
    for _ in range(20):
        if g.u8(0x8014686B) >= 8:
            break
        g.step(3, *WAYS[(0, -1)])
        g.step(4)
        g.tap("TRIANGLE", 5, 70)
    ride((12, 6))
    g.leave(next(e for e in g.exits() if (e["x"], e["y"]) == (71, 43)))


def beams(g):
    """The top of Momo's tower: Nina's wind on the crystal swaps two light beams for one and back."""
    for spot, way, on in (((102, 23), -1, True), ((102, 18), 1, False), ((102, 15), 1, True)):
        for _ in range(3):
            if bool(g.u8(FLAGS + 161) & 0x20) == on:
                break
            g.go(spot)
            turn(g, (0, way))
            g.tap("TRIANGLE", 5, 150)
    g.leave(next(e for e in g.exits() if (e["x"], e["y"]) == (132, 19)))


def climb(g):
    (beams if (102, 28) in g.reach() else lift)(g)


# (area, scenario, step of the scene, parts of that step) -> who plays it
GAMES = {(8, 1, 6): ((18, 19), chop)}


def play(g):
    s = g.state()
    found = GAMES.get((s["area"], s["scenario"], s["scene"][3]))
    if not found or s["scene"][4] not in found[0]:
        return False
    found[1](g)
    return True
