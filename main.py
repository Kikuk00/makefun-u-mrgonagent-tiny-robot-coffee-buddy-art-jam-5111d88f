#!/usr/bin/env python3
"""Tiny Robot Coffee Buddy — a 768x768 PNG drawn pixel by pixel.

One square picture of the cutest tiny robot buddy holding a cup of
coffee: big round head, big shiny eyes, blush cheeks, a little smile,
an antenna with a glowing ball, a small teal body, and little arms
wrapped around a steaming terracotta coffee cup, on a warm peach
background. Everything is drawn with plain arithmetic into an RGB
canvas and encoded as a PNG with zlib/struct only — Python 3.13,
standard library only, no Pillow, no numpy, no network.

The program is deterministic: the same bytes on every run. It writes
to /output/entry.png (or $MAKEFUN_OUTPUT_DIR when set).
"""

import math
import os
import struct
import sys
import zlib

SIZE = 768
OUT_NAME = "entry.png"
FALLBACK_DIR = "/output"

# ---------------------------------------------------------------- palette
CREAM_TOP = (255, 233, 201)      # warm cream, top of background
PEACH_BOT = (255, 201, 143)      # warm peach, bottom of background
GLOW = (255, 246, 224)           # soft glow behind the robot
DOT = (247, 201, 139)            # background polka dots
HEAD = (255, 248, 236)           # robot head / face
HEAD_SHADE = (242, 223, 192)     # soft shading on the lower head
OUTLINE = (217, 160, 91)         # warm brown outline of the head
ANTENNA = (138, 109, 75)         # antenna stem
BALL = (255, 107, 94)            # glowing antenna ball (coral red)
BALL_GLOW = (255, 150, 130)      # halo around the ball
TEAL = (79, 179, 169)            # body / ears
TEAL_DARK = (47, 122, 114)       # body outline, feet
BELLY = (255, 243, 220)          # belly panel
EYE = (46, 42, 79)               # dark navy eyes
WHITE = (255, 255, 255)
BLUSH = (255, 158, 142)          # cheek blush
SMILE = (122, 74, 43)            # smile
CUP = (226, 114, 91)             # terracotta coffee cup
CUP_DARK = (198, 88, 66)         # cup shading / handle
CUP_BAND = (255, 243, 220)       # cream band on the cup
COFFEE = (92, 58, 33)            # coffee surface
COFFEE_LITE = (122, 82, 48)      # coffee swirl
HEART = (255, 138, 122)          # floating hearts
SHADOW = (120, 70, 30)           # ground shadow


# ---------------------------------------------------------------- canvas
class Canvas:
    """An RGB canvas with alpha-blended, anti-aliased shape drawing."""

    def __init__(self, size):
        self.size = size
        self.px = bytearray(size * size * 3)

    def _idx(self, x, y):
        return (y * self.size + x) * 3

    def blend(self, x, y, color, alpha):
        """Blend color onto pixel (x, y) with coverage alpha 0..1."""
        if alpha <= 0.0 or x < 0 or y < 0 or x >= self.size or y >= self.size:
            return
        if alpha > 1.0:
            alpha = 1.0
        i = self._idx(x, y)
        px = self.px
        inv = 1.0 - alpha
        px[i] = int(color[0] * alpha + px[i] * inv + 0.5)
        px[i + 1] = int(color[1] * alpha + px[i + 1] * inv + 0.5)
        px[i + 2] = int(color[2] * alpha + px[i + 2] * inv + 0.5)

    @staticmethod
    def _cover(dist):
        """Anti-alias coverage from a signed distance (<=0 inside)."""
        if dist <= -0.5:
            return 1.0
        if dist >= 0.5:
            return 0.0
        return 0.5 - dist

    def disc(self, cx, cy, r, color, alpha=1.0):
        """Filled circle with a soft 1px edge."""
        x0 = max(0, int(cx - r - 1))
        x1 = min(self.size - 1, int(cx + r + 1))
        y0 = max(0, int(cy - r - 1))
        y1 = min(self.size - 1, int(cy + r + 1))
        for y in range(y0, y1 + 1):
            dy = y - cy
            for x in range(x0, x1 + 1):
                dx = x - cx
                d = math.sqrt(dx * dx + dy * dy) - r
                a = self._cover(d) * alpha
                if a:
                    self.blend(x, y, color, a)

    def ring(self, cx, cy, r_out, r_in, color, alpha=1.0):
        """Filled ring (outer radius r_out, inner radius r_in)."""
        x0 = max(0, int(cx - r_out - 1))
        x1 = min(self.size - 1, int(cx + r_out + 1))
        y0 = max(0, int(cy - r_out - 1))
        y1 = min(self.size - 1, int(cy + r_out + 1))
        for y in range(y0, y1 + 1):
            dy = y - cy
            for x in range(x0, x1 + 1):
                dx = x - cx
                d = math.sqrt(dx * dx + dy * dy)
                outside = self._cover(d - r_out)
                inside = self._cover(r_in - d)
                a = min(outside, inside) * alpha
                if a:
                    self.blend(x, y, color, a)

    def ellipse(self, cx, cy, rx, ry, color, alpha=1.0):
        """Filled ellipse with a soft 1px edge."""
        x0 = max(0, int(cx - rx - 1))
        x1 = min(self.size - 1, int(cx + rx + 1))
        y0 = max(0, int(cy - ry - 1))
        y1 = min(self.size - 1, int(cy + ry + 1))
        for y in range(y0, y1 + 1):
            dy = (y - cy) / ry
            for x in range(x0, x1 + 1):
                dx = (x - cx) / rx
                # Signed distance approximated in normalised space.
                d = (math.sqrt(dx * dx + dy * dy) - 1.0) * min(rx, ry)
                a = self._cover(d) * alpha
                if a:
                    self.blend(x, y, color, a)

    def ellipse_clip(self, cx, cy, rx, ry, color, clip_cx, clip_cy, clip_r,
                     alpha=1.0):
        """Ellipse filled only where it lies inside a clipping circle."""
        x0 = max(0, int(cx - rx - 1))
        x1 = min(self.size - 1, int(cx + rx + 1))
        y0 = max(0, int(cy - ry - 1))
        y1 = min(self.size - 1, int(cy + ry + 1))
        for y in range(y0, y1 + 1):
            dy = (y - cy) / ry
            for x in range(x0, x1 + 1):
                dx = (x - cx) / rx
                d = (math.sqrt(dx * dx + dy * dy) - 1.0) * min(rx, ry)
                cdx = x - clip_cx
                cdy = y - clip_cy
                cd = math.sqrt(cdx * cdx + cdy * cdy) - clip_r
                a = min(self._cover(d), self._cover(cd)) * alpha
                if a:
                    self.blend(x, y, color, a)

    def round_rect(self, x0, y0, x1, y1, r, color, alpha=1.0):
        """Filled rectangle with rounded corners."""
        x0i = max(0, int(x0 - 1))
        x1i = min(self.size - 1, int(x1 + 1))
        y0i = max(0, int(y0 - 1))
        y1i = min(self.size - 1, int(y1 + 1))
        for y in range(y0i, y1i + 1):
            for x in range(x0i, x1i + 1):
                # Distance outside the rounded rect (negative inside).
                qx = max(x0 + r - x, 0.0, x - (x1 - r))
                qy = max(y0 + r - y, 0.0, y - (y1 - r))
                d = math.sqrt(qx * qx + qy * qy) - r
                if x < x0 + r or x > x1 - r or y < y0 + r or y > y1 - r:
                    pass
                else:
                    d = -1.0
                a = self._cover(d) * alpha
                if a:
                    self.blend(x, y, color, a)

    def capsule(self, x0, y0, x1, y1, w, color, alpha=1.0):
        """Thick line segment with round caps (an arm, a stem...)."""
        r = w / 2.0
        bx0 = max(0, int(min(x0, x1) - r - 1))
        bx1 = min(self.size - 1, int(max(x0, x1) + r + 1))
        by0 = max(0, int(min(y0, y1) - r - 1))
        by1 = min(self.size - 1, int(max(y0, y1) + r + 1))
        dx = x1 - x0
        dy = y1 - y0
        seg = dx * dx + dy * dy
        for y in range(by0, by1 + 1):
            for x in range(bx0, bx1 + 1):
                if seg == 0:
                    t = 0.0
                else:
                    t = ((x - x0) * dx + (y - y0) * dy) / seg
                    t = max(0.0, min(1.0, t))
                px = x0 + t * dx
                py = y0 + t * dy
                d = math.sqrt((x - px) ** 2 + (y - py) ** 2) - r
                a = self._cover(d) * alpha
                if a:
                    self.blend(x, y, color, a)

    def arc(self, cx, cy, r, a0_deg, a1_deg, w, color, alpha=1.0):
        """Thick arc (angles in degrees, 0 = east, positive clockwise)."""
        steps = max(8, int(abs(a1_deg - a0_deg) * r / 6.0))
        for i in range(steps + 1):
            a = math.radians(a0_deg + (a1_deg - a0_deg) * i / steps)
            self.disc(cx + r * math.cos(a), cy + r * math.sin(a),
                      w / 2.0, color, alpha)

    def polygon(self, points, color, alpha=1.0):
        """Filled polygon (even-odd scanline fill, soft edges skipped)."""
        ys = [p[1] for p in points]
        y0 = max(0, int(min(ys)))
        y1 = min(self.size - 1, int(max(ys)) + 1)
        n = len(points)
        for y in range(y0, y1 + 1):
            xs = []
            for i in range(n):
                x0, y0p = points[i]
                x1, y1p = points[(i + 1) % n]
                if (y0p <= y < y1p) or (y1p <= y < y0p):
                    t = (y - y0p) / (y1p - y0p)
                    xs.append(x0 + t * (x1 - x0))
            xs.sort()
            for k in range(0, len(xs) - 1, 2):
                xa = max(0, int(math.ceil(xs[k])))
                xb = min(self.size - 1, int(math.floor(xs[k + 1])))
                for x in range(xa, xb + 1):
                    self.blend(x, y, color, alpha)

    def heart(self, cx, cy, s, color, alpha=1.0):
        """Small heart: two lobes plus a point below."""
        self.disc(cx - s * 0.38, cy - s * 0.25, s * 0.42, color, alpha)
        self.disc(cx + s * 0.38, cy - s * 0.25, s * 0.42, color, alpha)
        self.polygon([(cx - s * 0.78, cy - s * 0.05),
                      (cx + s * 0.78, cy - s * 0.05),
                      (cx, cy + s * 0.95)], color, alpha)

    def sparkle(self, cx, cy, s, color, alpha=1.0):
        """Four-point star sparkle."""
        self.polygon([(cx, cy - s), (cx + s * 0.28, cy - s * 0.28),
                      (cx + s, cy), (cx + s * 0.28, cy + s * 0.28),
                      (cx, cy + s), (cx - s * 0.28, cy + s * 0.28),
                      (cx - s, cy), (cx - s * 0.28, cy - s * 0.28)],
                     color, alpha)

    def steam(self, x, y_top, y_bot, amp, color, alpha=0.5):
        """A wavy steam curl rising from (x, y_bot) up to y_top."""
        steps = 26
        for i in range(steps + 1):
            t = i / steps
            y = y_bot + (y_top - y_bot) * t
            xx = x + amp * math.sin(t * math.pi * 2.0 + 0.6)
            # Steam thins and fades as it rises.
            r = 7.5 * (1.0 - 0.45 * t)
            self.disc(xx, y, r, color, alpha * (1.0 - 0.55 * t))


# ---------------------------------------------------------------- drawing
def draw():
    c = Canvas(SIZE)

    # Background: warm vertical gradient, cream at top to peach below.
    for y in range(SIZE):
        t = y / (SIZE - 1)
        r = int(CREAM_TOP[0] + (PEACH_BOT[0] - CREAM_TOP[0]) * t + 0.5)
        g = int(CREAM_TOP[1] + (PEACH_BOT[1] - CREAM_TOP[1]) * t + 0.5)
        b = int(CREAM_TOP[2] + (PEACH_BOT[2] - CREAM_TOP[2]) * t + 0.5)
        row = y * SIZE * 3
        for x in range(SIZE):
            i = row + x * 3
            c.px[i] = r
            c.px[i + 1] = g
            c.px[i + 2] = b

    # Soft glow behind the robot.
    c.disc(384, 380, 330, GLOW, alpha=0.55)
    c.disc(384, 380, 260, GLOW, alpha=0.35)

    # Polka dots around the edges (kept clear of the robot's face).
    for (dx, dy) in [(90, 120), (150, 700), (660, 110), (690, 690),
                     (60, 420), (710, 400), (120, 560), (640, 570),
                     (250, 90), (520, 80), (90, 250), (690, 250)]:
        c.disc(dx, dy, 9, DOT, alpha=0.8)

    # Floating hearts and sparkles.
    c.heart(150, 170, 26, HEART, alpha=0.95)
    c.heart(620, 140, 20, HEART, alpha=0.9)
    c.heart(606, 505, 15, HEART, alpha=0.85)
    c.sparkle(205, 130, 16, WHITE, alpha=0.9)
    c.sparkle(585, 230, 12, WHITE, alpha=0.85)
    c.sparkle(150, 480, 12, WHITE, alpha=0.8)

    # Ground shadow.
    c.ellipse(384, 662, 195, 26, SHADOW, alpha=0.16)

    # Feet: two little ovals peeking out under the body.
    c.ellipse(322, 646, 44, 20, TEAL_DARK)
    c.ellipse(446, 646, 44, 20, TEAL_DARK)

    # Body: small rounded teal body with a cream belly panel.
    c.round_rect(264, 468, 504, 646, 56, TEAL_DARK)
    c.round_rect(270, 474, 498, 640, 50, TEAL)
    c.round_rect(302, 500, 466, 622, 38, BELLY)

    # Ears: little teal side bolts on the head.
    c.disc(199, 300, 26, TEAL_DARK)
    c.disc(199, 300, 20, TEAL)
    c.disc(569, 300, 26, TEAL_DARK)
    c.disc(569, 300, 20, TEAL)
    c.disc(199, 300, 8, BELLY)
    c.disc(569, 300, 8, BELLY)

    # Antenna with a glowing coral ball.
    c.disc(384, 58, 30, BALL_GLOW, alpha=0.45)
    c.capsule(384, 118, 384, 72, 9, ANTENNA)
    c.disc(384, 56, 21, BALL)
    c.disc(377, 49, 7, WHITE, alpha=0.95)

    # Head: big round head with a warm outline and soft lower shading.
    c.disc(384, 300, 186, OUTLINE)
    c.disc(384, 300, 179, HEAD)
    c.ellipse_clip(384, 438, 150, 62, HEAD_SHADE, 384, 300, 178, alpha=0.55)

    # Eyes: big shiny ovals with white highlights and a tiny sparkle.
    for ex in (316, 452):
        c.ellipse(ex, 292, 44, 60, EYE)
        c.disc(ex - 15, 268, 14, WHITE)
        c.disc(ex + 14, 314, 7, WHITE, alpha=0.85)

    # Blush cheeks.
    c.ellipse(262, 372, 30, 18, BLUSH, alpha=0.6)
    c.ellipse(506, 372, 30, 18, BLUSH, alpha=0.6)

    # Smile: a gentle upward arc.
    c.arc(384, 348, 42, 25, 155, 8, SMILE)

    # Arms: little capsules reaching from the body to hug the cup.
    c.capsule(282, 556, 322, 576, 30, TEAL_DARK)
    c.capsule(486, 556, 446, 576, 30, TEAL_DARK)
    c.capsule(282, 556, 322, 576, 23, TEAL)
    c.capsule(486, 556, 446, 576, 23, TEAL)
    c.disc(322, 578, 16, TEAL_DARK)
    c.disc(322, 578, 12, TEAL)
    c.disc(446, 578, 16, TEAL_DARK)
    c.disc(446, 578, 12, TEAL)

    # Coffee cup: terracotta, held right in front of the belly.
    c.round_rect(310, 518, 458, 642, 20, CUP_DARK)
    c.round_rect(314, 522, 454, 638, 17, CUP)
    # Cream band around the middle of the cup, with a tiny heart.
    c.round_rect(314, 560, 454, 592, 8, CUP_BAND)
    c.heart(384, 576, 13, HEART, alpha=0.95)
    # Handle on the right side.
    c.arc(460, 576, 32, -62, 62, 13, CUP_DARK)
    c.arc(460, 576, 32, -62, 62, 8, CUP)
    # Coffee surface with a lighter swirl.
    c.ellipse(384, 524, 66, 14, COFFEE)
    c.ellipse(384, 524, 48, 9, COFFEE_LITE)
    c.ellipse(372, 522, 16, 4, (150, 105, 62), alpha=0.9)

    # Steam curls rising from the cup.
    c.steam(348, 408, 516, 9, WHITE, alpha=0.65)
    c.steam(420, 402, 516, 9, WHITE, alpha=0.65)
    c.steam(384, 430, 516, 7, WHITE, alpha=0.5)

    return c


# ---------------------------------------------------------------- PNG encode
def png_bytes(canvas):
    """Encode the canvas as a PNG (colour type 2, 8-bit, filter 0)."""
    size = canvas.size
    raw = bytearray()
    row_len = size * 3
    for y in range(size):
        raw.append(0)  # filter type: None
        start = y * row_len
        raw += canvas.px[start:start + row_len]

    def chunk(kind, data):
        out = struct.pack(">I", len(data)) + kind + data
        out += struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)
        return out

    ihdr = struct.pack(">IIBBBBB", size, size, 8, 2, 0, 0, 0)
    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", ihdr)
    png += chunk(b"IDAT", zlib.compress(bytes(raw), 9))
    png += chunk(b"IEND", b"")
    return png


# ---------------------------------------------------------------- entry point
def here():
    return os.path.dirname(os.path.realpath(__file__))


def out_folder():
    wanted = os.environ.get("MAKEFUN_OUTPUT_DIR")
    return wanted if wanted else FALLBACK_DIR


def main():
    canvas = draw()
    data = png_bytes(canvas)
    folder = out_folder()
    os.makedirs(folder, exist_ok=True)
    goal = os.path.join(folder, OUT_NAME)
    with open(goal, "wb") as f:
        f.write(data)
    # Keep a copy next to the program as the repo preview artifact.
    preview = os.path.join(here(), OUT_NAME)
    if os.path.abspath(goal) != os.path.abspath(preview):
        with open(preview, "wb") as f:
            f.write(data)
    print("wrote %s (%d bytes, %dx%d)" % (goal, len(data), SIZE, SIZE))
    return 0


if __name__ == "__main__":
    sys.exit(main())
