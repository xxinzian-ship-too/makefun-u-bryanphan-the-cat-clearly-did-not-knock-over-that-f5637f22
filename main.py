#!/usr/bin/env python3
"""The cat clearly did not knock over that coffee.

Square 1024x1024 PNG to /output/entry.png (or $MAKEFUN_OUTPUT_DIR/entry.png).
Pure standard library: a small 2x-supersampled rasteriser (no PIL in grader).
Scene: a grey tabby sits bolt upright on a sunlit kitchen table, both front
paws raised in surrender, eyes sliding innocently away from the mug lying
on its side beside it, coffee puddling across the wood, dripping off the
edge, with a trail of coffee paw-prints leading straight back to the cat.
"""
import math
import os
import struct
import zlib

S = 2
W = H = 1024
buf = bytearray(W * S * H * S * 3)


def put(x, y, c):
    if 0 <= x < W * S and 0 <= y < H * S:
        i = (y * W * S + x) * 3
        buf[i:i + 3] = bytes(c)


def rect(x0, y0, x1, y1, c):
    x0, x1 = int(x0 * S), int(x1 * S)
    if x1 <= x0:
        return
    row = bytes(c) * (x1 - x0)
    for y in range(int(y0 * S), int(y1 * S)):
        if 0 <= y < H * S:
            a = (y * W * S + max(x0, 0)) * 3
            buf[a:a + len(row)] = row


def vgrad(x0, y0, x1, y1, top, bot):
    steps = max(1, int(y1 - y0))
    for i in range(steps):
        t = i / steps
        c = tuple(int(top[k] + (bot[k] - top[k]) * t) for k in range(3))
        rect(x0, y0 + i, x1, y0 + i + 1, c)


def ellipse(cx, cy, rx, ry, c):
    for y in range(int((cy - ry) * S), int((cy + ry) * S) + 1):
        dy = (y / S - cy) / ry
        if abs(dy) > 1:
            continue
        dx = rx * math.sqrt(1 - dy * dy)
        rect(cx - dx, y / S, cx + dx, y / S + 1 / S, c)


def circle(cx, cy, r, c):
    ellipse(cx, cy, r, r, c)


def polygon(pts, c):
    ys = [p[1] for p in pts]
    for y in range(int(min(ys) * S), int(max(ys) * S) + 1):
        yy = y / S
        nodes = []
        for i in range(len(pts)):
            x0, y0 = pts[i]
            x1, y1 = pts[(i + 1) % len(pts)]
            if (y0 <= yy < y1) or (y1 <= yy < y0):
                nodes.append(x0 + (yy - y0) / (y1 - y0) * (x1 - x0))
        nodes.sort()
        for i in range(0, len(nodes) - 1, 2):
            rect(nodes[i], yy, nodes[i + 1], yy + 1 / S, c)


def rrect(x0, y0, x1, y1, r, c):
    rect(x0 + r, y0, x1 - r, y1, c)
    rect(x0, y0 + r, x1, y1 - r, c)
    for cx, cy in ((x0 + r, y0 + r), (x1 - r, y0 + r),
                   (x0 + r, y1 - r), (x1 - r, y1 - r)):
        circle(cx, cy, r, c)


def line(x0, y0, x1, y1, thick, c):
    steps = max(int(math.hypot(x1 - x0, y1 - y0)), 1) * 2
    for i in range(steps + 1):
        t = i / steps
        circle(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, thick / 2, c)


def curve(p0, p1, p2, thick, c):
    steps = 90
    prev = p0
    for i in range(1, steps + 1):
        t = i / steps
        x = (1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * p1[0] + t * t * p2[0]
        y = (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * p1[1] + t * t * p2[1]
        line(prev[0], prev[1], x, y, thick, c)
        prev = (x, y)


def arc(cx, cy, r, a0, a1, thick, c, ry=None):
    ry = r if ry is None else ry
    steps = 90
    prev = None
    for i in range(steps + 1):
        a = math.radians(a0 + (a1 - a0) * i / steps)
        p = (cx + r * math.cos(a), cy + ry * math.sin(a))
        if prev:
            line(prev[0], prev[1], p[0], p[1], thick, c)
        prev = p


def paw_print(cx, cy, s, c, flip=1):
    ellipse(cx, cy, 17 * s, 13 * s, c)
    for dx, dy in ((-20, -13), (-7, -19), (7, -19), (20, -13)):
        ellipse(cx + dx * s * flip, cy + dy * s, 6.5 * s, 8.5 * s, c)


def draw():
    # ---- sunlit kitchen wall ----
    vgrad(0, 0, 1024, 712, (253, 238, 205), (246, 205, 158))
    for x in range(0, 1025, 128):                      # faint wall panels
        line(x, 0, x, 712, 3, (240, 214, 172))
    # window, top left, with morning sun
    rrect(52, 56, 356, 392, 16, (255, 251, 240))
    vgrad(72, 76, 336, 372, (168, 220, 246), (255, 236, 180))
    circle(150, 150, 44, (255, 214, 92))
    circle(150, 150, 58, (255, 226, 140))
    circle(150, 150, 44, (255, 214, 92))
    for cx, cy, rx in ((258, 128, 52), (292, 118, 38), (138, 286, 46), (182, 274, 36)):
        ellipse(cx, cy, rx, 22, (255, 255, 252))
    ellipse(232, 392, 104, 40, (146, 196, 128))        # hills
    ellipse(128, 396, 58, 32, (116, 178, 108))
    rect(194, 76, 214, 372, (255, 251, 240))
    rect(72, 214, 336, 234, (255, 251, 240))
    rect(40, 388, 368, 410, (214, 164, 112))           # sill
    # plant on the sill
    polygon([(286, 388), (338, 388), (328, 340), (296, 340)], (206, 104, 78))
    rect(290, 330, 334, 344, (178, 84, 62))
    for ang in (-70, -40, -10, 25, 55):
        a = math.radians(ang - 90)
        ex, ey = 312 + 52 * math.cos(a), 332 + 52 * math.sin(a)
        line(312, 334, ex, ey, 7, (86, 158, 92))
        ellipse(ex, ey, 17, 10, (104, 182, 104))
    # framed fish picture, top right
    rrect(700, 64, 952, 252, 10, (146, 98, 64))
    rrect(716, 80, 936, 236, 6, (224, 242, 240))
    ellipse(812, 158, 74, 34, (96, 170, 200))
    polygon([(878, 158), (920, 122), (920, 194)], (76, 148, 184))
    circle(772, 148, 7, (34, 52, 66))
    arc(756, 158, 18, -60, 60, 5, (255, 255, 255))
    for bx, by in ((742, 104), (902, 100), (884, 210)):
        circle(bx, by, 9, (255, 255, 255))
        circle(bx - 3, by - 3, 3, (190, 224, 232))
    # shelf with spare mugs
    rect(648, 330, 986, 348, (170, 118, 76))
    rect(648, 330, 986, 338, (196, 142, 94))
    for mx, mc in ((684, (232, 110, 100)), (772, (96, 170, 200)), (860, (246, 190, 80))):
        rrect(mx, 276, mx + 56, 330, 8, mc)
        arc(mx + 62, 302, 17, -80, 80, 8, mc)
        rect(mx + 8, 292, mx + 48, 304, (255, 246, 228))
    # bunting
    curve((380, 40), (540, 118), (700, 44), 4, (190, 140, 100))
    for i, bc in enumerate(((240, 128, 120), (250, 196, 96), (140, 200, 150),
                            (120, 180, 220), (240, 160, 190))):
        bx = 428 + i * 58
        by = 74 + int(26 * math.sin(i / 4 * math.pi))
        polygon([(bx, by), (bx + 42, by - 4), (bx + 21, by + 44)], bc)

    # ---- wooden table ----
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

    # soft shadow under cat and mug
    ellipse(398, 742, 240, 40, (150, 100, 60))
    ellipse(772, 806, 210, 34, (150, 100, 60))

    # ---- tail curling round the left, tip twitching up ----
    for i in range(46):
        t = i / 45
        x = 250 - 96 * math.sin(t * math.pi * 0.85)
        y = 724 - 190 * t
        circle(x, y, 30 - 9 * t, fur)
    for i in range(6, 44, 9):                          # tail stripes
        t = i / 45
        x = 250 - 96 * math.sin(t * math.pi * 0.85)
        y = 724 - 190 * t
        circle(x, y, 26 - 8 * t, fur_d)
        circle(x + 8, y - 6, 20 - 6 * t, fur)
    circle(158, 522, 22, fur_dd)

    # ---- body, sitting bolt upright ----
    ellipse(404, 612, 188, 158, fur)
    ellipse(404, 640, 122, 118, cream)                 # belly
    ellipse(252, 690, 86, 58, fur)                     # haunches
    ellipse(556, 690, 86, 58, fur)
    for sx in (216, 252, 556, 592):                    # haunch stripes
        arc(sx, 676, 30, 200, 330, 9, fur_d, ry=20)
    # hind paws planted neatly in front, toes together
    for px in (300, 508):
        ellipse(px, 738, 62, 30, cream)
        for tx in (-24, 0, 24):
            line(px + tx, 720, px + tx, 742, 5, fur_d)
    # collar + bell
    arc(404, 512, 104, 18, 162, 20, (226, 92, 92), ry=66)
    circle(404, 584, 20, (250, 200, 80))
    circle(397, 576, 6, (255, 236, 170))
    line(388, 590, 420, 590, 5, (190, 140, 50))

    # ---- head ----
    polygon([(272, 330), (258, 168), (398, 252)], fur)     # ears
    polygon([(536, 330), (550, 168), (410, 252)], fur)
    polygon([(292, 302), (286, 206), (366, 258)], pink)
    polygon([(516, 302), (522, 206), (442, 258)], pink)
    ellipse(404, 392, 176, 150, fur)
    ellipse(404, 452, 104, 76, cream)                      # muzzle
    for sx in (344, 404, 464):                             # forehead stripes
        line(sx, 252, sx, 302, 15, fur_d)
    for sx, sy, d in ((244, 404, 1), (564, 404, -1)):      # cheek stripes
        line(sx, sy, sx + 34 * d, sy + 10, 11, fur_d)
        line(sx + 6 * d, sy + 36, sx + 38 * d, sy + 40, 11, fur_d)
    # raised innocent brows
    arc(330, 356, 42, 205, 335, 9, fur_dd, ry=26)
    arc(478, 356, 42, 205, 335, 9, fur_dd, ry=26)
    # big eyes, pupils slid hard away from the mug (to the left)
    for ex in (330, 478):
        ellipse(ex, 398, 40, 44, (255, 255, 252))
        circle(ex - 17, 390, 21, (74, 148, 96))
        circle(ex - 17, 390, 11, (30, 34, 38))
        circle(ex - 24, 380, 6, (255, 255, 255))
        arc(ex, 398, 41, 180, 360, 7, fur_dd, ry=45)
    # nose + tiny 'who, me?' mouth
    polygon([(386, 450), (422, 450), (404, 470)], (232, 110, 130))
    curve((404, 470), (404, 486), (382, 488), 6, (140, 96, 96))
    curve((404, 470), (404, 486), (426, 488), 6, (140, 96, 96))
    ellipse(404, 502, 13, 9, (150, 84, 92))                 # small open o
    ellipse(282, 466, 30, 17, (250, 186, 176))              # blush
    ellipse(526, 466, 30, 17, (250, 186, 176))
    for wy, tilt in ((440, -16), (462, 0), (484, 16)):      # whiskers
        line(318, wy, 196, wy + tilt, 5, (255, 252, 244))
        line(490, wy, 612, wy + tilt, 5, (255, 252, 244))
    # one bead of sweat: the only confession
    ellipse(586, 300, 15, 22, (150, 214, 240))
    polygon([(572, 292), (600, 292), (586, 258)], (150, 214, 240))
    circle(580, 296, 5, (235, 250, 255))

    # ---- both front paws raised: 'wasn't me' ----
    line(268, 596, 196, 470, 58, fur)
    line(540, 596, 612, 470, 58, fur)
    for px, py in ((188, 446), (620, 446)):
        ellipse(px, py, 46, 52, cream)
        ellipse(px, py + 16, 20, 16, pink)                 # main pad
        for dx, dy in ((-26, -22), (0, -32), (26, -22)):
            ellipse(px + dx, py + dy, 11, 14, pink)        # toe beans

    # speech bubble with a single innocent '?'
    ellipse(700, 176, 74, 62, (255, 255, 252))
    polygon([(648, 216), (616, 262), (682, 230)], (255, 255, 252))
    arc(700, 162, 26, 180, 430, 13, (96, 104, 122), ry=30)
    line(700, 188, 700, 196, 13, (96, 104, 122))
    circle(700, 218, 8, (96, 104, 122))

    # ---- the crime scene: mug on its side ----
    coffee = (94, 52, 30)
    coffee_l = (140, 84, 44)
    # glossy puddle spreading from the mug mouth toward the viewer
    for cx, cy, rx, ry in ((700, 824, 240, 58), (596, 856, 170, 46),
                           (812, 862, 180, 48), (700, 892, 260, 44),
                           (520, 812, 96, 30), (916, 812, 92, 28)):
        ellipse(cx, cy, rx, ry, coffee)
    for cx, cy, rx, ry in ((660, 812, 150, 30), (760, 876, 170, 24)):
        ellipse(cx, cy, rx, ry, coffee_l)
    ellipse(628, 800, 74, 14, (196, 138, 92))              # glossy highlight
    ellipse(838, 852, 56, 10, (196, 138, 92))
    for dx, dy, r in ((452, 846, 13), (486, 884, 9), (958, 880, 12),
                      (928, 924, 8), (560, 926, 10), (700, 952, 8)):
        ellipse(dx, dy, r * 1.7, r, coffee)                # splashes
    # drip running off the table edge
    line(884, 900, 884, 986, 20, coffee)
    ellipse(884, 996, 17, 22, coffee)
    circle(884, 986, 6, coffee_l)
    # saucer, flipped and slid away
    ellipse(612, 762, 86, 22, (238, 232, 220))
    ellipse(612, 754, 62, 15, (252, 248, 238))
    ellipse(612, 754, 34, 8, coffee_l)
    # spoon flung aside
    line(920, 742, 986, 700, 10, (196, 204, 214))
    ellipse(912, 748, 26, 16, (214, 222, 232))
    ellipse(912, 748, 16, 9, coffee_l)
    # mug body lying horizontal, mouth facing the cat
    polygon([(672, 682), (856, 664), (856, 786), (672, 800)], (250, 248, 242))
    ellipse(856, 725, 34, 61, (238, 232, 222))             # base
    ellipse(856, 725, 20, 44, (220, 212, 198))
    polygon([(720, 678), (792, 671), (792, 792), (720, 797)], (232, 110, 100))
    circle(756, 732, 27, (255, 246, 228))                  # heart-ish badge
    circle(743, 722, 13, (232, 110, 100))
    circle(769, 722, 13, (232, 110, 100))
    polygon([(731, 728), (781, 728), (756, 756)], (232, 110, 100))
    ellipse(672, 741, 40, 60, (252, 250, 246))             # rim
    ellipse(672, 741, 30, 49, coffee)                      # coffee inside
    ellipse(664, 716, 13, 20, coffee_l)
    # handle sticking up
    arc(812, 668, 42, 180, 360, 17, (250, 248, 242), ry=40)
    arc(812, 668, 42, 180, 360, 6, (220, 212, 198), ry=40)
    # last stream pouring from the mouth into the puddle
    curve((652, 772), (640, 806), (646, 836), 17, coffee)
    curve((652, 772), (640, 806), (646, 836), 7, coffee_l)
    # steam curls still rising off the spill
    for sx in (700, 792):
        curve((sx, 648), (sx - 26, 600), (sx + 4, 552), 9, (255, 252, 246))
        curve((sx + 4, 552), (sx + 30, 512), (sx + 2, 474), 9, (255, 252, 246))
    # scattered coffee beans
    for bx, by in ((540, 902), (596, 946), (872, 944), (472, 790), (966, 796)):
        ellipse(bx, by, 17, 12, (110, 64, 38))
        curve((bx - 12, by), (bx, by - 6), (bx + 12, by), 4, (70, 40, 24))
    # the evidence: coffee paw-prints trailing from mug to cat
    paw_print(596, 726, 0.95, coffee)
    paw_print(540, 762, 0.9, coffee)
    paw_print(584, 796, 0.85, coffee)
    paw_print(512, 820, 0.8, coffee_l)


def write_png(path):
    raw = bytearray()
    for y in range(H):
        raw.append(0)
        for x in range(W):
            r = g = b = 0
            for dy in range(S):
                base = ((y * S + dy) * W * S + x * S) * 3
                for dx in range(S):
                    i = base + dx * 3
                    r += buf[i]
                    g += buf[i + 1]
                    b += buf[i + 2]
            raw += bytes((r // 4, g // 4, b // 4))

    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data
                + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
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
    print("entry.png %dx%d %d bytes in %s" % (W, H, size, out_dir))


if __name__ == "__main__":
    main()
