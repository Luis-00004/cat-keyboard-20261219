#!/usr/bin/env python3
"""Cat Keyboard — deny everything.

A big orange cat sits ON an oversized keyboard, one paw still planted on
the keys, the other raised in denial, huge innocent eyes on the viewer.
Behind it, a spotlight throws a giant wall shadow: the same cat hunched
over a shadow keyboard, both paws hammering. The shadow tells the truth.

Python standard library only. Hand-rolled rasterizer at 2x supersample
(2048x2048) box-downsampled to a deterministic 1024x1024 PNG.
Usage: python3 main.py [output_path]   (default /output/entry.png)
"""
import math
import os
import struct
import sys
import zlib

S = 2            # supersample factor
W = H = 1024     # final size; canvas is W*S x H*S

# palette (flat, bold, thumbnail-first)
WALL      = (246, 217, 168)
WALL_DK   = (238, 201, 143)
BEAM      = (255, 242, 196)
SHADOW    = (47, 38, 74)      # giant betraying silhouette
SHADOW_K  = (122, 110, 168)   # keys on the shadow keyboard
DESK      = (138, 90, 51)
DESK_DK   = (110, 68, 38)
INK       = (43, 32, 28)      # outlines
ORANGE    = (242, 140, 40)
ORANGE_DK = (205, 102, 22)
CREAM     = (255, 241, 214)
PINK      = (244, 130, 150)
WHITE     = (255, 255, 255)
BLACK     = (24, 20, 24)
SLATE     = (46, 52, 72)      # keyboard body
SLATE_DK  = (30, 34, 51)
KEY       = (232, 236, 245)
KEY_TEAL  = (64, 190, 178)
KEY_RED   = (232, 76, 76)
SCREEN    = (155, 231, 224)
SCREEN_GL = (205, 248, 240)
GLYPH     = (24, 74, 84)
LAMP      = (38, 92, 96)
BULB      = (255, 224, 110)


class Canvas:
    def __init__(self, w, h):
        self.w, self.h = w, h
        self.px = bytearray(w * h * 3)

    def span(self, y, x0, x1, color):
        if y < 0 or y >= self.h:
            return
        x0 = max(0, x0); x1 = min(self.w - 1, x1)
        if x1 < x0:
            return
        i = (y * self.w + x0) * 3
        n = x1 - x0 + 1
        self.px[i:i + n * 3] = bytes(color) * n

    def rect(self, x0, y0, x1, y1, color):
        for y in range(int(y0 * S), int(y1 * S) + 1):
            self.span(y, int(x0 * S), int(x1 * S), color)

    def ellipse(self, cx, cy, rx, ry, color):
        cx, cy, rx, ry = cx * S, cy * S, rx * S, ry * S
        for y in range(int(cy - ry), int(cy + ry) + 1):
            t = (y - cy) / ry
            if abs(t) > 1:
                continue
            dx = rx * math.sqrt(1 - t * t)
            self.span(y, int(cx - dx), int(cx + dx), color)

    def circle(self, cx, cy, r, color):
        self.ellipse(cx, cy, r, r, color)

    def polygon(self, pts, color):
        pts = [(x * S, y * S) for x, y in pts]
        ys = [p[1] for p in pts]
        for y in range(int(min(ys)), int(max(ys)) + 1):
            xs = []
            for i in range(len(pts)):
                x0, y0 = pts[i]
                x1, y1 = pts[(i + 1) % len(pts)]
                if y0 == y1:
                    continue
                if (y0 <= y < y1) or (y1 <= y < y0):
                    xs.append(x0 + (y - y0) * (x1 - x0) / (y1 - y0))
            xs.sort()
            for i in range(0, len(xs) - 1, 2):
                self.span(y, int(xs[i]), int(xs[i + 1]), color)

    def capsule(self, x0, y0, x1, y1, r, color):
        x0, y0, x1, y1, r = x0 * S, y0 * S, x1 * S, y1 * S, r * S
        dx, dy = x1 - x0, y1 - y0
        length2 = dx * dx + dy * dy or 1.0
        r2 = r * r
        for y in range(int(min(y0, y1) - r), int(max(y0, y1) + r) + 1):
            # x-range that can possibly be within r of the segment
            xa = int(min(x0, x1) - r); xb = int(max(x0, x1) + r)
            run = None
            for x in range(xa, xb + 1):
                t = ((x - x0) * dx + (y - y0) * dy) / length2
                t = 0.0 if t < 0 else (1.0 if t > 1 else t)
                ex = x - (x0 + t * dx); ey = y - (y0 + t * dy)
                inside = ex * ex + ey * ey <= r2
                if inside and run is None:
                    run = x
                elif not inside and run is not None:
                    self.span(y, run, x - 1, color); run = None
            if run is not None:
                self.span(y, run, xb, color)

    def rounded_rect(self, x0, y0, x1, y1, rad, color):
        for y in range(int(y0), int(y1) + 1):
            inset = 0
            if y < y0 + rad:
                d = (y0 + rad) - y
                inset = rad - math.sqrt(max(0.0, rad * rad - d * d))
            elif y > y1 - rad:
                d = y - (y1 - rad)
                inset = rad - math.sqrt(max(0.0, rad * rad - d * d))
            self.span(int(y * S), int((x0 + inset) * S),
                      int((x1 - inset) * S), color)
        # fill between the 1px-spaced rows
        for y in range(int(y0 * S), int(y1 * S) + 1):
            yy = y / S
            inset = 0
            if yy < y0 + rad:
                d = (y0 + rad) - yy
                inset = rad - math.sqrt(max(0.0, rad * rad - d * d))
            elif yy > y1 - rad:
                d = yy - (y1 - rad)
                inset = rad - math.sqrt(max(0.0, rad * rad - d * d))
            self.span(y, int((x0 + inset) * S), int((x1 - inset) * S), color)


def draw(c):
    # ---- room: wall + desk -------------------------------------------
    c.rect(0, 0, W, 735, WALL)
    c.rect(0, 700, W, 735, WALL_DK)                    # skirting shadow
    c.rect(0, 735, W, H, DESK)
    c.rect(0, 735, W, 762, DESK_DK)                    # desk front edge

    # ---- spotlight beam from top-right lamp --------------------------
    c.polygon([(895, 115), (150, 678), (330, 0)], BEAM)

    # ---- THE SHADOW: giant cat hunched typing (the truth) ------------
    # tail curling up the left wall
    c.capsule(150, 475, 75, 360, 37, SHADOW)
    c.capsule(75, 360, 90, 225, 34, SHADOW)
    c.circle(92, 215, 38, SHADOW)
    # hunched body in profile, facing right (toward the monitor)
    c.ellipse(205, 430, 125, 160, SHADOW)              # haunch
    c.ellipse(320, 300, 185, 145, SHADOW)              # arched back
    # head + pointy ears + snout
    c.polygon([(360, 125), (345, 25), (425, 90)], SHADOW)
    c.polygon([(450, 90), (520, 20), (530, 128)], SHADOW)
    c.circle(435, 200, 118, SHADOW)
    c.ellipse(535, 252, 62, 48, SHADOW)                # snout
    c.circle(475, 185, 13, BEAM)                       # one pale shadow eye
    # both front legs hammering down to the shadow keyboard,
    # kept left of the foreground cat so both paws stay visible
    c.capsule(395, 380, 368, 552, 39, SHADOW)
    c.capsule(472, 368, 455, 545, 39, SHADOW)
    c.ellipse(362, 565, 56, 30, SHADOW)                # paws
    c.ellipse(455, 558, 56, 30, SHADOW)
    # shadow keyboard
    c.polygon([(150, 580), (620, 580), (655, 658), (120, 658)], SHADOW)
    for row, yy in enumerate((600, 628)):
        for i in range(8):
            x = 180 + i * 54 + row * 16
            c.rounded_rect(x, yy, x + 38, yy + 16, 5, SHADOW_K)
    # typing motion marks above the shadow paws
    for (x0, y0, x1, y1) in [(298, 512, 258, 482), (306, 554, 258, 548)]:
        c.capsule(x0, y0, x1, y1, 9, SHADOW)

    # ---- monitor with gibberish (right, glowing) ---------------------
    c.rounded_rect(712, 196, 998, 436, 26, SCREEN_GL)  # glow halo
    c.rounded_rect(726, 210, 984, 422, 20, SLATE_DK)   # frame
    c.rounded_rect(746, 230, 964, 402, 12, SCREEN)     # screen
    # rows of typed gibberish glyphs (deterministic widths)
    widths = [26, 14, 34, 18, 12, 30, 16, 38, 14, 22, 12, 32,
              18, 28, 12, 20, 36, 14, 24, 16, 30, 12, 26, 18]
    k = 0
    for row in range(5):
        x = 766
        y = 248 + row * 32
        while x < 880:
            wdt = widths[k % len(widths)]; k += 1
            c.rounded_rect(x, y, x + wdt, y + 15, 6, GLYPH)
            x += wdt + 13
    # red "!!" at the end of the gibberish + cursor block
    c.rounded_rect(922, 356, 934, 382, 5, KEY_RED)
    c.circle(928, 392, 6, KEY_RED)
    c.rect(766, 362, 786, 384, GLYPH)
    # stand
    c.rect(838, 422, 872, 505, SLATE_DK)
    c.ellipse(855, 517, 78, 17, SLATE_DK)

    # ---- spotlight lamp, top-right corner ----------------------------
    c.capsule(990, 0, 940, 70, 13, LAMP)
    c.circle(885, 132, 28, BULB)
    c.polygon([(855, 108), (925, 38), (985, 82), (918, 155)], LAMP)

    # ---- foreground cat: tail, body, head (drawn before keyboard) ----
    # tail curling round the right side, striped
    c.capsule(775, 790, 905, 855, 36, INK)
    c.capsule(905, 855, 898, 688, 36, INK)
    c.capsule(775, 790, 905, 855, 29, ORANGE)
    c.capsule(905, 855, 898, 688, 29, ORANGE)
    c.capsule(872, 838, 900, 800, 30, ORANGE_DK)
    c.capsule(894, 745, 898, 688, 29, ORANGE_DK)
    # body
    c.ellipse(640, 738, 182, 162, INK)
    c.ellipse(640, 738, 172, 152, ORANGE)
    c.ellipse(640, 772, 98, 112, CREAM)                # belly
    for sx in (492, 788):                              # side stripes
        c.capsule(sx, 680, sx + (14 if sx < 640 else -14), 745, 13, ORANGE_DK)
    # raised denial arm (behind head edge, paw added later)
    c.capsule(762, 690, 848, 528, 50, INK)
    c.capsule(762, 690, 848, 528, 42, ORANGE)
    # ears flattened back in innocence
    c.polygon([(528, 448), (428, 408), (492, 552)], INK)
    c.polygon([(752, 448), (852, 408), (788, 552)], INK)
    c.polygon([(524, 456), (452, 426), (498, 538)], ORANGE)
    c.polygon([(756, 456), (828, 426), (782, 538)], ORANGE)
    c.polygon([(518, 466), (476, 444), (500, 518)], PINK)
    c.polygon([(762, 466), (804, 444), (780, 518)], PINK)
    # head
    c.circle(640, 532, 164, INK)
    c.circle(640, 532, 154, ORANGE)
    # forehead stripes
    for sx in (588, 640, 692):
        c.capsule(sx, 392, sx, 438, 11, ORANGE_DK)
    # muzzle
    c.ellipse(640, 596, 98, 68, CREAM)
    # huge innocent eyes, locked on the viewer
    for ex in (572, 708):
        c.ellipse(ex, 522, 52, 62, INK)
        c.ellipse(ex, 522, 45, 55, WHITE)
        c.circle(ex, 528, 24, BLACK)
        c.circle(ex - 9, 518, 9, WHITE)
        c.circle(ex + 10, 540, 5, WHITE)
    # raised brows
    c.capsule(536, 440, 600, 432, 7, INK)
    c.capsule(680, 432, 744, 440, 7, INK)
    # nose + tiny flat "who, me?" mouth
    c.polygon([(622, 578), (658, 578), (640, 598)], PINK)
    c.capsule(640, 598, 640, 612, 6, INK)
    c.capsule(612, 620, 668, 620, 7, INK)
    # cheek stripes + whiskers
    for (x0, y0, x1, y1) in [(500, 560, 536, 572), (780, 560, 744, 572),
                             (505, 605, 540, 605), (775, 605, 740, 605)]:
        c.capsule(x0, y0, x1, y1, 9, ORANGE_DK)
    for (x0, y0, x1, y1) in [(556, 592, 452, 572), (556, 612, 456, 624),
                             (724, 592, 828, 572), (724, 612, 824, 624)]:
        c.capsule(x0, y0, x1, y1, 5, INK)

    # ---- oversized keyboard the cat is sitting on --------------------
    c.polygon([(162, 824), (906, 824), (968, 992), (100, 992)], SLATE_DK)
    c.polygon([(176, 836), (892, 836), (948, 980), (120, 980)], SLATE)
    # key rows (widening toward the viewer)
    rows = [(850, 884, 196, 872), (892, 924, 182, 886), (932, 962, 168, 900)]
    for ri, (y0, y1, xa, xb) in enumerate(rows):
        n = 10
        kw = (xb - xa) / n
        for i in range(n):
            x = xa + i * kw
            color = KEY
            if ri == 0 and i in (3, 4):
                color = KEY_RED          # keys being mashed right now
            elif ri == 1 and i == 4:
                color = KEY_TEAL
            elif (ri + i) % 5 == 0:
                color = (196, 206, 226)
            c.rounded_rect(x + 5, y0, x + kw - 5, y1, 8, color)
    c.rounded_rect(430, 932, 700, 962, 8, KEY)         # spacebar over row 3

    # ---- planted paw, still on the keys ------------------------------
    c.capsule(522, 700, 478, 848, 52, INK)
    c.capsule(522, 700, 478, 848, 44, ORANGE)
    c.ellipse(472, 872, 76, 42, INK)
    c.ellipse(472, 870, 68, 35, ORANGE)
    for tx in (436, 472, 508):                         # toe separations
        c.capsule(tx, 848, tx, 874, 6, INK)
    # sitting feet flanking the planted paw
    for fx in (612, 772):
        c.ellipse(fx, 884, 62, 34, INK)
        c.ellipse(fx, 882, 54, 27, ORANGE)
        for tx in (fx - 20, fx + 4, fx + 28):
            c.capsule(tx, 866, tx, 886, 5, INK)

    # ---- raised paw, palm out: "wasn't me" ---------------------------
    c.circle(856, 492, 64, INK)
    c.circle(856, 492, 56, ORANGE)
    c.ellipse(856, 508, 30, 24, PINK)                  # main pad
    for (px, py) in [(818, 462), (848, 448), (880, 452), (900, 478)]:
        c.ellipse(px, py, 13, 17, PINK)                # toe beans

    # sweat drop of pure innocence
    c.polygon([(468, 452), (492, 500), (444, 500)], KEY_TEAL)
    c.circle(468, 500, 24, KEY_TEAL)
    c.circle(460, 496, 7, WHITE)


def downsample(c):
    """2x2 box downsample 2048 -> 1024."""
    src, sw = c.px, c.w
    out = bytearray(W * H * 3)
    for y in range(H):
        r0 = (2 * y) * sw * 3
        r1 = r0 + sw * 3
        o = y * W * 3
        for x in range(W):
            i0 = r0 + 6 * x
            i1 = r1 + 6 * x
            out[o]     = (src[i0]     + src[i0 + 3] + src[i1]     + src[i1 + 3]) >> 2
            out[o + 1] = (src[i0 + 1] + src[i0 + 4] + src[i1 + 1] + src[i1 + 4]) >> 2
            out[o + 2] = (src[i0 + 2] + src[i0 + 5] + src[i1 + 2] + src[i1 + 5]) >> 2
            o += 3
    return out


def write_png(path, rgb):
    raw = bytearray()
    stride = W * 3
    for y in range(H):
        raw.append(0)
        raw += rgb[y * stride:(y + 1) * stride]

    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data
                + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
           + chunk(b"IEND", b""))
    parent = os.path.dirname(os.path.abspath(path))
    os.makedirs(parent, exist_ok=True)
    with open(path, "wb") as f:
        f.write(png)


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else "/output/entry.png"
    canvas = Canvas(W * S, H * S)
    draw(canvas)
    write_png(out, downsample(canvas))
    print("wrote", out)


if __name__ == "__main__":
    main()
