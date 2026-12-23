#!/usr/bin/env python3
"""The cat clearly did not knock over that coffee.

Renders a square 1024x1024 PNG (entry.png) with only the standard
library: a grey tabby sits upright on a sunlit kitchen table, front
paws raised, eyes sliding away from the tipped mug beside it, coffee
puddling across the wood and dripping off the edge, paw-prints in
coffee trailing straight back to the cat. Drawing happens on a
2x-supersampled buffer that is averaged down when the PNG is written.
"""

import math
import os
import struct
import zlib

SCALE = 2
SIZE = 1024
WIDTH = HEIGHT = SIZE
pixels = bytearray(WIDTH * SCALE * HEIGHT * SCALE * 3)


def rect(x0, y0, x1, y1, colour):
    left, right = int(x0 * SCALE), int(x1 * SCALE)
    if right <= left:
        return
    row = bytes(colour) * (right - left)
    for y in range(int(y0 * SCALE), int(y1 * SCALE)):
        if 0 <= y < HEIGHT * SCALE:
            start = (y * WIDTH * SCALE + max(left, 0)) * 3
            pixels[start:start + len(row)] = row


def vgrad(x0, y0, x1, y1, top, bottom):
    steps = max(1, int(y1 - y0))
    for i in range(steps):
        t = i / steps
        colour = tuple(int(top[k] + (bottom[k] - top[k]) * t) for k in range(3))
        rect(x0, y0 + i, x1, y0 + i + 1, colour)


def ellipse(cx, cy, rx, ry, colour):
    for y in range(int((cy - ry) * SCALE), int((cy + ry) * SCALE) + 1):
        dy = (y / SCALE - cy) / ry
        if abs(dy) > 1:
            continue
        dx = rx * math.sqrt(1 - dy * dy)
        rect(cx - dx, y / SCALE, cx + dx, y / SCALE + 1 / SCALE, colour)


def circle(cx, cy, r, colour):
    ellipse(cx, cy, r, r, colour)


def polygon(points, colour):
    ys = [p[1] for p in points]
    for y in range(int(min(ys) * SCALE), int(max(ys) * SCALE) + 1):
        yy = y / SCALE
        nodes = []
        for i in range(len(points)):
            x0, y0 = points[i]
            x1, y1 = points[(i + 1) % len(points)]
            if (y0 <= yy < y1) or (y1 <= yy < y0):
                nodes.append(x0 + (yy - y0) / (y1 - y0) * (x1 - x0))
        nodes.sort()
        for i in range(0, len(nodes) - 1, 2):
            rect(nodes[i], yy, nodes[i + 1], yy + 1 / SCALE, colour)


def rrect(x0, y0, x1, y1, r, colour):
    rect(x0 + r, y0, x1 - r, y1, colour)
    rect(x0, y0 + r, x1, y1 - r, colour)
    for cx, cy in ((x0 + r, y0 + r), (x1 - r, y0 + r),
                   (x0 + r, y1 - r), (x1 - r, y1 - r)):
        circle(cx, cy, r, colour)


def line(x0, y0, x1, y1, thick, colour):
    steps = max(int(math.hypot(x1 - x0, y1 - y0)), 1) * 2
    for i in range(steps + 1):
        t = i / steps
        circle(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, thick / 2, colour)


def curve(p0, p1, p2, thick, colour):
    steps = 90
    prev = p0
    for i in range(1, steps + 1):
        t = i / steps
        x = (1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * p1[0] + t * t * p2[0]
        y = (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * p1[1] + t * t * p2[1]
        line(prev[0], prev[1], x, y, thick, colour)
        prev = (x, y)


def arc(cx, cy, r, a0, a1, thick, colour, ry=None):
    if ry is None:
        ry = r
    steps = 90
    prev = None
    for i in range(steps + 1):
        a = math.radians(a0 + (a1 - a0) * i / steps)
        point = (cx + r * math.cos(a), cy + ry * math.sin(a))
        if prev:
            line(prev[0], prev[1], point[0], point[1], thick, colour)
        prev = point


def paw_print(cx, cy, s, colour, flip=1):
    ellipse(cx, cy, 17 * s, 13 * s, colour)
    for dx, dy in ((-20, -13), (-7, -19), (7, -19), (20, -13)):
        ellipse(cx + dx * s * flip, cy + dy * s, 6.5 * s, 8.5 * s, colour)


def draw():
    # Sunlit kitchen wall with faint panels.
    vgrad(0, 0, 1024, 712, (253, 238, 205), (246, 205, 158))
    for x in range(0, 1025, 128):
        line(x, 0, x, 712, 3, (240, 214, 172))
    # Window at top left, morning sun, clouds and hills.
    rrect(52, 56, 356, 392, 16, (255, 251, 240))
    vgrad(72, 76, 336, 372, (168, 220, 246), (255, 236, 180))
    circle(150, 150, 44, (255, 214, 92))
    circle(150, 150, 58, (255, 226, 140))
    circle(150, 150, 44, (255, 214, 92))
    for cx, cy, rx in ((258, 128, 52), (292, 118, 38), (138, 286, 46), (182, 274, 36)):
        ellipse(cx, cy, rx, 22, (255, 255, 252))
    ellipse(232, 392, 104, 40, (146, 196, 128))
    ellipse(128, 396, 58, 32, (116, 178, 108))
    rect(194, 76, 214, 372, (255, 251, 240))
    rect(72, 214, 336, 234, (255, 251, 240))
    rect(40, 388, 368, 410, (214, 164, 112))
    # Plant on the sill.
    polygon([(286, 388), (338, 388), (328, 340), (296, 340)], (206, 104, 78))
    rect(290, 330, 334, 344, (178, 84, 62))
    for ang in (-70, -40, -10, 25, 55):
        a = math.radians(ang - 90)
        ex, ey = 312 + 52 * math.cos(a), 332 + 52 * math.sin(a)
        line(312, 334, ex, ey, 7, (86, 158, 92))
        ellipse(ex, ey, 17, 10, (104, 182, 104))
    # Framed fish picture, top right.
    rrect(700, 64, 952, 252, 10, (146, 98, 64))
    rrect(716, 80, 936, 236, 6, (224, 242, 240))
    ellipse(812, 158, 74, 34, (96, 170, 200))
    polygon([(878, 158), (920, 122), (920, 194)], (76, 148, 184))
    circle(772, 148, 7, (34, 52, 66))
    arc(756, 158, 18, -60, 60, 5, (255, 255, 255))
    for bx, by in ((742, 104), (902, 100), (884, 210)):
        circle(bx, by, 9, (255, 255, 255))
        circle(bx - 3, by - 3, 3, (190, 224, 232))
    # Shelf holding spare mugs.
    rect(648, 330, 986, 348, (170, 118, 76))
    rect(648, 330, 986, 338, (196, 142, 94))
    for mx, mc in ((684, (232, 110, 100)), (772, (96, 170, 200)), (860, (246, 190, 80))):
        rrect(mx, 276, mx + 56, 330, 8, mc)
        arc(mx + 62, 302, 17, -80, 80, 8, mc)
        rect(mx + 8, 292, mx + 48, 304, (255, 246, 228))
    # Bunting strung across the wall.
    curve((380, 40), (540, 118), (700, 44), 4, (190, 140, 100))
    for i, bc in enumerate(((240, 128, 120), (250, 196, 96), (140, 200, 150),
                            (120, 180, 220), (240, 160, 190))):
        bx = 428 + i * 58
        by = 74 + int(26 * math.sin(i / 4 * math.pi))
        polygon([(bx, by), (bx + 42, by - 4), (bx + 21, by + 44)], bc)

    # Wooden table top with plank lines and grain.
    vgrad(0, 700, 1024, 1024, (196, 140, 88), (150, 98, 58))
    rect(0, 700, 1024, 724, (222, 170, 112))
    for y in (770, 846, 924, 986):
        line(0, y, 1024, y, 4, (140, 92, 54))
    for x, y in ((140, 806), (520, 886), (880, 812), (300, 956), (720, 958)):
        arc(x, y, 34, 0, 360, 3, (162, 110, 66), ry=10)

    fur = (168, 174, 188)
    fur_d = (122, 130, 148)
    fur_dd = (96, 104, 122)
    cream = (252, 244, 230)
    pink = (246, 168, 178)

    # Soft shadows under cat and mug.
    ellipse(398, 742, 240, 40, (150, 100, 60))
    ellipse(772, 806, 210, 34, (150, 100, 60))

    # Tail curling round the left, tip twitching up.
    for i in range(46):
        t = i / 45
        x = 250 - 96 * math.sin(t * math.pi * 0.85)
        y = 724 - 190 * t
        circle(x, y, 30 - 9 * t, fur)
    for i in range(6, 44, 9):
        t = i / 45
        x = 250 - 96 * math.sin(t * math.pi * 0.85)
        y = 724 - 190 * t
        circle(x, y, 26 - 8 * t, fur_d)
        circle(x + 8, y - 6, 20 - 6 * t, fur)
    circle(158, 522, 22, fur_dd)

    # Body sitting bolt upright, cream belly, haunches.
    ellipse(404, 612, 188, 158, fur)
    ellipse(404, 640, 122, 118, cream)
    ellipse(252, 690, 86, 58, fur)
    ellipse(556, 690, 86, 58, fur)
    for sx in (216, 252, 556, 592):
        arc(sx, 676, 30, 200, 330, 9, fur_d, ry=20)
    # Hind paws planted neatly in front.
    for px in (300, 508):
        ellipse(px, 738, 62, 30, cream)
        for tx in (-24, 0, 24):
            line(px + tx, 720, px + tx, 742, 5, fur_d)
    # Collar and bell.
    arc(404, 512, 104, 18, 162, 20, (226, 92, 92), ry=66)
    circle(404, 584, 20, (250, 200, 80))
    circle(397, 576, 6, (255, 236, 170))
    line(388, 590, 420, 590, 5, (190, 140, 50))

    # Head: ears, muzzle, stripes.
    polygon([(272, 330), (258, 168), (398, 252)], fur)
    polygon([(536, 330), (550, 168), (410, 252)], fur)
    polygon([(292, 302), (286, 206), (366, 258)], pink)
    polygon([(516, 302), (522, 206), (442, 258)], pink)
    ellipse(404, 392, 176, 150, fur)
    ellipse(404, 452, 104, 76, cream)
    for sx in (344, 404, 464):
        line(sx, 252, sx, 302, 15, fur_d)
    for sx, sy, d in ((244, 404, 1), (564, 404, -1)):
        line(sx, sy, sx + 34 * d, sy + 10, 11, fur_d)
        line(sx + 6 * d, sy + 36, sx + 38 * d, sy + 40, 11, fur_d)
    # Raised innocent brows.
    arc(330, 356, 42, 205, 335, 9, fur_dd, ry=26)
    arc(478, 356, 42, 205, 335, 9, fur_dd, ry=26)
    # Big eyes, pupils slid hard away from the mug.
    for ex in (330, 478):
        ellipse(ex, 398, 40, 44, (255, 255, 252))
        circle(ex - 17, 390, 21, (74, 148, 96))
        circle(ex - 17, 390, 11, (30, 34, 38))
        circle(ex - 24, 380, 6, (255, 255, 255))
        arc(ex, 398, 41, 180, 360, 7, fur_dd, ry=45)
    # Nose and tiny 'who, me?' mouth.
    polygon([(386, 450), (422, 450), (404, 470)], (232, 110, 130))
    curve((404, 470), (404, 486), (382, 488), 6, (140, 96, 96))
    curve((404, 470), (404, 486), (426, 488), 6, (140, 96, 96))
    ellipse(404, 502, 13, 9, (150, 84, 92))
    ellipse(282, 466, 30, 17, (250, 186, 176))
    ellipse(526, 466, 30, 17, (250, 186, 176))
    for wy, tilt in ((440, -16), (462, 0), (484, 16)):
        line(318, wy, 196, wy + tilt, 5, (255, 252, 244))
        line(490, wy, 612, wy + tilt, 5, (255, 252, 244))
    # One bead of sweat: the only confession.
    ellipse(586, 300, 15, 22, (150, 214, 240))
    polygon([(572, 292), (600, 292), (586, 258)], (150, 214, 240))
    circle(580, 296, 5, (235, 250, 255))

    # Both front paws raised: 'wasn't me'.
    line(268, 596, 196, 470, 58, fur)
    line(540, 596, 612, 470, 58, fur)
    for px, py in ((188, 446), (620, 446)):
        ellipse(px, py, 46, 52, cream)
        ellipse(px, py + 16, 20, 16, pink)
        for dx, dy in ((-26, -22), (0, -32), (26, -22)):
            ellipse(px + dx, py + dy, 11, 14, pink)

    # Speech bubble with a single innocent '?'.
    ellipse(700, 176, 74, 62, (255, 255, 252))
    polygon([(648, 216), (616, 262), (682, 230)], (255, 255, 252))
    arc(700, 162, 26, 180, 430, 13, (96, 104, 122), ry=30)
    line(700, 188, 700, 196, 13, (96, 104, 122))
    circle(700, 218, 8, (96, 104, 122))

    # The crime scene itself: the mug lying on its side.
    coffee = (94, 52, 30)
    coffee_l = (140, 84, 44)
    # Glossy puddle spreading from the mug mouth toward the viewer.
    for cx, cy, rx, ry in ((700, 824, 240, 58), (596, 856, 170, 46),
                           (812, 862, 180, 48), (700, 892, 260, 44),
                           (520, 812, 96, 30), (916, 812, 92, 28)):
        ellipse(cx, cy, rx, ry, coffee)
    for cx, cy, rx, ry in ((660, 812, 150, 30), (760, 876, 170, 24)):
        ellipse(cx, cy, rx, ry, coffee_l)
    ellipse(628, 800, 74, 14, (196, 138, 92))
    ellipse(838, 852, 56, 10, (196, 138, 92))
    for dx, dy, r in ((452, 846, 13), (486, 884, 9), (958, 880, 12),
                      (928, 924, 8), (560, 926, 10), (700, 952, 8)):
        ellipse(dx, dy, r * 1.7, r, coffee)
    # Drip running off the table edge.
    line(884, 900, 884, 986, 20, coffee)
    ellipse(884, 996, 17, 22, coffee)
    circle(884, 986, 6, coffee_l)
    # Saucer, flipped and slid away.
    ellipse(612, 762, 86, 22, (238, 232, 220))
    ellipse(612, 754, 62, 15, (252, 248, 238))
    ellipse(612, 754, 34, 8, coffee_l)
    # Spoon flung aside.
    line(920, 742, 986, 700, 10, (196, 204, 214))
    ellipse(912, 748, 26, 16, (214, 222, 232))
    ellipse(912, 748, 16, 9, coffee_l)
    # Mug body lying horizontal, mouth facing the cat.
    polygon([(672, 682), (856, 664), (856, 786), (672, 800)], (250, 248, 242))
    ellipse(856, 725, 34, 61, (238, 232, 222))
    ellipse(856, 725, 20, 44, (220, 212, 198))
    polygon([(720, 678), (792, 671), (792, 792), (720, 797)], (232, 110, 100))
    circle(756, 732, 27, (255, 246, 228))
    circle(743, 722, 13, (232, 110, 100))
    circle(769, 722, 13, (232, 110, 100))
    polygon([(731, 728), (781, 728), (756, 756)], (232, 110, 100))
    ellipse(672, 741, 40, 60, (252, 250, 246))
    ellipse(672, 741, 30, 49, coffee)
    ellipse(664, 716, 13, 20, coffee_l)
    # Handle sticking up.
    arc(812, 668, 42, 180, 360, 17, (250, 248, 242), ry=40)
    arc(812, 668, 42, 180, 360, 6, (220, 212, 198), ry=40)
    # Last stream pouring from the mouth into the puddle.
    curve((652, 772), (640, 806), (646, 836), 17, coffee)
    curve((652, 772), (640, 806), (646, 836), 7, coffee_l)
    # Steam curls still rising off the spill.
    for sx in (700, 792):
        curve((sx, 648), (sx - 26, 600), (sx + 4, 552), 9, (255, 252, 246))
        curve((sx + 4, 552), (sx + 30, 512), (sx + 2, 474), 9, (255, 252, 246))
    # Scattered coffee beans.
    for bx, by in ((540, 902), (596, 946), (872, 944), (472, 790), (966, 796)):
        ellipse(bx, by, 17, 12, (110, 64, 38))
        curve((bx - 12, by), (bx, by - 6), (bx + 12, by), 4, (70, 40, 24))
    # The evidence: coffee paw-prints trailing from mug to cat.
    paw_print(596, 726, 0.95, coffee)
    paw_print(540, 762, 0.9, coffee)
    paw_print(584, 796, 0.85, coffee)
    paw_print(512, 820, 0.8, coffee_l)


def write_png(path):
    # Average each 2x2 supersampled block down to one output pixel.
    raw = bytearray()
    for y in range(HEIGHT):
        raw.append(0)
        for x in range(WIDTH):
            totals = [0, 0, 0]
            for dy in range(SCALE):
                base = ((y * SCALE + dy) * WIDTH * SCALE + x * SCALE) * 3
                for dx in range(SCALE):
                    i = base + dx * 3
                    totals[0] += pixels[i]
                    totals[1] += pixels[i + 1]
                    totals[2] += pixels[i + 2]
            raw += bytes((totals[0] // 4, totals[1] // 4, totals[2] // 4))

    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data
                + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", WIDTH, HEIGHT, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(bytes(raw), 6))
           + chunk(b"IEND", b""))
    with open(path, "wb") as fh:
        fh.write(png)
    return len(png)


def main():
    draw()
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    try:
        os.makedirs(out_dir, exist_ok=True)
        size = write_png(os.path.join(out_dir, "entry.png"))
    except OSError:
        size = write_png("entry.png")
        out_dir = "."
    print("entry.png %dx%d %d bytes in %s" % (WIDTH, HEIGHT, size, out_dir))


if __name__ == "__main__":
    main()
