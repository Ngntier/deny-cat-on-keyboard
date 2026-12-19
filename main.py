#!/usr/bin/env python3
"""Deny Everything: The Cat on the Keyboard.

Draws one 1024x1024 cartoon entirely in code (stdlib only): a big orange
tabby caught sitting on an oversized keyboard, one paw raised in protest,
the other planted on the keys while gibberish floods the monitor behind it.
Rendered at 2x and downsampled for smooth edges; PNG encoded by hand.
"""
import math
import os
import struct
import zlib

S = 2                      # supersample factor
W = H = 1024 * S
buf = bytearray(W * H * 3)

# ---------------------------------------------------------------- palette
INK = (66, 34, 22)         # warm dark outline
WALL_T = (26, 42, 72)
WALL_B = (74, 48, 66)
GLOW = (255, 190, 110)
FRAME = (30, 32, 48)
SCREEN_T = (206, 246, 232)
SCREEN_B = (150, 218, 208)
SCREEN_INK = (24, 84, 84)
RED = (214, 48, 49)
DESK = (104, 64, 46)
DESK_D = (78, 46, 34)
KBODY = (40, 42, 64)
KBODY_HI = (74, 78, 112)
KEY = (240, 234, 216)
KEY_SH = (196, 188, 164)
KEY_TEAL = (64, 178, 170)
KEY_CORAL = (244, 110, 84)
KEY_GOLD = (250, 196, 84)
FUR = (246, 152, 62)
FUR_D = (214, 112, 38)
FUR_L = (252, 186, 104)
STRIPE = (192, 92, 30)
CREAM = (255, 238, 208)
PINK = (246, 132, 152)
PINK_D = (226, 92, 120)
WHITE = (255, 252, 246)
EYE_G = (46, 160, 110)
BLUSH = (250, 150, 130)


# ---------------------------------------------------------------- raster
def span(y, x0, x1, color, a=255):
    """Fill one horizontal span (1024-space coords, y already scaled)."""
    if y < 0 or y >= H:
        return
    x0 = max(0, int(x0 * S))
    x1 = min(W - 1, int(x1 * S))
    if x1 < x0:
        return
    base = y * W * 3
    if a >= 255:
        row = bytes(color) * (x1 - x0 + 1)
        buf[base + x0 * 3: base + (x1 + 1) * 3] = row
    else:
        ia = 255 - a
        r, g, b = color
        for x in range(x0, x1 + 1):
            i = base + x * 3
            buf[i] = (r * a + buf[i] * ia) // 255
            buf[i + 1] = (g * a + buf[i + 1] * ia) // 255
            buf[i + 2] = (b * a + buf[i + 2] * ia) // 255


def ellipse(cx, cy, rx, ry, color, a=255):
    for yy in range(int((cy - ry) * S), int((cy + ry) * S) + 1):
        t = (yy / S - cy) / ry
        if abs(t) > 1:
            continue
        dx = rx * math.sqrt(1 - t * t)
        span(yy, cx - dx, cx + dx, color, a)


def outlined_ellipse(cx, cy, rx, ry, color, ow=7, a=255):
    ellipse(cx, cy, rx + ow, ry + ow, INK, a)
    ellipse(cx, cy, rx, ry, color, a)


def poly(points, color, a=255):
    ys = [p[1] for p in points]
    for yy in range(int(min(ys) * S), int(max(ys) * S) + 1):
        y = yy / S
        xs = []
        n = len(points)
        for i in range(n):
            x0, y0 = points[i]
            x1, y1 = points[(i + 1) % n]
            if (y0 <= y < y1) or (y1 <= y < y0):
                xs.append(x0 + (y - y0) * (x1 - x0) / (y1 - y0))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            span(yy, xs[i], xs[i + 1], color, a)


def outlined_poly(points, color, ow=7, a=255):
    cx = sum(p[0] for p in points) / len(points)
    cy = sum(p[1] for p in points) / len(points)
    big = []
    for x, y in points:
        d = math.hypot(x - cx, y - cy) or 1
        big.append((x + (x - cx) / d * ow, y + (y - cy) / d * ow))
    poly(big, INK, a)
    poly(points, color, a)


def rrect(x0, y0, x1, y1, r, color, a=255):
    for yy in range(int(y0 * S), int(y1 * S) + 1):
        y = yy / S
        inset = 0.0
        if y < y0 + r:
            t = (y0 + r - y) / r
            inset = r - r * math.sqrt(max(0.0, 1 - t * t))
        elif y > y1 - r:
            t = (y - (y1 - r)) / r
            inset = r - r * math.sqrt(max(0.0, 1 - t * t))
        span(yy, x0 + inset, x1 - inset, color, a)


def outlined_rrect(x0, y0, x1, y1, r, color, ow=7, a=255):
    rrect(x0 - ow, y0 - ow, x1 + ow, y1 + ow, r + ow, INK, a)
    rrect(x0, y0, x1, y1, r, color, a)


def line(x0, y0, x1, y1, w, color, a=255):
    steps = max(2, int(math.hypot(x1 - x0, y1 - y0) / 2))
    for i in range(steps + 1):
        t = i / steps
        ellipse(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, w / 2, w / 2, color, a)


def outlined_line(x0, y0, x1, y1, w, color, ow=7, a=255):
    line(x0, y0, x1, y1, w + ow * 2, INK, a)
    line(x0, y0, x1, y1, w, color, a)


def arc(cx, cy, rx, ry, a0, a1, w, color, a=255):
    steps = max(4, int(abs(a1 - a0) * 40))
    px = py = None
    for i in range(steps + 1):
        t = a0 + (a1 - a0) * i / steps
        x, y = cx + rx * math.cos(t), cy + ry * math.sin(t)
        if px is not None:
            line(px, py, x, y, w, color, a)
        px, py = x, y


def gradient(x0, y0, x1, y1, top, bottom):
    for yy in range(int(y0 * S), int(y1 * S) + 1):
        t = (yy / S - y0) / max(1.0, y1 - y0)
        c = tuple(int(top[i] + (bottom[i] - top[i]) * t) for i in range(3))
        span(yy, x0, x1, c)


# ---------------------------------------------------------------- tiny font
FONT = {
    "A": "01110 10001 10001 11111 10001 10001 10001",
    "B": "11110 10001 10001 11110 10001 10001 11110",
    "C": "01110 10001 10000 10000 10000 10001 01110",
    "D": "11100 10010 10001 10001 10001 10010 11100",
    "E": "11111 10000 10000 11110 10000 10000 11111",
    "F": "11111 10000 10000 11110 10000 10000 10000",
    "G": "01110 10001 10000 10111 10001 10001 01111",
    "H": "10001 10001 10001 11111 10001 10001 10001",
    "I": "01110 00100 00100 00100 00100 00100 01110",
    "J": "00111 00010 00010 00010 00010 10010 01100",
    "K": "10001 10010 10100 11000 10100 10010 10001",
    "L": "10000 10000 10000 10000 10000 10000 11111",
    "M": "10001 11011 10101 10101 10001 10001 10001",
    "N": "10001 11001 10101 10011 10001 10001 10001",
    "O": "01110 10001 10001 10001 10001 10001 01110",
    "P": "11110 10001 10001 11110 10000 10000 10000",
    "Q": "01110 10001 10001 10001 10101 10010 01101",
    "R": "11110 10001 10001 11110 10100 10010 10001",
    "S": "01111 10000 10000 01110 00001 00001 11110",
    "T": "11111 00100 00100 00100 00100 00100 00100",
    "U": "10001 10001 10001 10001 10001 10001 01110",
    "V": "10001 10001 10001 10001 10001 01010 00100",
    "W": "10001 10001 10001 10101 10101 10101 01010",
    "X": "10001 01010 00100 00100 00100 01010 10001",
    "Y": "10001 01010 00100 00100 00100 00100 00100",
    "Z": "11111 00001 00010 00100 01000 10000 11111",
    ";": "00000 00110 00110 00000 00110 00110 01000",
    ",": "00000 00000 00000 00000 00110 00110 01000",
    ".": "00000 00000 00000 00000 00000 00110 00110",
    "!": "00100 00100 00100 00100 00100 00000 00100",
    "?": "01110 10001 00001 00110 00100 00000 00100",
    "'": "00100 00100 01000 00000 00000 00000 00000",
    " ": "00000 00000 00000 00000 00000 00000 00000",
}


def text(x, y, s, scale, color, a=255):
    cx = x
    for ch in s.upper():
        glyph = FONT.get(ch, FONT[" "]).split()
        for row, bits in enumerate(glyph):
            for col, bit in enumerate(bits):
                if bit == "1":
                    # solid block per font pixel: bold, thumbnail-legible
                    px = cx + col * scale
                    py = y + row * scale
                    for yy in range(int(py * S), int((py + scale) * S)):
                        span(yy, px, px + scale, color, a)
        cx += 6 * scale
    return cx - x


def text_w(s, scale):
    return len(s) * 6 * scale - scale


# ---------------------------------------------------------------- scene
def draw_background():
    gradient(0, 0, 1024, 1024, WALL_T, WALL_B)
    # warm lamp glow, top right
    for r in range(560, 60, -40):
        ellipse(880, 90, r, r * 0.82, GLOW, 10)
    # faint wall stars / dust dots
    for x, y, r in [(90, 300, 5), (150, 560, 4), (940, 600, 5),
                    (60, 680, 4), (700, 40, 4), (300, 60, 4)]:
        ellipse(x, y, r, r, (255, 230, 190), 90)
    # desk
    gradient(0, 872, 1024, 1024, DESK, DESK_D)
    line(0, 874, 1024, 874, 6, (140, 92, 62))
    for x in range(40, 1024, 150):
        line(x, 1006, x + 90, 1006, 5, DESK_D, 120)


def draw_monitor():
    # stand + base (base tucks behind the keyboard)
    poly([(672, 500), (718, 500), (738, 735), (652, 735)], FRAME)
    outlined_ellipse(695, 738, 120, 20, FRAME, 5)
    # frame + screen
    outlined_rrect(452, 52, 992, 508, 30, FRAME, 8)
    gradient(484, 84, 960, 456, SCREEN_T, SCREEN_B)
    # clip screen corners back to rounded shape feel
    rrect(484, 84, 960, 118, 16, (240, 255, 248), 160)      # title bar
    for i, c in enumerate([RED, KEY_GOLD, KEY_TEAL]):
        ellipse(512 + i * 34, 101, 10, 10, c)
    # gibberish the paw has typed
    lines = ["ASDFGHJKL;;;;", "QWERTYUIOPPP", "ZXCVBNM,,,,,,",
             "ASDF ASDF ASDF", "JJJJKKKKLLLL;"]
    for i, s in enumerate(lines):
        text(512, 140 + i * 52, s, 5, SCREEN_INK, 235)
    # blinking cursor block
    rrect(512, 408, 540, 442, 4, SCREEN_INK)
    # the dreaded stamp
    outlined_rrect(748, 384, 944, 450, 12, WHITE, 6)
    text(748 + (196 - text_w("SENT!", 6)) / 2, 400, "SENT!", 6, RED)
    # screen sheen
    poly([(560, 84), (760, 84), (600, 456), (484, 456), (484, 300)],
         WHITE, 26)


def draw_tail():
    # low curl peeking out behind the right haunch, tip flicking up
    pts = [(620, 790), (800, 800), (905, 745), (935, 655), (908, 600)]
    for i in range(len(pts) - 1):
        outlined_line(pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1],
                      62, FUR, 7)
    outlined_ellipse(905, 592, 34, 44, FUR, 7)               # rounded tip
    for x, y in [(872, 772), (922, 700)]:
        line(x - 24, y + 14, x + 24, y - 14, 18, STRIPE)


def draw_body():
    # haunches spread over the keyboard top edge
    outlined_ellipse(205, 745, 130, 105, FUR_D, 7)
    outlined_ellipse(600, 745, 130, 105, FUR_D, 7)
    # torso
    outlined_ellipse(400, 690, 282, 268, FUR, 8)
    ellipse(400, 730, 215, 205, FUR_L, 120)                 # soft shading
    outlined_ellipse(400, 765, 168, 188, CREAM, 0)          # belly
    for x, y, dx in [(215, 640, -30), (205, 720, -34), (590, 640, 30)]:
        line(x, y, x + dx, y + 44, 22, STRIPE)               # side stripes


def draw_head():
    # ears (slightly flattened: caught!)
    outlined_poly([(185, 330), (215, 118), (372, 212)], FUR, 8)
    outlined_poly([(440, 205), (592, 108), (622, 330)], FUR, 8)
    poly([(222, 300), (240, 168), (330, 222)], PINK)
    poly([(478, 212), (568, 160), (585, 300)], PINK)
    # cheek fluff
    outlined_poly([(150, 430), (105, 520), (185, 520), (150, 600),
                   (255, 575)], FUR, 7)
    outlined_poly([(652, 430), (700, 520), (618, 520), (655, 600),
                   (548, 575)], FUR, 7)
    # skull
    outlined_ellipse(402, 382, 262, 238, FUR, 8)
    ellipse(402, 330, 225, 180, FUR_L, 110)                  # forehead light
    # forehead stripes
    for x, tilt in [(320, -14), (402, 0), (484, 14)]:
        line(x, 168, x + tilt, 238, 24, STRIPE)
    line(238, 250, 292, 282, 20, STRIPE)
    line(566, 250, 512, 282, 20, STRIPE)
    # muzzle
    ellipse(340, 500, 92, 66, CREAM)
    ellipse(464, 500, 92, 66, CREAM)
    ellipse(402, 540, 80, 52, CREAM)
    # blush
    ellipse(222, 492, 52, 30, BLUSH, 130)
    ellipse(582, 492, 52, 30, BLUSH, 130)
    # raised brows: pure innocence
    arc(308, 292, 62, 40, math.pi * 1.12, math.pi * 1.88, 13, INK)
    arc(498, 292, 62, 40, math.pi * 1.12, math.pi * 1.88, 13, INK)
    # huge eyes, pupils slid sideways toward the viewer/screen
    for cx in (308, 498):
        outlined_ellipse(cx, 378, 60, 76, WHITE, 7)
        ellipse(cx + 24, 368, 34, 46, EYE_G)
        ellipse(cx + 30, 368, 17, 32, (18, 20, 26))
        ellipse(cx + 18, 344, 11, 14, WHITE)
        ellipse(cx + 40, 392, 6, 8, WHITE, 220)
    # nose + tiny shocked mouth
    outlined_poly([(372, 462), (432, 462), (402, 496)], PINK_D, 5)
    line(402, 496, 402, 512, 7, INK)
    outlined_ellipse(402, 540, 24, 30, (120, 44, 52), 6)
    ellipse(402, 556, 15, 12, PINK)
    # whiskers
    for dy, tilt in [(-16, -26), (8, 0), (32, 26)]:
        line(300, 492 + dy, 128, 492 + dy + tilt, 6, WHITE, 215)
        line(504, 492 + dy, 676, 492 + dy + tilt, 6, WHITE, 215)


def draw_raised_paw():
    # left arm up: "stop, wasn't me"
    outlined_line(205, 665, 112, 478, 96, FUR, 8)
    line(150, 585, 118, 540, 20, STRIPE)
    outlined_ellipse(104, 428, 64, 82, FUR, 8)
    ellipse(104, 452, 34, 42, PINK)                          # main pad
    for dx, dy in [(-42, -52), (-14, -68), (16, -68), (44, -50)]:
        ellipse(104 + dx, 428 + dy, 15, 20, PINK)            # toe beans
    for dx in (-30, 0, 30):
        line(104 + dx, 368, 104 + dx, 392, 7, INK)


def draw_keyboard():
    # soft shadow on desk
    ellipse(520, 985, 470, 42, (40, 20, 18), 110)
    # body, slight perspective trapezoid
    outlined_poly([(118, 742), (908, 742), (988, 982), (42, 982)],
                  KBODY, 8)
    poly([(118, 742), (908, 742), (922, 772), (104, 772)], KBODY_HI)
    rows = ["QWERTYUIOP", "ASDFGHJKL;", "ZXCVBNM,./"]
    accents = {(0, 0): KEY_TEAL, (0, 9): KEY_GOLD, (1, 0): KEY_CORAL,
               (2, 9): KEY_TEAL, (1, 9): KEY_GOLD}
    for r, letters in enumerate(rows):
        y0 = 780 + r * 50
        y1 = y0 + 40
        # interpolate trapezoid edges at this row
        t0 = (y0 - 742) / 240
        t1 = (y1 - 742) / 240
        lx0, rx0 = 118 - 76 * t0, 908 + 80 * t0
        lx1, rx1 = 118 - 76 * t1, 908 + 80 * t1
        n = len(letters)
        for i, ch in enumerate(letters):
            kx0 = lx0 + (rx0 - lx0) * i / n + 5
            kx1 = lx0 + (rx0 - lx0) * (i + 1) / n - 5
            pressed = (r, i) in {(1, 4), (1, 5), (2, 5)}
            drop = 7 if pressed else 0
            rrect(kx0, y0 + 6, kx1, y1 + 6, 10, KEY_SH)
            rrect(kx0, y0 + drop, kx1, y1 + drop, 10,
                  accents.get((r, i), KEY))
            if ch in FONT:
                text((kx0 + kx1) / 2 - 5, y0 + drop + 9, ch, 3,
                     (70, 66, 84))
    # space bar row, clear of the letter rows above
    rrect(310, 940, 690, 972, 12, KEY_SH)
    rrect(310, 934, 690, 966, 12, KEY)
    rrect(128, 934, 282, 966, 12, KEY_TEAL)
    rrect(718, 934, 898, 966, 12, KEY_CORAL)
    text(718 + (180 - text_w("SEND", 4)) / 2, 942, "SEND", 4, WHITE)


def draw_paws_on_keys():
    # shadow of cat across keys
    ellipse(430, 800, 330, 62, (30, 26, 44), 70)
    # left foot planted on the keys
    outlined_ellipse(258, 838, 92, 56, FUR, 8)
    for dx in (-46, -15, 16, 46):
        line(258 + dx, 800, 258 + dx, 830, 7, INK)
    ellipse(258, 812, 52, 22, FUR_L, 140)
    # right front leg reaching down, paw mashing the keys
    outlined_line(585, 650, 712, 812, 104, FUR, 8)
    line(648, 722, 686, 752, 20, STRIPE)
    outlined_ellipse(728, 842, 88, 60, FUR, 8)
    for dx in (-48, -16, 16, 48):
        line(728 + dx, 798, 728 + dx, 832, 7, INK)
    ellipse(728, 816, 50, 22, FUR_L, 140)
    # impact starbursts where paw meets keys
    for cx, cy in [(640, 800), (820, 812)]:
        for ang in (0.4, 1.2, 2.0, 2.9, 3.7, 4.6, 5.4):
            line(cx + 16 * math.cos(ang), cy + 16 * math.sin(ang),
                 cx + 34 * math.cos(ang), cy + 34 * math.sin(ang),
                 7, KEY_GOLD)


def draw_flying_key():
    # a DEL keycap popped clean off, mid-air
    for r, a in [(64, 40), (48, 55)]:
        arc(852, 688, r, r, math.pi * 0.9, math.pi * 1.7, 6, WHITE, a)
    cx, cy, s, rot = 852, 688, 52, -0.42
    pts = []
    for dx, dy in [(-s, -s * 0.8), (s, -s * 0.8), (s, s * 0.8),
                   (-s, s * 0.8)]:
        pts.append((cx + dx * math.cos(rot) - dy * math.sin(rot),
                    cy + dx * math.sin(rot) + dy * math.cos(rot)))
    outlined_poly(pts, KEY_CORAL, 7)
    text(cx - text_w("DEL", 4) / 2, cy - 14, "DEL", 4, WHITE)


def draw_bubble():
    poly([(310, 138), (402, 196), (248, 152)], WHITE)
    outlined_rrect(30, 34, 414, 152, 46, WHITE, 8)
    text(30 + (384 - text_w("WASN'T ME.", 6)) / 2, 72, "WASN'T ME.", 6, INK)


def render():
    draw_background()
    draw_monitor()
    draw_tail()
    draw_body()
    draw_head()
    draw_keyboard()
    draw_raised_paw()
    draw_paws_on_keys()
    draw_flying_key()
    draw_bubble()
    # gentle warm wash
    ellipse(512, 430, 760, 560, GLOW, 12)


# ---------------------------------------------------------------- PNG out
def write_png(path):
    raw = bytearray()
    for y in range(1024):
        raw.append(0)
        row0 = (2 * y) * W * 3
        row1 = (2 * y + 1) * W * 3
        for x in range(1024):
            i0 = row0 + 6 * x
            i1 = row1 + 6 * x
            raw.append((buf[i0] + buf[i0 + 3] + buf[i1] + buf[i1 + 3]) >> 2)
            raw.append((buf[i0 + 1] + buf[i0 + 4] + buf[i1 + 1]
                        + buf[i1 + 4]) >> 2)
            raw.append((buf[i0 + 2] + buf[i0 + 5] + buf[i1 + 2]
                        + buf[i1 + 5]) >> 2)

    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", struct.pack(">IIBBBBB", 1024, 1024, 8, 2, 0, 0, 0))
    png += chunk(b"IDAT", zlib.compress(bytes(raw), 9))
    png += chunk(b"IEND", b"")
    with open(path, "wb") as fh:
        fh.write(png)


def main():
    render()
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    write_png(os.path.join(out_dir, "entry.png"))


if __name__ == "__main__":
    main()
