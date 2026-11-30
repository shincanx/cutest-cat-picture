"""Cutest Cat Picture Showdown entry.

Draws one original picture of a kitten asleep in a teacup, next to a ball
of yarn, and writes it to $MAKEFUN_OUTPUT_DIR/entry.png. Pure Pillow
drawing: deterministic (no randomness, no network, no input files), so two
runs produce byte-identical output.
"""

import os

from PIL import Image, ImageDraw

SIZE = 768
CREAM = (253, 243, 227)
GLOW = (255, 226, 170)
CUP = (143, 174, 139)
CUP_DARK = (110, 142, 107)
CUP_LIGHT = (178, 205, 174)
SAUCER = (226, 196, 160)
FUR = (242, 168, 92)
FUR_DARK = (214, 128, 58)
FUR_LIGHT = (252, 209, 158)
PINK = (244, 164, 164)
DARK = (62, 44, 34)
YARN = (232, 111, 102)
YARN_DARK = (198, 82, 76)
WHITE = (255, 255, 255)


def draw() -> Image.Image:
    img = Image.new("RGB", (SIZE, SIZE), CREAM)
    d = ImageDraw.Draw(img, "RGBA")

    # Soft sun glow behind the cup.
    d.ellipse([84, 84, 684, 684], fill=GLOW + (90,))
    d.ellipse([134, 134, 634, 634], fill=GLOW + (110,))

    # Tiny paw-print confetti in the corners (fixed positions).
    for cx, cy, s in [(90, 120, 1.0), (660, 110, 0.9), (110, 640, 0.9), (650, 650, 1.0)]:
        r = int(7 * s)
        d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(214, 128, 58, 70))
        for dx, dy in [(-16, -12), (0, -18), (16, -12)]:
            rr = int(4 * s)
            d.ellipse([cx + dx - rr, cy + dy - rr, cx + dx + rr, cy + dy + rr],
                      fill=(214, 128, 58, 70))

    # Saucer.
    d.ellipse([168, 560, 600, 640], fill=SAUCER)
    d.ellipse([188, 566, 580, 626], fill=(240, 216, 184))

    # Cup handle (right side).
    d.ellipse([520, 380, 640, 520], outline=CUP_DARK, width=26)

    # Cup body.
    d.polygon([(220, 380), (548, 380), (520, 580), (248, 580)], fill=CUP)
    d.ellipse([220, 360, 548, 420], fill=CUP_LIGHT)
    d.ellipse([240, 368, 528, 408], fill=(96, 84, 66))  # tea surface
    # Cup stripes.
    d.polygon([(300, 380), (330, 380), (318, 580), (296, 580)], fill=CUP_LIGHT)
    d.polygon([(420, 380), (450, 380), (452, 580), (430, 580)], fill=CUP_LIGHT)

    # Kitten ears (behind head).
    d.polygon([(268, 300), (300, 196), (348, 282)], fill=FUR)
    d.polygon([(500, 300), (468, 196), (420, 282)], fill=FUR)
    d.polygon([(286, 282), (302, 224), (330, 272)], fill=PINK)
    d.polygon([(482, 282), (466, 224), (438, 272)], fill=PINK)

    # Kitten head, peeking out of the cup.
    d.ellipse([238, 236, 530, 470], fill=FUR)
    # Forehead tabby stripes.
    for x0, x1 in [(300, 322), (344, 366), (402, 424), (446, 468)]:
        d.polygon([(x0, 248), (x1, 248), (x1 - 8, 296), (x0 - 8, 296)], fill=FUR_DARK)
    # Cheek fluff.
    d.ellipse([238, 360, 320, 440], fill=FUR_LIGHT)
    d.ellipse([448, 360, 530, 440], fill=FUR_LIGHT)

    # Closed happy eyes (curved lashes) and sleepy smile.
    d.arc([292, 330, 348, 372], start=200, end=340, fill=DARK, width=6)
    d.arc([420, 330, 476, 372], start=200, end=340, fill=DARK, width=6)
    d.polygon([(372, 396), (396, 396), (384, 412)], fill=PINK)
    d.arc([352, 408, 384, 436], start=20, end=160, fill=DARK, width=5)
    d.arc([384, 408, 416, 436], start=20, end=160, fill=DARK, width=5)
    # Whiskers.
    for y0, y1 in [(392, 380), (408, 408), (424, 432)]:
        d.line([(268, y0), (336, y1)], fill=DARK, width=3)
        d.line([(500, y0), (432, y1)], fill=DARK, width=3)

    # Paws draped over the cup rim, lowered so they read as paws on the rim
    # rather than cheek spots; pink toe-bean dots finish the gesture.
    d.ellipse([252, 412, 330, 466], fill=FUR)
    d.ellipse([438, 412, 516, 466], fill=FUR)
    d.ellipse([268, 412, 314, 446], fill=FUR_LIGHT)
    d.ellipse([454, 412, 500, 446], fill=FUR_LIGHT)
    for x in (286, 300, 468, 482):
        d.line([(x, 428), (x, 446)], fill=FUR_DARK, width=3)
    d.ellipse([286, 440, 300, 452], fill=PINK)
    d.ellipse([468, 440, 482, 452], fill=PINK)

    # Yarn ball, bottom right, with a loose thread curling to the cup.
    d.arc([470, 560, 700, 700], start=250, end=90, fill=YARN_DARK, width=5)
    d.ellipse([560, 596, 700, 700], fill=YARN)
    for k in range(5):
        y = 612 + k * 16
        d.arc([560, y - 14, 700, y + 14], start=180, end=360, fill=YARN_DARK, width=4)
    d.arc([560, 596, 700, 700], start=90, end=200, fill=YARN_DARK, width=4)

    return img


def main() -> None:
    img = draw()
    assert img.size[0] <= 1024 and img.size[1] <= 1024, "image too large"
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, "entry.png")
    img.save(path, format="PNG")
    size = os.path.getsize(path)
    assert size <= 1048576, f"entry.png is {size} bytes, gate is <= 1 MiB"


if __name__ == "__main__":
    main()
