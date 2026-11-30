#!/usr/bin/env python3
"""Cutest Cat Picture Showdown — entry 2.

Draws an orange kitten asleep in a sage-green teacup on a saucer, with a
coral ball of yarn beside it, on a warm cream background. Pure standard
library only (zlib + struct + math): no Pillow, no external files, no
network, no randomness. The picture is fully deterministic: two runs
produce byte-identical PNG output.

Writes exactly one file: $MAKEFUN_OUTPUT_DIR/entry.png (768x768 RGB PNG).
"""

import binascii
import math
import os
import struct
import zlib

W = 768
H = 768
OUT_NAME = "entry.png"


# ---------------------------------------------------------------------------
# Canvas
# ---------------------------------------------------------------------------
class Canvas:
    def __init__(self, w, h):
        self.w = w
        self.h = h
        self.buf = bytearray(w * h * 3)

    def _idx(self, x, y):
        return (y * self.w + x) * 3

    def set_px(self, x, y, color):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = self._idx(x, y)
            self.buf[i] = color[0]
            self.buf[i + 1] = color[1]
            self.buf[i + 2] = color[2]

    def blend_px(self, x, y, color, alpha):
        """Blend color over the pixel at (x, y); alpha 0..1."""
        if 0 <= x < self.w and 0 <= y < self.h:
            i = self._idx(x, y)
            inv = 1.0 - alpha
            self.buf[i] = int(color[0] * alpha + self.buf[i] * inv)
            self.buf[i + 1] = int(color[1] * alpha + self.buf[i + 1] * inv)
            self.buf[i + 2] = int(color[2] * alpha + self.buf[i + 2] * inv)

    def vgrad(self, top, bottom):
        """Vertical gradient background, deterministic."""
        for y in range(self.h):
            t = y / (self.h - 1)
            r = int(top[0] + (bottom[0] - top[0]) * t)
            g = int(top[1] + (bottom[1] - top[1]) * t)
            b = int(top[2] + (bottom[2] - top[2]) * t)
            row = y * self.w * 3
            for x in range(self.w):
                i = row + x * 3
                self.buf[i] = r
                self.buf[i + 1] = g
                self.buf[i + 2] = b

    def ellipse(self, cx, cy, rx, ry, color, alpha=1.0):
        """Filled ellipse (scanline)."""
        x0 = max(0, int(cx - rx))
        x1 = min(self.w - 1, int(cx + rx))
        y0 = max(0, int(cy - ry))
        y1 = min(self.h - 1, int(cy + ry))
        for y in range(y0, y1 + 1):
            dy = (y - cy) / ry
            rem = 1.0 - dy * dy
            if rem < 0:
                continue
            dx = rx * math.sqrt(rem)
            xa = max(x0, int(cx - dx))
            xb = min(x1, int(cx + dx))
            for x in range(xa, xb + 1):
                if alpha >= 1.0:
                    self.set_px(x, y, color)
                else:
                    self.blend_px(x, y, color, alpha)

    def disc(self, cx, cy, r, color, alpha=1.0):
        self.ellipse(cx, cy, r, r, color, alpha)

    def poly(self, pts, color, alpha=1.0):
        """Filled polygon via scanline (pts: list of (x, y))."""
        if len(pts) < 3:
            return
        ys = [p[1] for p in pts]
        y0 = max(0, int(math.ceil(min(ys))))
        y1 = min(self.h - 1, int(math.floor(max(ys))))
        n = len(pts)
        for y in range(y0, y1 + 1):
            xs = []
            for i in range(n):
                x0, y0p = pts[i]
                x1, y1p = pts[(i + 1) % n]
                if (y0p <= y < y1p) or (y1p <= y < y0p):
                    t = (y - y0p) / (y1p - y0p)
                    xs.append(x0 + t * (x1 - x0))
            if len(xs) < 2:
                continue
            xs.sort()
            xa = max(0, int(math.ceil(xs[0])))
            xb = min(self.w - 1, int(math.floor(xs[-1])))
            for x in range(xa, xb + 1):
                if alpha >= 1.0:
                    self.set_px(x, y, color)
                else:
                    self.blend_px(x, y, color, alpha)

    def thick_line(self, x0, y0, x1, y1, width, color, alpha=1.0):
        """Line drawn as a chain of discs (round caps)."""
        length = math.hypot(x1 - x0, y1 - y0)
        steps = max(1, int(length / max(1.0, width * 0.4)))
        r = width / 2.0
        for i in range(steps + 1):
            t = i / steps
            self.disc(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, r, color, alpha)

    def arc(self, cx, cy, r, a0, a1, width, color, alpha=1.0):
        """Arc stroke; angles in radians, drawn as a chain of discs."""
        span = abs(a1 - a0)
        steps = max(2, int(span * r / max(1.0, width * 0.4)))
        for i in range(steps + 1):
            a = a0 + (a1 - a0) * i / steps
            self.disc(cx + r * math.cos(a), cy + r * math.sin(a),
                      width / 2.0, color, alpha)

    def ellipse_arc(self, cx, cy, rx, ry, a0, a1, width, color, alpha=1.0):
        """Elliptical arc stroke; angles in radians (screen coords: y down,
        so the top half of the ellipse is angles 180..360 degrees)."""
        span = abs(a1 - a0)
        steps = max(2, int(span * max(rx, ry) / max(1.0, width * 0.4)))
        for i in range(steps + 1):
            a = a0 + (a1 - a0) * i / steps
            self.disc(cx + rx * math.cos(a), cy + ry * math.sin(a),
                      width / 2.0, color, alpha)

    def bezier_chain(self, p0, p1, p2, width, color, alpha=1.0):
        """Quadratic Bezier stroke as a chain of discs."""
        steps = 40
        for i in range(steps + 1):
            t = i / steps
            x = (1 - t) * (1 - t) * p0[0] + 2 * (1 - t) * t * p1[0] + t * t * p2[0]
            y = (1 - t) * (1 - t) * p0[1] + 2 * (1 - t) * t * p1[1] + t * t * p2[1]
            self.disc(x, y, width / 2.0, color, alpha)


def lerp_color(a, b, t):
    return (int(a[0] + (b[0] - a[0]) * t),
            int(a[1] + (b[1] - a[1]) * t),
            int(a[2] + (b[2] - a[2]) * t))


# ---------------------------------------------------------------------------
# Scene
# ---------------------------------------------------------------------------
def draw(cv):
    # -- palette ------------------------------------------------------------
    cream_top = (250, 238, 216)
    cream_bot = (244, 224, 192)
    shadow = (190, 160, 120)
    saucer_light = (205, 214, 185)
    saucer_mid = (185, 196, 166)
    saucer_dark = (158, 172, 140)
    cup_body = (143, 163, 130)
    cup_dark = (122, 143, 110)
    cup_light = (168, 184, 152)
    cup_inner = (88, 106, 80)
    fur = (232, 155, 78)
    fur_light = (244, 186, 120)
    fur_cream = (248, 220, 170)
    stripe = (198, 118, 44)
    pink = (232, 138, 138)
    pink_dark = (214, 106, 106)
    eye = (107, 74, 47)
    yarn = (232, 115, 90)
    yarn_dark = (198, 88, 66)
    yarn_light = (246, 154, 130)

    # -- background ---------------------------------------------------------
    cv.vgrad(cream_top, cream_bot)

    # soft warm vignette: a few large translucent cream discs at the corners
    cv.disc(60, 60, 180, (252, 244, 228), 0.35)
    cv.disc(710, 70, 170, (252, 244, 228), 0.35)

    # -- ground shadow under the saucer ------------------------------------
    cv.ellipse(384, 622, 300, 42, shadow, 0.28)
    cv.ellipse(384, 618, 260, 32, shadow, 0.20)

    # -- saucer --------------------------------------------------------------
    cv.ellipse(384, 570, 272, 78, saucer_dark)
    cv.ellipse(384, 566, 262, 72, saucer_mid)
    cv.ellipse(384, 560, 236, 60, saucer_light)
    cv.ellipse(384, 556, 200, 48, (214, 222, 194))

    # -- teacup body ---------------------------------------------------------
    # cup silhouette: wide at the rim, narrower at the foot
    cup_poly = [(232, 316), (536, 316), (512, 500), (470, 560),
                (298, 560), (256, 500)]
    cv.poly(cup_poly, cup_body)
    # left light / right shade on the cup
    cv.poly([(232, 316), (330, 316), (312, 500), (300, 556),
             (298, 560), (256, 500)], cup_light, 0.55)
    cv.poly([(536, 316), (452, 316), (462, 500), (470, 560),
             (512, 500)], cup_dark, 0.55)
    # foot of the cup
    cv.ellipse(384, 560, 92, 18, cup_dark)
    cv.ellipse(384, 556, 84, 14, cup_body)

    # -- cup interior (dark opening the kitten sleeps in) -------------------
    cv.ellipse(384, 318, 152, 40, cup_inner)
    cv.ellipse(384, 316, 138, 32, (74, 90, 66))

    # -- cup rim edge, drawn BEFORE the kitten so the cat's head and paws
    #    sit in front of it (the rim passes behind the sleeping kitten)
    cv.ellipse_arc(384, 318, 152, 40, math.radians(0), math.radians(360),
                   9, cup_light, 0.9)

    # -- kitten: curled body inside the cup ---------------------------------
    # body blob, mostly hidden by the rim, peeking above it
    cv.ellipse(430, 330, 118, 74, fur)
    cv.ellipse(452, 322, 84, 52, fur_light, 0.85)
    # stripes on the body
    for (sx, sy, ex, ey) in [(392, 268, 428, 300), (430, 258, 452, 296),
                             (470, 264, 482, 302), (372, 296, 402, 322)]:
        cv.thick_line(sx, sy, ex, ey, 9, stripe, 0.85)
    # cream belly patch
    cv.ellipse(446, 344, 52, 30, fur_cream, 0.9)

    # -- kitten: head --------------------------------------------------------
    # ears first (behind the head)
    cv.poly([(296, 236), (322, 168), (348, 228)], fur)
    cv.poly([(306, 224), (322, 184), (336, 220)], pink)
    cv.poly([(392, 226), (424, 164), (444, 238)], fur)
    cv.poly([(404, 218), (420, 182), (432, 228)], pink)
    # head
    cv.disc(368, 268, 82, fur)
    cv.ellipse(368, 288, 66, 54, fur_light, 0.7)
    # forehead stripes
    for (sx, sy, ex, ey) in [(336, 196, 344, 222), (362, 190, 364, 218),
                             (388, 196, 382, 222)]:
        cv.thick_line(sx, sy, ex, ey, 7, stripe, 0.85)
    # closed happy eyes: gentle downward curves
    cv.arc(332, 262, 20, math.radians(15), math.radians(165), 6, eye)
    cv.arc(404, 262, 20, math.radians(15), math.radians(165), 6, eye)
    # tiny pink nose + mouth
    cv.poly([(362, 288), (376, 288), (369, 298)], pink_dark)
    cv.arc(369, 300, 10, math.radians(20), math.radians(160), 4, eye)
    # blush cheeks
    cv.disc(318, 296, 12, (238, 150, 120), 0.55)
    cv.disc(418, 296, 12, (238, 150, 120), 0.55)
    # whiskers
    for (sx, sy, ex, ey) in [(300, 292, 258, 284), (302, 300, 262, 300),
                             (436, 292, 478, 284), (434, 300, 474, 300)]:
        cv.thick_line(sx, sy, ex, ey, 3, (250, 240, 220), 0.8)

    # -- front paws tucked over the cup rim ----------------------------------
    cv.ellipse(330, 330, 30, 18, fur)
    cv.ellipse(404, 334, 30, 18, fur)
    cv.ellipse(330, 326, 22, 11, fur_light, 0.8)
    cv.ellipse(404, 330, 22, 11, fur_light, 0.8)
    # toe lines
    for (sx, sy, ex, ey) in [(322, 322, 322, 336), (338, 322, 338, 336),
                             (396, 326, 396, 340), (412, 326, 412, 340)]:
        cv.thick_line(sx, sy, ex, ey, 3, stripe, 0.7)

    # -- tail draped over the right rim, hanging down the cup's side ------
    cv.bezier_chain((498, 312), (566, 348), (546, 436), 26, fur)
    cv.bezier_chain((498, 312), (566, 348), (546, 436), 26, fur_light, 0.3)
    cv.thick_line(528, 372, 548, 398, 8, stripe, 0.8)
    cv.thick_line(540, 414, 548, 432, 8, stripe, 0.8)

    # -- handle on the right side of the cup
    cv.arc(548, 420, 52, math.radians(-75), math.radians(75), 22, cup_body)
    cv.arc(548, 420, 52, math.radians(-60), math.radians(60), 10, cup_light, 0.6)

    # -- coral ball of yarn on the saucer ------------------------------------
    cv.ellipse(598, 606, 66, 58, (120, 100, 80), 0.25)  # contact shadow
    cv.disc(596, 592, 62, yarn)
    cv.disc(578, 574, 40, yarn_light, 0.55)
    # wound strands: arcs across the ball
    cv.arc(596, 592, 52, math.radians(200), math.radians(340), 7, yarn_dark)
    cv.arc(596, 592, 40, math.radians(20), math.radians(160), 7, yarn_dark)
    cv.arc(596, 592, 28, math.radians(200), math.radians(330), 6, yarn_dark)
    cv.arc(596, 592, 58, math.radians(120), math.radians(210), 6, yarn_light, 0.8)
    cv.arc(596, 592, 46, math.radians(300), math.radians(30), 6, yarn_light, 0.7)
    # loose strand curling from the ball across the saucer
    cv.arc(540, 560, 34, math.radians(200), math.radians(340), 6, yarn_dark)
    cv.thick_line(512, 540, 478, 552, 6, yarn_dark)

    # -- tiny steam curls above the cup (the tea is warm) --------------------
    cv.arc(300, 190, 16, math.radians(200), math.radians(20), 5,
           (255, 252, 246), 0.55)
    cv.arc(470, 180, 16, math.radians(160), math.radians(340), 5,
           (255, 252, 246), 0.55)


# ---------------------------------------------------------------------------
# PNG encoding (stdlib only)
# ---------------------------------------------------------------------------
def _chunk(kind, data):
    out = struct.pack(">I", len(data)) + kind + data
    out += struct.pack(">I", binascii.crc32(kind + data) & 0xFFFFFFFF)
    return out


def write_png(cv, path):
    raw = bytearray()
    for y in range(cv.h):
        raw.append(0)  # filter: none
        start = y * cv.w * 3
        raw += cv.buf[start:start + cv.w * 3]
    ihdr = struct.pack(">IIBBBBB", cv.w, cv.h, 8, 2, 0, 0, 0)
    png = b"\x89PNG\r\n\x1a\n"
    png += _chunk(b"IHDR", ihdr)
    png += _chunk(b"IDAT", zlib.compress(bytes(raw), 9))
    png += _chunk(b"IEND", b"")
    with open(path, "wb") as f:
        f.write(png)
    return len(png)


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    out_path = os.path.join(out_dir, OUT_NAME)
    cv = Canvas(W, H)
    draw(cv)
    size = write_png(cv, out_path)
    print(f"wrote {out_path} ({W}x{H}, {size} bytes)")


if __name__ == "__main__":
    main()
