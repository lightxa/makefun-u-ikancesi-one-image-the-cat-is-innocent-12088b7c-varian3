#!/usr/bin/env python3
"""The Star Gives It Away.

One flat picture, drawn with the standard library only: a cat sits
perfectly composed in front of a Christmas tree lying on its side,
wearing the tree's gold star crookedly on its own head.  No caption;
the star is the whole confession.

Writes a deterministic 1024x1024 PNG to /output/entry.png (falling back
to ./entry.png when /output is not writable, e.g. a local test run).
"""

import math
import os
import struct
import zlib

W = H = 1024
SS = 2  # supersampling factor, box-downsampled for clean edges


def hexcol(s):
    return (int(s[1:3], 16), int(s[3:5], 16), int(s[5:7], 16))


class Canvas:
    def __init__(self, w, h, bg):
        self.w, self.h = w, h
        self.px = bytearray(bytes(bg) * (w * h))

    def _span(self, y, x0, x1, col):
        if y < 0 or y >= self.h:
            return
        x0 = max(0, x0)
        x1 = min(self.w - 1, x1)
        if x1 < x0:
            return
        i = (y * self.w + x0) * 3
        self.px[i:i + (x1 - x0 + 1) * 3] = bytes(col) * (x1 - x0 + 1)

    def rect(self, x0, y0, x1, y1, col):
        for y in range(int(y0), int(y1) + 1):
            self._span(y, int(x0), int(x1), col)

    def ellipse(self, cx, cy, rx, ry, col):
        for y in range(int(cy - ry), int(cy + ry) + 1):
            t = (y - cy) / ry
            if abs(t) > 1:
                continue
            dx = rx * math.sqrt(1 - t * t)
            self._span(y, int(cx - dx), int(cx + dx), col)

    def circle(self, cx, cy, r, col):
        self.ellipse(cx, cy, r, r, col)

    def polygon(self, pts, col):
        ys = [p[1] for p in pts]
        for y in range(int(min(ys)), int(max(ys)) + 1):
            nodes = []
            for i in range(len(pts)):
                x0, y0 = pts[i]
                x1, y1 = pts[(i + 1) % len(pts)]
                if (y0 <= y < y1) or (y1 <= y < y0):
                    nodes.append(x0 + (y - y0) * (x1 - x0) / (y1 - y0))
            nodes.sort()
            for i in range(0, len(nodes) - 1, 2):
                self._span(y, int(nodes[i]), int(nodes[i + 1]), col)

    def line(self, x0, y0, x1, y1, width, col):
        """Thick round-capped segment, stamped along its length."""
        dist = math.hypot(x1 - x0, y1 - y0)
        steps = max(1, int(dist / max(1.0, width * 0.25)))
        for i in range(steps + 1):
            t = i / steps
            self.circle(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, width / 2, col)

    def polyline(self, pts, width, col):
        for i in range(len(pts) - 1):
            self.line(pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1], width, col)

    def arc(self, cx, cy, rx, ry, a0, a1, width, col):
        steps = 48
        pts = [(cx + rx * math.cos(a0 + (a1 - a0) * i / steps),
                cy + ry * math.sin(a0 + (a1 - a0) * i / steps))
               for i in range(steps + 1)]
        self.polyline(pts, width, col)

    def star(self, cx, cy, r_out, r_in, rot, col):
        pts = []
        for i in range(10):
            r = r_out if i % 2 == 0 else r_in
            a = rot + i * math.pi / 5
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
        self.polygon(pts, col)


def downsample(cv):
    """Box-downsample the supersampled canvas to W x H bytes."""
    out = bytearray(W * H * 3)
    src, sw = cv.px, cv.w
    for y in range(H):
        for x in range(W):
            o = (y * W + x) * 3
            for c in range(3):
                s = 0
                for dy in range(SS):
                    base = ((y * SS + dy) * sw + x * SS) * 3 + c
                    for dx in range(SS):
                        s += src[base + dx * 3]
                out[o + c] = s // (SS * SS)
    return bytes(out)


def write_png(path, raw):
    def chunk(tag, data):
        body = tag + data
        return struct.pack(">I", len(data)) + body + struct.pack(">I", zlib.crc32(body))

    scan = b"".join(b"\x00" + raw[y * W * 3:(y + 1) * W * 3] for y in range(H))
    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(scan, 9))
           + chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(png)
    return len(png)


# Palette
CREAM = hexcol("#f6e7c8")
WALL_SHADOW = hexcol("#ecd9ae")
FLOOR = hexcol("#a85b3c")
FLOOR_DARK = hexcol("#8f4a30")
RUG = hexcol("#b3312c")
RUG_RING = hexcol("#d9a441")
PINE = hexcol("#1e6b46")
PINE_DARK = hexcol("#14532f")
PINE_LIGHT = hexcol("#2e8b57")
TRUNK = hexcol("#6e4226")
GOLD = hexcol("#f4b41a")
GOLD_DARK = hexcol("#d18f06")
RED = hexcol("#d7263d")
TEAL = hexcol("#1b9aaa")
PINK = hexcol("#ef6f9c")
ORANGE = hexcol("#f08a24")
ORANGE_DARK = hexcol("#c95f0e")
CAT_CREAM = hexcol("#fff3dd")
INK = hexcol("#2b2118")
WHITE = hexcol("#ffffff")


def s(v):
    return v * SS


def draw_room(cv):
    cv.rect(0, 0, s(W), s(760), CREAM)
    cv.rect(0, s(760), s(W), s(H), FLOOR)
    for x in range(0, W, 170):  # floorboards
        cv.line(s(x), s(760), s(x - 60), s(H), s(5), FLOOR_DARK)
    cv.line(0, s(760), s(W), s(760), s(8), WALL_SHADOW)
    # round rug the scene sits on
    cv.ellipse(s(512), s(905), s(470), s(105), RUG)
    cv.ellipse(s(512), s(905), s(405), s(82), RUG_RING)
    cv.ellipse(s(512), s(905), s(345), s(62), RUG)


def draw_fallen_tree(cv):
    """The tree, unmistakably on its side: one long green triangle
    pointing left, trunk and tipped stand at the right."""
    # (no ground shadow: the rug already grounds the scene)
    # layered branches, widest at the trunk end
    cv.polygon([(s(28), s(700)), (s(880), s(355)), (s(880), s(960))], PINE_DARK)
    cv.polygon([(s(105), s(700)), (s(845), s(420)), (s(845), s(925))], PINE)
    cv.polygon([(s(200), s(700)), (s(800), s(500)), (s(800), s(875))], PINE_LIGHT)
    cv.polygon([(s(320), s(700)), (s(745), s(580)), (s(745), s(815))], PINE)
    # bare tip where the star used to be
    cv.line(s(28), s(700), s(95), s(700), s(14), PINE_DARK)
    # scalloped branch edges so the triangle reads as pine, not a door
    for i in range(17):
        t = i / 16
        x = 60 + 800 * t
        top_y = 700 - 315 * t
        bot_y = 700 + 240 * t
        r = 20 + 26 * t
        cv.circle(s(x), s(top_y + r * 0.45), s(r), PINE_DARK if i % 2 else PINE)
        cv.circle(s(x), s(bot_y - r * 0.45), s(r), PINE if i % 2 else PINE_DARK)
    # branch strokes fanning from the spine
    for x, y in [(220, 610), (380, 545), (540, 480), (700, 425),
                 (220, 795), (380, 845), (540, 890), (700, 925)]:
        cv.line(s(x - 90), s(700), s(x), s(y), s(8), PINE_DARK)
    # trunk, cut end showing, stand gone with the fall
    cv.rect(s(845), s(678), s(940), s(768), TRUNK)
    cv.ellipse(s(945), s(723), s(24), s(48), hexcol("#c89b6a"))
    cv.ellipse(s(945), s(723), s(12), s(26), TRUNK)
    # gold tinsel dotted diagonally across the branches
    for x0, y0, x1, y1 in [(150, 655, 235, 790), (335, 565, 445, 850),
                           (535, 485, 665, 895), (725, 420, 835, 915)]:
        for i in range(13):
            t = i / 12
            cv.circle(s(x0 + (x1 - x0) * t), s(y0 + (y1 - y0) * t), s(9), GOLD)
    # baubles still hanging on, and a few that escaped onto the floor
    for x, y, r, col in [(175, 665, 27, RED), (265, 770, 25, TEAL),
                         (360, 600, 26, GOLD), (455, 800, 27, RED),
                         (620, 555, 25, TEAL), (700, 825, 26, GOLD),
                         (800, 540, 25, RED), (800, 855, 24, TEAL),
                         (735, 665, 24, RED), (250, 655, 23, GOLD)]:
        cv.circle(s(x), s(y), s(r), col)
        cv.circle(s(x - r * 0.35), s(y - r * 0.35), s(r * 0.28), WHITE)
    for x, y, r, col in [(140, 905, 27, RED), (255, 945, 24, GOLD),
                         (835, 930, 26, TEAL), (930, 885, 24, RED)]:
        cv.circle(s(x), s(y), s(r), col)
        cv.circle(s(x - r * 0.35), s(y - r * 0.35), s(r * 0.28), WHITE)


def draw_cat(cv):
    """The suspect: huge, upright, paws together, eyes serenely shut,
    chin up -- and the tree's star perched crooked on its head."""
    # tail curling round the front, tinsel still tangled in it
    tail = [(660, 860), (790, 905), (865, 845), (855, 745), (790, 690)]
    cv.polyline([(s(x), s(y)) for x, y in tail], s(66), ORANGE)
    cv.circle(s(790), s(690), s(34), ORANGE_DARK)
    for x, y in [(815, 880), (862, 795), (830, 712)]:
        cv.line(s(x - 26), s(y + 18), s(x + 26), s(y - 18), s(13), ORANGE_DARK)
    for i in range(9):  # gold tinsel dots along the tail
        t = i / 8
        x = 680 + 175 * math.sin(t * 2.4)
        y = 875 - 165 * t
        cv.circle(s(x), s(y), s(9), GOLD)

    # haunches and body
    cv.ellipse(s(325), s(825), s(100), s(115), ORANGE_DARK)
    cv.ellipse(s(675), s(825), s(100), s(115), ORANGE_DARK)
    cv.ellipse(s(500), s(685), s(218), s(258), ORANGE)
    cv.ellipse(s(500), s(735), s(128), s(178), CAT_CREAM)
    # neat front legs, paws placed together like a choirboy
    cv.line(s(452), s(745), s(452), s(895), s(72), ORANGE)
    cv.line(s(548), s(745), s(548), s(895), s(72), ORANGE)
    cv.ellipse(s(452), s(912), s(56), s(40), CAT_CREAM)
    cv.ellipse(s(548), s(912), s(56), s(40), CAT_CREAM)
    for x in (452, 548):
        cv.line(s(x - 18), s(895), s(x - 18), s(925), s(7), ORANGE_DARK)
        cv.line(s(x + 18), s(895), s(x + 18), s(925), s(7), ORANGE_DARK)
    # body stripes
    for x, y in [(330, 620), (322, 700), (670, 620), (678, 700)]:
        cv.line(s(x - 34), s(y), s(x + 34), s(y + 16), s(15), ORANGE_DARK)

    # ears
    cv.polygon([(s(360), s(300)), (s(385), s(105)), (s(505), s(215))], ORANGE)
    cv.polygon([(s(640), s(300)), (s(615), s(105)), (s(495), s(215))], ORANGE)
    cv.polygon([(s(392), s(262)), (s(405), s(155)), (s(468), s(222))], PINK)
    cv.polygon([(s(608), s(262)), (s(595), s(155)), (s(532), s(222))], PINK)

    # head
    cv.circle(s(500), s(372), s(183), ORANGE)
    cv.ellipse(s(500), s(455), s(105), s(78), CAT_CREAM)
    for x in (448, 500, 552):  # forehead stripes
        cv.line(s(x), s(205), s(x), s(262), s(16), ORANGE_DARK)
    for x, y in [(338, 420), (662, 420)]:  # cheek stripes
        cv.line(s(x - 30), s(y), s(x + 30), s(y + 12), s(13), ORANGE_DARK)
    cv.ellipse(s(382), s(452), s(34), s(20), PINK)   # blush
    cv.ellipse(s(618), s(452), s(34), s(20), PINK)

    # the innocent face: raised brows, eyes shut, tiny smug mouth
    cv.arc(s(425), s(368), s(44), s(32), math.pi * 0.12, math.pi * 0.88, s(13), INK)
    cv.arc(s(575), s(368), s(44), s(32), math.pi * 0.12, math.pi * 0.88, s(13), INK)
    cv.polygon([(s(478), s(438)), (s(522), s(438)), (s(500), s(464))], PINK)
    cv.arc(s(478), s(468), s(24), s(20), math.pi * 0.05, math.pi * 0.95, s(9), INK)
    cv.arc(s(522), s(468), s(24), s(20), math.pi * 0.05, math.pi * 0.95, s(9), INK)
    for side in (-1, 1):  # whiskers
        for dy, tilt in [(-16, -14), (4, 0), (24, 14)]:
            cv.line(s(500 + side * 92), s(448 + dy),
                    s(500 + side * 215), s(448 + dy + tilt), s(7), INK)

    # THE evidence: the tree-topper star, worn crooked like a hat
    cv.star(s(632), s(158), s(108), s(46), -math.pi / 2 + 0.48, GOLD_DARK)
    cv.star(s(632), s(152), s(100), s(42), -math.pi / 2 + 0.48, GOLD)
    cv.circle(s(632), s(152), s(17), GOLD_DARK)


def main():
    cv = Canvas(W * SS, H * SS, CREAM)
    draw_room(cv)
    draw_fallen_tree(cv)
    draw_cat(cv)
    raw = downsample(cv)
    out = "/output/entry.png"
    try:
        os.makedirs("/output", exist_ok=True)
        size = write_png(out, raw)
    except OSError:
        out = os.path.join(os.getcwd(), "entry.png")
        size = write_png(out, raw)
    print(f"wrote {out} {W}x{H} {size} bytes")


if __name__ == "__main__":
    main()
