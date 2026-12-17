#!/usr/bin/env python3
"""Deny Everything: a cat caught on the keyboard, blaming the mouse.

Pure standard-library rasterizer: the scene is painted into a 2x
supersampled RGB buffer with scanline shape fills, box-downsampled
for anti-aliasing, and encoded as a PNG with zlib + struct.
No PIL, no randomness, no clock -- same bytes every run.
"""

import math
import os
import struct
import zlib

SIZE = 1024          # final image is SIZE x SIZE
SS = 2               # supersampling factor
DW = SIZE * SS       # drawing-buffer width/height
buf = bytearray(DW * DW * 3)


# ---------------------------------------------------------------- raster core
def _run(y, x0, x1, rgb):
    """Paint one horizontal run of pixels (drawing-buffer coords)."""
    if y < 0 or y >= DW:
        return
    x0 = max(0, x0)
    x1 = min(DW - 1, x1)
    if x1 < x0:
        return
    start = (y * DW + x0) * 3
    buf[start:start + (x1 - x0 + 1) * 3] = bytes(rgb) * (x1 - x0 + 1)


def rect(x, y, w, h, rgb):
    for yy in range(int(y * SS), int((y + h) * SS)):
        _run(yy, int(x * SS), int((x + w) * SS) - 1, rgb)


def ellipse(cx, cy, rx, ry, rgb):
    y0, y1 = int((cy - ry) * SS), int((cy + ry) * SS)
    for yy in range(y0, y1 + 1):
        t = ((yy / SS) - cy) / ry
        if abs(t) >= 1.0:
            continue
        dx = rx * math.sqrt(1.0 - t * t)
        _run(yy, int((cx - dx) * SS), int((cx + dx) * SS), rgb)


def circle(cx, cy, r, rgb):
    ellipse(cx, cy, r, r, rgb)


def rrect(x, y, w, h, r, rgb):
    """Rounded rectangle, scanline by scanline."""
    for yy in range(int(y * SS), int((y + h) * SS)):
        py = yy / SS
        inset = 0.0
        if py < y + r:
            d = (y + r) - py
            inset = r - math.sqrt(max(0.0, r * r - d * d))
        elif py > y + h - r:
            d = py - (y + h - r)
            inset = r - math.sqrt(max(0.0, r * r - d * d))
        _run(yy, int((x + inset) * SS), int((x + w - inset) * SS) - 1, rgb)


def poly(points, rgb):
    """Filled polygon via scanline edge crossings."""
    ys = [p[1] for p in points]
    for yy in range(int(min(ys) * SS), int(max(ys) * SS) + 1):
        py = yy / SS
        hits = []
        n = len(points)
        for i in range(n):
            x1, y1 = points[i]
            x2, y2 = points[(i + 1) % n]
            if (y1 <= py < y2) or (y2 <= py < y1):
                hits.append(x1 + (py - y1) * (x2 - x1) / (y2 - y1))
        hits.sort()
        for i in range(0, len(hits) - 1, 2):
            _run(yy, int(hits[i] * SS), int(hits[i + 1] * SS), rgb)


def capsule(x1, y1, x2, y2, width, rgb):
    """Thick line with round caps: stamp circles along the segment."""
    dist = math.hypot(x2 - x1, y2 - y1)
    steps = max(1, int(dist * 2))
    for i in range(steps + 1):
        t = i / steps
        circle(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t, width / 2, rgb)


def arc(cx, cy, rx, ry, a0, a1, width, rgb):
    """Elliptical arc (degrees, 0 = east, growing clockwise)."""
    steps = max(8, int(abs(a1 - a0) * 2))
    for i in range(steps + 1):
        a = math.radians(a0 + (a1 - a0) * i / steps)
        circle(cx + rx * math.cos(a), cy + ry * math.sin(a), width / 2, rgb)


def gradient(top, bottom):
    for yy in range(DW):
        t = yy / (DW - 1)
        rgb = tuple(int(top[i] + (bottom[i] - top[i]) * t) for i in range(3))
        _run(yy, 0, DW - 1, rgb)


# ---------------------------------------------------------------- tiny font
# 5x7 glyphs, only the characters the gibberish needs.
FONT = {
    "a": ["01110", "10001", "10001", "11111", "10001", "10001", "10001"],
    "s": ["01111", "10000", "10000", "01110", "00001", "00001", "11110"],
    "d": ["11110", "10001", "10001", "10001", "10001", "10001", "11110"],
    "f": ["11111", "10000", "10000", "11110", "10000", "10000", "10000"],
    "g": ["01110", "10001", "10000", "10111", "10001", "10001", "01111"],
    "h": ["10001", "10001", "10001", "11111", "10001", "10001", "10001"],
    "j": ["00111", "00010", "00010", "00010", "00010", "10010", "01100"],
    "k": ["10001", "10010", "10100", "11000", "10100", "10010", "10001"],
    "l": ["10000", "10000", "10000", "10000", "10000", "10000", "11111"],
    "q": ["01110", "10001", "10001", "10001", "10101", "10010", "01101"],
    "w": ["10001", "10001", "10001", "10101", "10101", "11011", "10001"],
    "e": ["11111", "10000", "10000", "11110", "10000", "10000", "11111"],
    "r": ["11110", "10001", "10001", "11110", "10100", "10010", "10001"],
    "t": ["11111", "00100", "00100", "00100", "00100", "00100", "00100"],
    "y": ["10001", "10001", "01010", "00100", "00100", "00100", "00100"],
    "u": ["10001", "10001", "10001", "10001", "10001", "10001", "01110"],
    "i": ["01110", "00100", "00100", "00100", "00100", "00100", "01110"],
    "o": ["01110", "10001", "10001", "10001", "10001", "10001", "01110"],
    "p": ["11110", "10001", "10001", "11110", "10000", "10000", "10000"],
    "z": ["11111", "00001", "00010", "00100", "01000", "10000", "11111"],
    "x": ["10001", "01010", "00100", "00100", "00100", "01010", "10001"],
    "c": ["01110", "10001", "10000", "10000", "10000", "10001", "01110"],
    "v": ["10001", "10001", "10001", "10001", "10001", "01010", "00100"],
    "b": ["11110", "10001", "10001", "11110", "10001", "10001", "11110"],
    "n": ["10001", "11001", "10101", "10011", "10001", "10001", "10001"],
    "m": ["10001", "11011", "10101", "10101", "10001", "10001", "10001"],
    ";": ["00110", "00110", "00000", "00000", "00110", "00100", "01000"],
    ",": ["00000", "00000", "00000", "00000", "00110", "00100", "01000"],
    ".": ["00000", "00000", "00000", "00000", "00000", "00110", "00110"],
    " ": ["00000"] * 7,
}


def text(x, y, s, scale, rgb):
    cx = x
    for ch in s:
        glyph = FONT.get(ch, FONT[" "])
        for row_i, row in enumerate(glyph):
            for col_i, bit in enumerate(row):
                if bit == "1":
                    rect(cx + col_i * scale, y + row_i * scale,
                         scale, scale, rgb)
        cx += 6 * scale
    return cx


# ---------------------------------------------------------------- palette
INK = (43, 30, 46)          # cartoon outline, deep plum-brown
WALL_TOP = (38, 44, 84)
WALL_BOT = (24, 28, 58)
DESK = (96, 62, 74)
DESK_EDGE = (74, 46, 58)
SCREEN = (168, 232, 226)
SCREEN_BAR = (110, 190, 196)
SCREEN_INK = (24, 84, 96)
MONITOR = (30, 32, 48)
FUR = (244, 150, 62)        # ginger tabby
FUR_DARK = (205, 105, 38)
CREAM = (255, 238, 214)
PINK = (244, 130, 150)
KEY = (226, 230, 240)
KEY_DARK = (52, 56, 78)
KEY_HIT = (255, 205, 84)    # keys currently being sat on
WHITE = (255, 255, 255)
PUPIL = (26, 22, 34)
MOUSE_GREY = (150, 158, 180)
BLUSH = (250, 160, 140)


def draw_monitor():
    rrect(70, 36, 884, 330, 26, INK)
    rrect(82, 48, 860, 306, 20, MONITOR)
    rrect(102, 68, 820, 266, 12, SCREEN)
    rect(102, 68, 820, 40, SCREEN_BAR)
    for i, c in enumerate([(240, 110, 110), (250, 200, 90), (120, 210, 140)]):
        circle(132 + i * 38, 88, 11, c)
    # the gibberish the cat just typed, line after line
    # full-width lines, so gibberish peeks out on BOTH sides of the head
    lines = [
        "asdfghjkl;;;;asdfghjkl;;;;asdf",
        "qwertyuiop qwertyuiop qwertyui",
        "zxcvbnm,,,,zxcvbnm,,,,zxcvbnm,",
        "aaaa ssss dddd ffff gggg hhhh ",
        "hjkl; hjkl; hjkl; hjkl; hjkl; ",
    ]
    for i, line in enumerate(lines):
        text(122, 126 + i * 42, line, 4, SCREEN_INK)
    # red cursor block at the end of the last line, clear of the head
    rect(122 + 30 * 24, 126 + 4 * 42, 18, 28, (220, 70, 90))


def draw_keyboard():
    # board, slightly wider than the cat so the crime scene reads
    rrect(66, 806, 724, 178, 24, INK)
    rrect(76, 816, 704, 158, 18, KEY_DARK)
    rows = [
        (836, 13, 0),
        (880, 13, 18),
        (924, 12, 36),
    ]
    for ri, (ky, count, offset) in enumerate(rows):
        for i in range(count):
            kx = 96 + offset + i * 52
            if kx + 44 > 768:
                break
            # the cluster under the planted paw lights up
            hit = 190 < kx < 540 and ri >= 1
            rrect(kx, ky, 44, 34, 7, KEY_HIT if hit else KEY)
    # spacebar
    rrect(300, 924, 300, 34, 7, KEY)


def draw_mouse():
    # wireless mouse: the accused. A tiny red LED, caught red-handed too.
    ellipse(888, 906, 74, 62, INK)
    ellipse(888, 900, 66, 55, MOUSE_GREY)
    capsule(888, 852, 888, 900, 7, INK)          # button split
    ellipse(888, 876, 10, 18, INK)               # scroll wheel
    ellipse(888, 874, 6, 13, (90, 98, 124))
    circle(888, 928, 7, (230, 70, 80))           # glowing LED


def draw_cat():
    cx = 448  # cat sits left of centre, leaving room for the accused mouse

    # tail curling out on the left, tip flicking up
    capsule(cx - 210, 800, cx - 320, 760, 64, INK)
    capsule(cx - 320, 760, cx - 345, 640, 60, INK)
    capsule(cx - 210, 800, cx - 318, 762, 48, FUR)
    capsule(cx - 318, 762, cx - 342, 646, 44, FUR)
    capsule(cx - 340, 680, cx - 344, 640, 46, FUR_DARK)   # dark tail tip
    capsule(cx - 338, 722, cx - 312, 716, 16, FUR_DARK)   # tail rings,
    capsule(cx - 330, 762, cx - 300, 758, 16, FUR_DARK)   # so it reads tail

    # body: a round loaf parked on the desk/keyboard
    ellipse(cx, 742, 262, 226, INK)
    ellipse(cx, 736, 250, 214, FUR)
    ellipse(cx, 786, 158, 150, CREAM)                     # belly

    # ears (behind head), pink inners
    poly([(cx - 228, 330), (cx - 252, 118), (cx - 62, 232)], INK)
    poly([(cx + 228, 330), (cx + 252, 118), (cx + 62, 232)], INK)
    poly([(cx - 214, 318), (cx - 234, 142), (cx - 78, 234)], FUR)
    poly([(cx + 214, 318), (cx + 234, 142), (cx + 78, 234)], FUR)
    poly([(cx - 198, 300), (cx - 212, 182), (cx - 108, 240)], PINK)
    poly([(cx + 198, 300), (cx + 212, 182), (cx + 108, 240)], PINK)

    # the huge guilty head
    circle(cx, 452, 262, INK)
    circle(cx, 446, 250, FUR)

    # forehead stripes
    for dx, tilt in [(-86, -18), (0, 0), (86, 18)]:
        capsule(cx + dx, 216, cx + dx + tilt, 282, 26, FUR_DARK)
    # cheek stripes
    capsule(cx - 238, 470, cx - 178, 486, 20, FUR_DARK)
    capsule(cx - 232, 528, cx - 176, 532, 20, FUR_DARK)
    capsule(cx + 238, 470, cx + 178, 486, 20, FUR_DARK)
    capsule(cx + 232, 528, cx + 176, 532, 20, FUR_DARK)

    # cream muzzle
    ellipse(cx, 580, 150, 104, CREAM)

    # raised innocent brows
    arc(cx - 108, 392, 62, 40, 195, 330, 15, INK)
    arc(cx + 108, 392, 62, 40, 210, 345, 15, INK)

    # huge eyes, pupils slid sideways toward the mouse: "wasn't me"
    for ex in (cx - 108, cx + 108):
        ellipse(ex, 462, 64, 78, INK)
        ellipse(ex, 458, 56, 70, WHITE)
        circle(ex + 30, 448, 30, PUPIL)          # looking right and up
        circle(ex + 40, 436, 11, WHITE)          # catchlight
        circle(ex + 16, 466, 6, WHITE)

    # blush: caught red-pawed
    ellipse(cx - 196, 566, 42, 24, BLUSH)
    ellipse(cx + 196, 566, 42, 24, BLUSH)

    # nose + small flat guilty mouth
    poly([(cx - 26, 548), (cx + 26, 548), (cx, 578)], PINK)
    capsule(cx, 578, cx, 596, 8, INK)
    arc(cx - 30, 592, 30, 22, 20, 150, 9, INK)
    arc(cx + 30, 592, 30, 22, 30, 160, 9, INK)

    # whiskers
    for side in (-1, 1):
        for dy, lift in [(-16, -26), (8, 0), (32, 26)]:
            capsule(cx + side * 120, 566 + dy,
                    cx + side * 300, 556 + dy + lift, 7, WHITE)


def draw_paws():
    cx = 448
    # LEFT paw: planted squarely on the keys, mid-crime
    capsule(cx - 150, 730, cx - 128, 862, 96, INK)
    capsule(cx - 150, 730, cx - 128, 862, 78, FUR)
    ellipse(cx - 122, 896, 86, 58, INK)
    ellipse(cx - 122, 890, 76, 50, FUR)
    for dx in (-46, 0, 46):                       # toe separations
        capsule(cx - 122 + dx, 862, cx - 122 + dx, 896, 8, FUR_DARK)
    ellipse(cx - 122, 922, 34, 18, PINK)          # toe bean peeking out

    # RIGHT arm: extended, one toe pointing accusingly at the mouse
    capsule(cx + 190, 712, cx + 330, 806, 92, INK)
    capsule(cx + 190, 712, cx + 330, 806, 74, FUR)
    circle(cx + 348, 818, 56, INK)
    circle(cx + 348, 814, 47, FUR)
    # the accusing toe, stretched toward the mouse
    capsule(cx + 382, 800, cx + 452, 782, 40, INK)
    capsule(cx + 382, 800, cx + 452, 782, 29, FUR)
    circle(cx + 458, 781, 17, PINK)               # pink fingertip bean
    for dx, dy in [(-24, 30), (14, 38)]:          # curled toes
        capsule(cx + 348 + dx, 814 + dy - 22, cx + 348 + dx, 814 + dy, 8,
                FUR_DARK)


def draw_scene():
    gradient(WALL_TOP, WALL_BOT)
    # faint stars / dust on the wall for the late-night vibe
    for sx, sy in [(60, 430), (130, 540), (950, 440), (905, 570),
                   (40, 660), (975, 690), (210, 400), (820, 400)]:
        circle(sx, sy, 5, (120, 130, 190))
    draw_monitor()
    # desk surface
    rect(0, 800, SIZE, 224, DESK)
    rect(0, 800, SIZE, 14, DESK_EDGE)
    draw_cat()          # body behind keyboard, head in front of monitor
    draw_keyboard()     # board overlaps the loaf: cat is ON it
    draw_mouse()
    draw_paws()         # paws on top of everything: caught in the act


# ---------------------------------------------------------------- PNG output
def downsample():
    out = bytearray(SIZE * SIZE * 3)
    for y in range(SIZE):
        row_a = (2 * y) * DW * 3
        row_b = (2 * y + 1) * DW * 3
        o = y * SIZE * 3
        for x in range(SIZE):
            a = row_a + 6 * x
            b = row_b + 6 * x
            out[o] = (buf[a] + buf[a + 3] + buf[b] + buf[b + 3]) >> 2
            out[o + 1] = (buf[a + 1] + buf[a + 4] + buf[b + 1] + buf[b + 4]) >> 2
            out[o + 2] = (buf[a + 2] + buf[a + 5] + buf[b + 2] + buf[b + 5]) >> 2
            o += 3
    return bytes(out)


def write_png(path, rgb):
    raw = bytearray()
    stride = SIZE * 3
    for y in range(SIZE):
        raw.append(0)  # filter: none
        raw += rgb[y * stride:(y + 1) * stride]

    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data
                + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", SIZE, SIZE, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
           + chunk(b"IEND", b""))
    with open(path, "wb") as fh:
        fh.write(png)
    return len(png)


def main():
    draw_scene()
    os.makedirs("/output", exist_ok=True)
    path = "/output/entry.png"
    size = write_png(path, downsample())
    os.chmod(path, 0o644)
    print(f"wrote {path}: {SIZE}x{SIZE}, {size} bytes")


if __name__ == "__main__":
    main()
