"""Put a save file made on another PlayStation or emulator on a memory card for testing.

    python tools/robot/card.py SAVE.PSV [SAVE2.mcs ...] --out CARDS/card1.mcd

Reads .PSV (PS3 export), .mcs and .psx/.mcb single saves. The card is game data: keep it outside the repo.
"""
import argparse
from pathlib import Path


def one(path):
    """The directory name and the raw blocks of a single-save file."""
    d = Path(path).read_bytes()
    if d[:4] == b"\0VSP":
        return d[0x64:0x78].split(b"\0")[0], d[0x84:]
    if d[:1] == b"Q":                                   # .mcs: a directory frame, then the blocks
        return d[0x0A:0x1E].split(b"\0")[0], d[0x80:]
    if d[0x36:0x38] == b"SC":                           # .psx/.mcb
        return d[:0x14].split(b"\0")[0], d[0x36:]
    raise SystemExit(f"{path}: not a save file this tool knows")


def frame(data):
    data = bytes(data).ljust(127, b"\0")[:127]
    x = 0
    for b in data:
        x ^= b
    return data + bytes([x])


def build(files):
    card = bytearray(b"\0" * 0x20000)
    directory = [frame(b"MC")] + [frame(b"\xA0\0\0\0\0\0\0\0\xFF\xFF")] * 15 + [frame(b"\xFF\xFF\xFF\xFF\0\0\0\0\xFF\xFF")] * 20
    block = 1
    names = set()
    for path in files:
        name, data = one(path)
        while name in names:                            # the same slot twice: use the next one
            name = name[:-1] + bytes([name[-1] + 1])
        names.add(name)
        count = -(-len(data) // 0x2000)
        for n in range(count):
            use = 0x51 if n == 0 else 0x53 if n == count - 1 else 0x52
            link = 0xFFFF if n == count - 1 else block
            directory[block] = frame(bytes([use, 0, 0, 0]) + (len(data) if n == 0 else 0).to_bytes(4, "little") +
                                     link.to_bytes(2, "little") + (name if n == 0 else b""))
            part = data[n * 0x2000:(n + 1) * 0x2000]
            card[block * 0x2000:block * 0x2000 + len(part)] = part
            block += 1
    card[:0x80 * len(directory)] = b"".join(directory)
    card[0x1F80:0x2000] = frame(b"MC")
    return bytes(card)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("saves", nargs="+")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    Path(a.out).write_bytes(build(a.saves))
    print(a.out)
