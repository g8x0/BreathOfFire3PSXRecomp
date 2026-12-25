"""The program icon and the launcher's picture.  python tools/make_art.py

The icon is its winged B on the water of the III; the picture is drawn here, in the logo's colours: its water turning in the dark, and its fire winding up out of it."""
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

ROOT = Path(__file__).resolve().parents[1]
# around the B, in pixels of docs/images/logo.png; the R starts right of it
B = [(8, 6), (24, 6), (80, 80), (140, 128), (172, 157), (197, 184), (220, 221), (239, 262), (238, 285), (222, 299), (250, 303), (283, 325),
     (305, 352), (315, 382), (314, 408), (303, 428), (304, 449), (206, 482), (100, 380), (52, 303), (100, 330), (130, 320), (60, 190), (4, 80)]


def icon(logo):
    big = 4
    mask = Image.new("L", (330 * big, 490 * big))
    ImageDraw.Draw(mask).polygon([(x * big, y * big) for x, y in B], fill=255)
    letter = logo.crop((0, 0, 330, 490))
    letter.putalpha(Image.composite(letter.getchannel("A"), Image.new("L", letter.size), mask.resize(letter.size, Image.LANCZOS)))
    side = 512
    out = Image.new("RGBA", (side, side))
    ground = Image.new("RGBA", (side, side))
    for y in range(side):                                   # deep water, lighter below
        t = y / side
        ground.paste((int(8 + 6 * t), int(34 + 74 * t), int(50 + 104 * t), 255), (0, y, side, y + 1))
    water = logo.crop((318, 464, 640, 632)).resize((side + 100, (side + 100) * 168 // 322), Image.LANCZOS)
    fade = Image.linear_gradient("L").resize(water.size).point(lambda v: min(255, v * 4))
    water.putalpha(Image.composite(water.getchannel("A"), Image.new("L", water.size), fade))
    ground.alpha_composite(water, (0, side - water.height + 24), (50, 0))
    plate = Image.new("L", (side * 2, side * 2))
    ImageDraw.Draw(plate).rounded_rectangle((8, 8, side * 2 - 9, side * 2 - 9), 190, fill=255)
    out.paste(ground, (0, 0), plate.resize((side, side), Image.LANCZOS))
    letter = letter.crop(letter.getbbox())
    height = 488
    letter = letter.resize((letter.width * height // letter.height, height), Image.LANCZOS)
    at = ((side - letter.width) // 2, (side - height) // 2)
    shade = Image.new("RGBA", out.size)
    shade.paste((0, 8, 14, 190), at, letter.getchannel("A"))
    out.alpha_composite(shade.filter(ImageFilter.GaussianBlur(12)))
    out.alpha_composite(letter, at)
    phone = Image.new("RGBA", (432, 432))                    # Android cuts its own shape out of the middle two thirds
    small = letter.resize((letter.width * 270 // letter.height, 270), Image.LANCZOS)
    phone.alpha_composite(small, ((432 - small.width) // 2, 81))
    (ROOT / "launcher/android/Resources/mipmap-xxxhdpi").mkdir(parents=True, exist_ok=True)
    phone.save(ROOT / "launcher/android/Resources/mipmap-xxxhdpi/icon_foreground.png")
    out.save(ROOT / "assets/bof3.ico", sizes=[(n, n) for n in (16, 24, 32, 48, 64, 128, 256)])
    return out



def scene():
    """1600 x 900 on the launcher's ground, empty on the left where the title goes: a whirlpool, and fire winding up out of it."""
    w, h, ground = 1600, 900, np.array([8, 26, 36], float)
    rnd = np.random.default_rng(3)
    light = np.zeros((h, w, 3))
    middle, level = 1110.0, 640.0

    def put(x, y, colour, strength):
        """Adds light at points between the pixels."""
        x0, y0 = np.floor(x).astype(int), np.floor(y).astype(int)
        fx, fy = x - x0, y - y0
        for dx, dy, part in ((0, 0, (1 - fx) * (1 - fy)), (1, 0, fx * (1 - fy)), (0, 1, (1 - fx) * fy), (1, 1, fx * fy)):
            xi, yi = x0 + dx, y0 + dy
            ok = (xi >= 0) & (xi < w) & (yi >= 0) & (yi < h)
            for c in range(3):
                np.add.at(light[:, :, c], (yi[ok], xi[ok]), (part * strength)[ok] * colour[c])

    # water: many thin currents, each a turning line that winds inwards and down
    for i in range(1500):
        t = np.linspace(0, 1, 900)
        reach = rnd.uniform(0.10, 1.0) ** 0.75
        start, far = rnd.uniform(0, 2 * np.pi), rnd.uniform(0.5, 2.4)
        r = (90 + 370 * reach) * (1 - 0.16 * t * far) + 6 * np.sin(t * rnd.uniform(3, 8) + start)
        a = start + t * far + (1 - reach) * 2.2
        depth = 46 * (1 - np.clip(r / 460, 0, 1)) ** 1.6
        x, y = middle + np.cos(a) * r, level + np.sin(a) * r * 0.27 + depth
        near = 0.55 + 0.45 * np.sin(a)
        deep = rnd.random() ** 1.3
        colour = np.array([20 + 150 * deep ** 3, 95 + 135 * deep, 190 + 60 * deep])
        put(x, y, colour, 0.075 * near * np.sin(np.pi * t) * rnd.uniform(0.3, 1.0) * (0.35 + 0.65 * reach))
    # fire: loose strands winding upwards, wider at the foot, thinning out
    for i in range(900):
        t = np.linspace(0, 1, 1100)
        start, turns = rnd.integers(0, 3) * 2 * np.pi / 3 + rnd.normal(0, 0.42), 1.7
        up = t * rnd.uniform(0.45, 1.0)
        r = (165 - 125 * up ** 0.8) * (1 + rnd.normal(0, 0.13)) + 14 * np.sin(t * rnd.uniform(2, 6) + start) * t
        a = start + up * turns * 2 * np.pi
        x, y = middle + np.cos(a) * r, level + 14 - up * 580 + np.sin(a) * r * (0.27 - 0.17 * np.clip(up * 5, 0, 1))
        heat = rnd.random()
        colour = np.array([255, 26 + 135 * heat ** 2, 10 + 40 * heat ** 3])
        put(x, y, colour, 0.13 * (0.62 + 0.38 * np.sin(a)) * np.clip(t * 9, 0, 1) * (1 - t) ** 1.3 * rnd.uniform(0.3, 1.0))
    # sparks
    for i in range(170):
        up = rnd.random() ** 0.8
        a, r = rnd.uniform(0, 2 * np.pi), (330 - 190 * up) * rnd.uniform(0.2, 1.0)
        x, y, long = middle + np.cos(a) * r, level - up * 590 + np.sin(a) * r * 0.2, rnd.uniform(3, 12)
        t = np.linspace(0, 1, 60)
        put(x + t * rnd.uniform(-4, 4), y - t * long, np.array([255, rnd.uniform(110, 210), 50]), 0.34 * rnd.uniform(0.2, 1.0) ** 2 * np.sin(np.pi * t))

    def soft(radius, strength):
        """The same light seen through haze: blurred small, for speed."""
        small = light[:h // 4 * 4].reshape(h // 4, 4, w // 4, 4, 3).mean((1, 3))
        reach = np.arange(-radius, radius + 1)
        bell = np.exp(-0.5 * (reach / (radius / 4)) ** 2)
        for axis in (0, 1):
            small = np.apply_along_axis(np.convolve, axis, small, bell / bell.sum(), "same")
        big = [np.asarray(Image.fromarray(small[:, :, c].astype(np.float32)).resize((w, h), Image.BICUBIC)) for c in range(3)]
        return np.dstack(big) * strength

    out = light + soft(14, 0.8) + soft(80, 1.5)
    out = 255 * (1 - np.exp(-out / 185))                       # bright spots round off instead of turning white
    x, y = np.meshgrid(np.arange(w), np.arange(h))
    keep = np.clip((x - 430) / 330, 0, 1) * np.clip((w - x) / 130, 0, 1) * np.clip(y / 90, 0, 1) * np.clip((h - y) / 110, 0, 1)
    keep = (keep * keep * (3 - 2 * keep))[:, :, None]
    out = np.clip(ground + out * keep, 0, 255).astype(np.uint8)
    picture = Image.fromarray(out)
    picture.save(ROOT / "launcher/scene.jpg", quality=90)
    return picture


def main():
    logo = Image.open(ROOT / "docs/images/logo.png").convert("RGBA")
    return icon(logo), scene()


if __name__ == "__main__":
    main()
