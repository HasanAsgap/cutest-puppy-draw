"""Draw the Cutest Puppy — make.fun entry program.

Draws ONE image of the cutest puppy, entirely with code (procedural
vector-style rasterisation written from scratch: ellipses, polygons,
thick polylines, gradients, supersampling), and writes it as a PNG to
/output/entry.png.

Pure standard library only (math, os, struct, zlib, pathlib) — no
third-party packages, no network, no randomness, no clock. The output
is fully deterministic: the same bytes on every run.

Design: a cream-and-caramel puppy with a giant tilted head, huge
glossy eyes, floppy ears and a little coral bow, sitting against a
warm peach sky with soft bokeh and floating hearts — built to make
the viewer say "aww" at first glance.
"""

import math
import os
import struct
import zlib
from pathlib import Path

# ---------------------------------------------------------------- canvas
SS = 2                    # supersampling factor (draw at 2048, ship 1024)
W = H = 1024 * SS         # working canvas, 2048 x 2048
OUT_W = OUT_H = 1024      # shipped image size (gate: at most 1024 x 1024)
MAX_BYTES = 1_048_576     # gate: PNG at most 1 MiB

BUF = bytearray(W * H * 3)


def blend(fg, bg, alpha):
    """Pre-blend a foreground colour over a background colour."""
    return tuple(int(round(f * alpha + b * (1.0 - alpha)))
                 for f, b in zip(fg, bg))


# ------------------------------------------------------------ primitives
def fill_row(y, x0, x1, color):
    """Fill one horizontal span of the buffer with a solid colour."""
    x0 = max(0, x0)
    x1 = min(W - 1, x1)
    n = x1 - x0 + 1
    if n > 0:
        o = (y * W + x0) * 3
        BUF[o:o + n * 3] = bytes(color) * n


def ellipse(cx, cy, rx, ry, color):
    """Solid filled ellipse (circle when rx == ry)."""
    y0 = max(0, cy - ry)
    y1 = min(H - 1, cy + ry)
    for y in range(y0, y1 + 1):
        t = (y - cy) / ry
        dx = int(rx * math.sqrt(max(0.0, 1.0 - t * t)))
        fill_row(y, cx - dx, cx + dx, color)


def circle(cx, cy, r, color):
    ellipse(cx, cy, r, r, color)


def poly(points, color):
    """Solid filled polygon (scanline fill)."""
    ys = [p[1] for p in points]
    y0 = max(0, min(ys))
    y1 = min(H - 1, max(ys))
    n = len(points)
    for y in range(y0, y1 + 1):
        xs = []
        for i in range(n):
            x1, y1p = points[i]
            x2, y2p = points[(i + 1) % n]
            if (y1p <= y < y2p) or (y2p <= y < y1p):
                xs.append(x1 + (y - y1p) * (x2 - x1) / (y2p - y1p))
        xs.sort()
        for k in range(0, len(xs) - 1, 2):
            fill_row(y, int(math.ceil(xs[k])), int(math.floor(xs[k + 1])),
                     color)


def thick_line(points, radii, color):
    """A polyline drawn as overlapping circles (round caps/joins)."""
    for i in range(len(points) - 1):
        x1, y1 = points[i]
        x2, y2 = points[i + 1]
        r1 = radii[i]
        r2 = radii[i + 1]
        dist = math.hypot(x2 - x1, y2 - y1)
        steps = max(2, int(dist / max(10, min(r1, r2) // 3)))
        for s in range(steps + 1):
            t = s / steps
            cx = int(x1 + (x2 - x1) * t)
            cy = int(y1 + (y2 - y1) * t)
            r = int(r1 + (r2 - r1) * t)
            circle(cx, cy, r, color)


def arc(cx, cy, r, a0, a1, width, color, steps=48):
    """A thick circular arc (angles in radians)."""
    pts = []
    for i in range(steps + 1):
        a = a0 + (a1 - a0) * i / steps
        pts.append((int(cx + r * math.cos(a)), int(cy + r * math.sin(a))))
    thick_line(pts, [width] * len(pts), color)


# -------------------------------------------------------------- palette
CREAM = (255, 247, 234)
CREAM_LIGHT = (255, 253, 247)
CARAMEL = (201, 138, 75)
CARAMEL_LIGHT = (232, 185, 138)
CARAMEL_DEEP = (224, 168, 102)
BROWN = (51, 32, 16)
BROWN_SOFT = (122, 74, 53)
NOSE = (163, 74, 63)
NOSE_LIGHT = (198, 110, 100)
BOW = (228, 87, 78)
BOW_DEEP = (199, 64, 54)
HEART = (255, 159, 178)
SPARK = (255, 214, 130)
TOE = (216, 178, 142)
BG_TOP = (255, 233, 210)
BG_BOT = (255, 205, 175)


def bg_at(y):
    """Background gradient colour at row y."""
    t = y / (H - 1)
    return tuple(int(round(a + (b - a) * t)) for a, b in zip(BG_TOP, BG_BOT))


# ---------------------------------------------------------------- scene
def draw_background():
    for y in range(H):
        c = bg_at(y)
        o = y * W * 3
        BUF[o:o + W * 3] = bytes(c) * W
    # warm glow behind the puppy's head
    glow_c = (255, 246, 232)
    for i, (r, a) in enumerate([(980, 0.55), (860, 0.5), (740, 0.45),
                                (620, 0.4), (500, 0.35), (380, 0.3),
                                (260, 0.25), (140, 0.2)]):
        circle(1024, 950, r, blend(glow_c, bg_at(950), a))


def draw_bokeh():
    """Soft out-of-focus circles, pre-blended over the gradient."""
    spots = [
        (300, 350, 120, (255, 255, 255), 0.28),
        (1750, 300, 90, (255, 201, 163), 0.30),
        (1800, 1500, 140, (255, 255, 255), 0.20),
        (250, 1600, 100, (255, 176, 138), 0.25),
        (1500, 200, 60, (255, 255, 255), 0.30),
        (550, 180, 70, (255, 201, 163), 0.25),
        (1900, 900, 80, (255, 255, 255), 0.16),
        (150, 900, 70, (255, 255, 255), 0.14),
        (1024, 150, 50, (255, 255, 255), 0.25),
    ]
    for cx, cy, r, col, a in spots:
        base = bg_at(cy)
        for rr, aa in [(r, a), (int(r * 0.7), a * 0.8), (int(r * 0.4), a * 0.6)]:
            circle(cx, cy, rr, blend(col, base, aa))


def paw_print(cx, cy, s, color, alpha):
    """A tiny four-toe paw print, pre-blended over the background."""
    base = bg_at(cy)
    col = blend(color, base, alpha)
    ellipse(cx, cy, int(26 * s), int(20 * s), col)
    for dx, dy in [(-24, -26), (0, -32), (24, -26)]:
        circle(cx + int(dx * s), cy + int(dy * s), int(9 * s), col)


def draw_ground():
    # soft rug the puppy sits on
    ellipse(1024, 1900, 780, 260, (247, 196, 158))
    # soft shadow under the body, in three feathered layers
    rug = (247, 196, 158)
    for rx, ry, a in [(620, 150, 0.16), (520, 120, 0.13), (420, 90, 0.10)]:
        ellipse(1024, 1850, rx, ry, blend((120, 70, 40), rug, a))


def draw_tail():
    # curly tail peeking out on the right, behind the body — thick,
    # fluffy, with a big cream tip so it reads as a tail, not a limb
    thick_line([(1560, 1580), (1690, 1500), (1780, 1380), (1760, 1240)],
               [105, 95, 80, 65], CARAMEL)
    circle(1760, 1240, 78, CREAM)
    circle(1790, 1300, 55, CREAM)


def draw_body():
    # chest, belly and fluffy scalloped sides
    ellipse(1024, 1750, 520, 480, CREAM)
    ellipse(1024, 1850, 330, 330, CREAM_LIGHT)
    for cx, cy in [(560, 1900), (620, 1980), (1488, 1900), (1428, 1980)]:
        circle(cx, cy, 58, CREAM)
    # front paws with two short toe separations each
    ellipse(800, 1990, 150, 120, CREAM)
    ellipse(1248, 1990, 150, 120, CREAM)
    for px in (800, 1248):
        arc(px, 1970, 70, math.radians(215), math.radians(255), 8, TOE, 10)
        arc(px, 1970, 70, math.radians(285), math.radians(325), 8, TOE, 10)


def draw_ear(side):
    """One big floppy ear. side=-1 left, +1 right (right sits lower: tilt)."""
    drop = 0 if side < 0 else 30
    x0 = 700 if side < 0 else 1348
    x1 = 600 if side < 0 else 1450
    x2 = 540 if side < 0 else 1510
    x3 = 560 if side < 0 else 1490
    thick_line([(x0, 520 + drop), (x1, 700 + drop), (x2, 950 + drop),
                (x3, 1180 + drop)], [170, 150, 140, 120], CARAMEL)
    thick_line([(x0 + 20 * side, 600 + drop), (x1 + 10 * side, 760 + drop),
                (x2 + 5 * side, 980 + drop), (x3, 1120 + drop)],
               [95, 85, 75, 60], CARAMEL_LIGHT)


def draw_head():
    # soft outline so the head pops like a sticker
    ellipse(1024, 980, 568, 518, (235, 199, 153))
    # big round head
    ellipse(1024, 980, 560, 510, CREAM)
    # caramel patch over the top-right, framing the right eye
    ellipse(1330, 620, 300, 220, CARAMEL_DEEP)
    circle(1450, 850, 180, CARAMEL_DEEP)
    ellipse(1330, 620, 300, 220, CARAMEL_DEEP)
    # small caramel spot above the left eye
    circle(760, 640, 110, CARAMEL_DEEP)
    # fluffy tuft on top
    for cx, cy, r in [(960, 480, 70), (1024, 450, 80), (1090, 480, 70)]:
        circle(cx, cy, r, CREAM)
    # muzzle and chin
    ellipse(880, 1200, 210, 150, CREAM_LIGHT)
    ellipse(1168, 1200, 210, 150, CREAM_LIGHT)
    ellipse(1024, 1330, 170, 110, CREAM_LIGHT)
    # blush (pre-blended pink over cream)
    blush = (249, 202, 189)
    ellipse(640, 1100, 110, 70, blush)
    ellipse(1410, 1080, 110, 70, blush)
    # whisker dots
    for cx, cy in [(700, 1180), (720, 1230), (700, 1280),
                   (1348, 1160), (1328, 1210), (1348, 1260)]:
        circle(cx, cy, 7, (200, 160, 120))


def draw_eyes():
    # huge glossy eyes — the "aww" of the picture (left eye sits a
    # touch higher than the right: the head tilt)
    for cx, cy, hx, hy in [(800, 880, 760, 830), (1248, 868, 1208, 818)]:
        circle(cx, cy, 132, BROWN)
        circle(hx, hy, 46, (255, 255, 255))
        circle(cx + 50, cy + 50, 18, (255, 255, 255))
        # upper lid line
        arc(cx, cy, 150, math.radians(195), math.radians(345), 10,
            CARAMEL, 40)
    # tiny raised eyebrows for a hopeful expression
    arc(800, 700, 60, math.radians(200), math.radians(340), 10,
        CARAMEL, 24)
    arc(1248, 690, 60, math.radians(200), math.radians(340), 10,
        CARAMEL, 24)


def draw_nose_mouth():
    # rounded triangle nose: flat top softened by an ellipse, point below
    poly([(960, 1120), (1088, 1120), (1024, 1225)], NOSE)
    ellipse(1024, 1120, 64, 26, NOSE)
    circle(1024, 1225, 26, NOSE)
    ellipse(995, 1135, 22, 13, NOSE_LIGHT)
    # philtrum and little "w" mouth
    thick_line([(1024, 1230), (1024, 1275)], [8, 8], BROWN_SOFT)
    arc(972, 1280, 52, math.radians(20), math.radians(160), 9,
        BROWN_SOFT, 20)
    arc(1076, 1280, 52, math.radians(20), math.radians(160), 9,
        BROWN_SOFT, 20)


def draw_bow():
    # little coral bow on top of the head
    poly([(740, 430), (600, 360), (600, 500)], BOW)
    poly([(740, 430), (880, 360), (880, 500)], BOW)
    poly([(740, 430), (690, 540), (790, 540)], BOW_DEEP)
    circle(740, 430, 55, BOW_DEEP)
    circle(725, 415, 16, (255, 255, 255))


def heart(cx, cy, s, color):
    circle(cx - int(22 * s), cy - int(10 * s), int(26 * s), color)
    circle(cx + int(22 * s), cy - int(10 * s), int(26 * s), color)
    poly([(cx - int(46 * s), cy - int(2 * s)),
          (cx + int(46 * s), cy - int(2 * s)),
          (cx, cy + int(52 * s))], color)


def draw_accents():
    heart(250, 600, 1.0, HEART)
    heart(1800, 650, 0.85, HEART)
    heart(1680, 320, 0.6, HEART)
    # sparkle near the bow
    s = 42
    poly([(950, 300 - s), (950 + 12, 300 - 12), (950 + s, 300),
          (950 + 12, 300 + 12), (950, 300 + s), (950 - 12, 300 + 12),
          (950 - s, 300), (950 - 12, 300 - 12)], SPARK)


# ------------------------------------------------------------ downsample
def downsample():
    """Average each 2x2 block of the 2048 canvas into one 1024 pixel."""
    out = bytearray(OUT_W * OUT_H * 3)
    buf = BUF
    w3 = W * 3
    for oy in range(OUT_H):
        y0 = oy * 2
        base_row = y0 * w3
        out_row = oy * OUT_W * 3
        for ox in range(OUT_W):
            x0 = ox * 2
            o = base_row + x0 * 3
            o2 = o + w3
            p = out_row + ox * 3
            out[p] = (buf[o] + buf[o + 3] + buf[o2] + buf[o2 + 3] + 2) // 4
            out[p + 1] = (buf[o + 1] + buf[o + 4] + buf[o2 + 1] +
                          buf[o2 + 4] + 2) // 4
            out[p + 2] = (buf[o + 2] + buf[o + 5] + buf[o2 + 2] +
                          buf[o2 + 5] + 2) // 4
    return out


# ------------------------------------------------------------------- png
def png_chunk(typ, data):
    c = struct.pack(">I", len(data)) + typ + data
    return c + struct.pack(">I", zlib.crc32(typ + data) & 0xFFFFFFFF)


def encode_png(rgb, width, height):
    raw = bytearray()
    row_bytes = width * 3
    for y in range(height):
        raw.append(0)  # filter: none
        raw += rgb[y * row_bytes:(y + 1) * row_bytes]
    ihdr = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + png_chunk(b"IHDR", ihdr) +
            png_chunk(b"IDAT", zlib.compress(bytes(raw), 6)) +
            png_chunk(b"IEND", b""))


# ------------------------------------------------------------------ main
def main():
    draw_background()
    draw_bokeh()
    paw_print(180, 1800, 1.0, (214, 164, 120), 0.45)
    paw_print(1870, 1780, 0.9, (214, 164, 120), 0.45)
    paw_print(360, 1950, 0.7, (214, 164, 120), 0.35)
    draw_ground()
    draw_tail()
    draw_body()
    draw_ear(-1)
    draw_ear(1)
    draw_head()
    draw_eyes()
    draw_nose_mouth()
    draw_bow()
    draw_accents()

    rgb = downsample()
    png = encode_png(rgb, OUT_W, OUT_H)
    if len(png) > MAX_BYTES:
        raise SystemExit(
            f"entry.png is {len(png)} bytes; gate allows at most {MAX_BYTES}")
    out_dir = Path("/output")
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / "entry.png"
    out_path.write_bytes(png)
    print(f"wrote {out_path} ({OUT_W}x{OUT_H}, {len(png)} bytes)")


if __name__ == "__main__":
    main()
