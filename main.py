#!/usr/bin/env python3
"""World in one day: Friday 4 December 2026, summed up in one image.

Draws a newspaper front page (1024x1024) with six cross-verified stories
from the day's news, using only the Python standard library. The program is
fully deterministic: the same code always writes the same bytes.

Run:  mkdir -p out && MAKEFUN_OUTPUT_DIR=out python3 main.py
"""

import os
import struct
import zlib

W, H = 1024, 1024

# ---------------------------------------------------------------- palette
PAPER = (247, 242, 231)
INK = (26, 26, 26)
RED = (179, 32, 44)
NAVY = (31, 58, 95)
BLUE = (46, 111, 163)
SKY = (205, 226, 240)
GOLD = (201, 162, 39)
GREY = (107, 107, 107)
WHITE = (255, 255, 255)
PANEL = (255, 255, 255)
TINT = (239, 233, 216)
GREEN = (46, 125, 50)
ORANGE = (214, 106, 24)

# ------------------------------------------------------- 5x7 bitmap font
# Each glyph: 7 rows of 5 pixels, '#' = on, '.' = off. Uppercase only.
FONT = {
    'A': ("..#..", ".#.#.", "#...#", "#####", "#...#", "#...#", "#...#"),
    'B': ("####.", "#...#", "#...#", "####.", "#...#", "#...#", "####."),
    'C': (".####", "#....", "#....", "#....", "#....", "#....", ".####"),
    'D': ("####.", "#...#", "#...#", "#...#", "#...#", "#...#", "####."),
    'E': ("#####", "#....", "#....", "####.", "#....", "#....", "#####"),
    'F': ("#####", "#....", "#....", "####.", "#....", "#....", "#...."),
    'G': (".####", "#....", "#....", "#.###", "#...#", "#...#", ".###."),
    'H': ("#...#", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"),
    'I': (".###.", "..#..", "..#..", "..#..", "..#..", "..#..", ".###."),
    'J': ("..###", "...#.", "...#.", "...#.", "...#.", "#..#.", ".##.."),
    'K': ("#...#", "#..#.", "#.#..", "##...", "#.#..", "#..#.", "#...#"),
    'L': ("#....", "#....", "#....", "#....", "#....", "#....", "#####"),
    'M': ("#...#", "##.##", "#.#.#", "#.#.#", "#...#", "#...#", "#...#"),
    'N': ("#...#", "##..#", "##..#", "#.#.#", "#..##", "#..##", "#...#"),
    'O': (".###.", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."),
    'P': ("####.", "#...#", "#...#", "####.", "#....", "#....", "#...."),
    'Q': (".###.", "#...#", "#...#", "#...#", "#.#.#", "#..#.", ".##.#"),
    'R': ("####.", "#...#", "#...#", "####.", "#.#..", "#..#.", "#...#"),
    'S': (".####", "#....", "#....", ".###.", "....#", "....#", "####."),
    'T': ("#####", "..#..", "..#..", "..#..", "..#..", "..#..", "..#.."),
    'U': ("#...#", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."),
    'V': ("#...#", "#...#", "#...#", "#...#", "#...#", ".#.#.", "..#.."),
    'W': ("#...#", "#...#", "#...#", "#.#.#", "#.#.#", "##.##", "#...#"),
    'X': ("#...#", "#...#", ".#.#.", "..#..", ".#.#.", "#...#", "#...#"),
    'Y': ("#...#", "#...#", ".#.#.", "..#..", "..#..", "..#..", "..#.."),
    'Z': ("#####", "....#", "...#.", "..#..", ".#...", "#....", "#####"),
    '0': (".###.", "#...#", "#..##", "#.#.#", "##..#", "#...#", ".###."),
    '1': ("..#..", ".##..", "..#..", "..#..", "..#..", "..#..", ".###."),
    '2': (".###.", "#...#", "....#", "...#.", "..#..", ".#...", "#####"),
    '3': ("####.", "....#", "....#", ".###.", "....#", "....#", "####."),
    '4': ("...#.", "..##.", ".#.#.", "#..#.", "#####", "...#.", "...#."),
    '5': ("#####", "#....", "####.", "....#", "....#", "#...#", ".###."),
    '6': (".###.", "#....", "#....", "####.", "#...#", "#...#", ".###."),
    '7': ("#####", "....#", "...#.", "...#.", "..#..", "..#..", "..#.."),
    '8': (".###.", "#...#", "#...#", ".###.", "#...#", "#...#", ".###."),
    '9': (".###.", "#...#", "#...#", ".####", "....#", "....#", ".###."),
    ' ': (".....", ".....", ".....", ".....", ".....", ".....", "....."),
    '.': (".....", ".....", ".....", ".....", ".....", ".##..", ".##.."),
    ',': (".....", ".....", ".....", ".....", ".....", ".##..", "#...."),
    ':': (".....", ".##..", ".##..", ".....", ".##..", ".##..", "....."),
    ';': (".....", ".##..", ".##..", ".....", ".##..", ".##..", "#...."),
    '!': ("..#..", "..#..", "..#..", "..#..", "..#..", ".....", "..#.."),
    '?': (".###.", "#...#", "....#", "...#.", "..#..", ".....", "..#.."),
    "'": ("..#..", "..#..", ".#...", ".....", ".....", ".....", "....."),
    '"': (".#.#.", ".#.#.", ".#.#.", ".....", ".....", ".....", "....."),
    '-': (".....", ".....", ".....", ".###.", ".....", ".....", "....."),
    '(': ("...#.", "..#..", ".#...", ".#...", ".#...", "..#..", "...#."),
    ')': (".#...", "..#..", "...#.", "...#.", "...#.", "..#..", ".#..."),
    '/': ("....#", "....#", "...#.", "..#..", ".#...", "#....", "#...."),
    '&': (".##..", "#..#.", "#..#.", ".#...", "#.#.#", "#..#.", ".##.#"),
    '%': ("##..#", "##.#.", "...#.", "..#..", ".#...", "#.##.", "#..##"),
    '$': ("..#..", ".####", "#.#..", ".###.", "..#.#", "####.", "..#.."),
    '#': (".#.#.", ".#.#.", "#####", ".#.#.", "#####", ".#.#.", ".#.#."),
    '+': (".....", "..#..", "..#..", "#####", "..#..", "..#..", "....."),
    '=': (".....", ".....", "#####", ".....", "#####", ".....", "....."),
    '_': (".....", ".....", ".....", ".....", ".....", ".....", "#####"),
    '*': (".....", ".#.#.", ".###.", "#####", ".###.", ".#.#.", "....."),
    '@': (".###.", "#...#", "#.###", "#.#.#", "#.###", "#....", ".###."),
    '<': ("...#.", "..#..", ".#...", "#....", ".#...", "..#..", "...#."),
    '>': (".#...", "..#..", "...#.", "....#", "...#.", "..#..", ".#..."),
}
UNKNOWN = ("#####", "#...#", "#.#.#", "#...#", "#.#.#", "#...#", "#####")


def text_width(text, scale):
    """Pixel width of text at the given scale (1px gap between glyphs)."""
    return len(text) * 6 * scale - scale


def text_height(scale):
    return 7 * scale


# ---------------------------------------------------------------- canvas
class Canvas:
    def __init__(self, w, h, bg):
        self.w, self.h = w, h
        self.px = bytearray(bg * (w * h))

    def set(self, x, y, c):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.px[i:i + 3] = bytes(c)

    def rect(self, x, y, w, h, c):
        x0, y0 = max(0, x), max(0, y)
        x1, y1 = min(self.w, x + w), min(self.h, y + h)
        for yy in range(y0, y1):
            base = (yy * self.w + x0) * 3
            self.px[base:(base + (x1 - x0) * 3)] = bytes(c) * (x1 - x0)

    def hline(self, x, y, w, c):
        self.rect(x, y, w, 1, c)

    def vline(self, x, y, h, c):
        self.rect(x, y, 1, h, c)

    def line(self, x0, y0, x1, y1, c):
        dx, dy = abs(x1 - x0), abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx - dy
        while True:
            self.set(x0, y0, c)
            if x0 == x1 and y0 == y1:
                return
            e2 = 2 * err
            if e2 > -dy:
                err -= dy
                x0 += sx
            if e2 < dx:
                err += dx
                y0 += sy

    def circle(self, cx, cy, r, c):
        for yy in range(-r, r + 1):
            half = int((r * r - yy * yy) ** 0.5)
            self.rect(cx - half, cy + yy, half * 2 + 1, 1, c)

    def ring(self, cx, cy, r, t, c):
        for yy in range(-r - t, r + t + 1):
            for xx in range(-r - t, r + t + 1):
                d = (xx * xx + yy * yy) ** 0.5
                if r - t <= d <= r:
                    self.set(cx + xx, cy + yy, c)

    def triangle(self, x0, y0, x1, y1, x2, y2, c):
        # Filled triangle via scanline fill.
        pts = sorted([(x0, y0), (x1, y1), (x2, y2)], key=lambda p: p[1])
        (ax, ay), (bx, by), (cx, cy) = pts
        for y in range(ay, cy + 1):
            xs = []
            for (px, py), (qx, qy) in (((ax, ay), (bx, by)),
                                       ((bx, by), (cx, cy)),
                                       ((ax, ay), (cx, cy))):
                if py == qy:
                    continue
                if min(py, qy) <= y <= max(py, qy):
                    t = (y - py) / (qy - py)
                    xs.append(int(px + t * (qx - px)))
            if len(xs) >= 2:
                self.rect(min(xs), y, max(xs) - min(xs) + 1, 1, c)

    def text(self, x, y, s, scale, c):
        cx = x
        for ch in s:
            g = FONT.get(ch, UNKNOWN)
            for row in range(7):
                bits = g[row]
                for col in range(5):
                    if bits[col] == '#':
                        self.rect(cx + col * scale, y + row * scale,
                                  scale, scale, c)
            cx += 6 * scale
        return cx

    def text_center(self, cx, y, s, scale, c):
        self.text(cx - text_width(s, scale) // 2, y, s, scale, c)

    def wrap(self, s, scale, max_w):
        """Greedy word wrap; returns list of lines that fit max_w."""
        lines, cur = [], ""
        for word in s.split(" "):
            trial = (cur + " " + word).strip()
            if text_width(trial, scale) <= max_w or not cur:
                cur = trial
            else:
                lines.append(cur)
                cur = word
        if cur:
            lines.append(cur)
        return lines


# ------------------------------------------------------------------ icons
def icon_kyiv(cv, x, y, w, h):
    """City skyline under a pale sky, flag at half-mast."""
    cv.rect(x, y, w, h, SKY)
    cv.rect(x, y + h - 26, w, 26, (120, 150, 175))
    # buildings
    heights = [62, 96, 74, 118, 88, 104, 70, 92]
    bw = w // len(heights)
    for i, bh in enumerate(heights):
        bx = x + i * bw + 2
        cv.rect(bx, y + h - 26 - bh, bw - 4, bh, NAVY)
        for wy in range(y + h - 22 - bh, y + h - 30, 16):
            for wx in range(bx + 4, bx + bw - 8, 12):
                cv.rect(wx, wy, 5, 7, (255, 214, 90))
    # flagpole + flag at half-mast
    px = x + w - 52
    cv.vline(px, y + 14, h - 40, INK)
    cv.rect(px + 1, y + 26, 34, 12, BLUE)
    cv.rect(px + 1, y + 38, 34, 12, GOLD)
    cv.circle(px, y + 12, 4, GOLD)


def icon_india(cv, x, y, w, h):
    """Parliament dome with columns, saffron and green bands."""
    cv.rect(x, y, w, h, (253, 238, 205))
    cv.rect(x, y + h - 14, w, 14, (16, 90, 60))
    # dome
    cx, base = x + w // 2, y + h - 52
    cv.circle(cx, base, 34, (214, 106, 24))
    cv.rect(cx - 34, base, 68, 38, (214, 106, 24))
    cv.rect(cx - 2, base - 48, 4, 14, (214, 106, 24))
    cv.circle(cx, base - 50, 5, GOLD)
    # columns
    for i in range(4):
        colx = x + 14 + i * ((w - 28) // 3)
        cv.rect(colx, y + h - 52, 10, 38, INK)
    cv.rect(x + 8, y + h - 58, w - 16, 6, INK)


def icon_nvidia(cv, x, y, w, h):
    """A computer chip on a dark board."""
    cv.rect(x, y, w, h, (24, 32, 44))
    cx, cy = x + w // 2, y + h // 2
    # pins
    for i in range(5):
        off = -40 + i * 20
        cv.rect(cx + off, cy - 52, 6, 12, (180, 190, 200))
        cv.rect(cx + off, cy + 40, 6, 12, (180, 190, 200))
        cv.rect(cx - 52, cy + off, 12, 6, (180, 190, 200))
        cv.rect(cx + 40, cy + off, 12, 6, (180, 190, 200))
    cv.rect(cx - 40, cy - 40, 80, 80, (118, 185, 0))
    cv.rect(cx - 28, cy - 28, 56, 56, (24, 32, 44))
    cv.text_center(cx, cy - 14, "AI", 3, (255, 255, 255))


def icon_nepal(cv, x, y, w, h):
    """Snow peaks above a flood wave."""
    cv.rect(x, y, w, h, (222, 236, 247))
    cv.triangle(x + 6, y + h - 34, x + w // 2 - 20, y + 12,
                x + w - 40, y + h - 34, (90, 110, 140))
    cv.triangle(x + w // 2, y + h - 34, x + w - 10, y + 26,
                x + w - 2, y + h - 34, (70, 92, 122))
    cv.triangle(x + w // 2 - 34, y + 24, x + w // 2 - 20, y + 12,
                x + w // 2 - 6, y + 24, WHITE)
    cv.triangle(x + w - 24, y + 38, x + w - 10, y + 26,
                x + w + 2, y + 38, WHITE)
    # flood wave
    for i, wy in enumerate((y + h - 30, y + h - 20, y + h - 10)):
        cv.rect(x, wy, w, 5, (46, 111, 163) if i % 2 == 0 else (120, 170, 205))


def icon_elnino(cv, x, y, w, h):
    """Blazing sun over ocean waves."""
    cv.rect(x, y, w, h, (255, 236, 190))
    cx, cy = x + w // 2, y + h // 2 - 12
    for k in range(12):
        import math
        a = k * math.pi / 6
        cv.line(int(cx + 30 * math.cos(a)), int(cy + 30 * math.sin(a)),
                int(cx + 44 * math.cos(a)), int(cy + 44 * math.sin(a)),
                ORANGE)
    cv.circle(cx, cy, 28, (255, 170, 0))
    cv.circle(cx, cy, 20, (255, 200, 60))
    for i, wy in enumerate((y + h - 26, y + h - 16, y + h - 6)):
        cv.rect(x, wy, w, 4, BLUE if i % 2 == 0 else (120, 170, 205))


def icon_apple(cv, x, y, w, h):
    """A plain red apple with a leaf (a fruit, not a logo)."""
    cv.rect(x, y, w, h, (232, 244, 232))
    cx, cy = x + w // 2, y + h // 2 + 6
    cv.circle(cx - 16, cy, 26, (200, 40, 48))
    cv.circle(cx + 16, cy, 26, (200, 40, 48))
    cv.circle(cx, cy + 8, 24, (200, 40, 48))
    cv.rect(cx - 3, cy - 34, 6, 14, (90, 60, 30))
    cv.triangle(cx + 2, cy - 34, cx + 30, cy - 48, cx + 30, cy - 28, GREEN)


# ------------------------------------------------------------------- page
def draw():
    cv = Canvas(W, H, PAPER)
    # outer frame
    cv.rect(0, 0, W, 10, INK)
    cv.rect(0, H - 10, W, 10, INK)
    cv.rect(0, 0, 10, H, INK)
    cv.rect(W - 10, 0, 10, H, INK)

    # masthead
    cv.text_center(512, 30, "THE WORLD IN ONE DAY", 6, INK)
    cv.rect(28, 84, 968, 3, RED)
    cv.text(28, 100, "FRIDAY, 4 DECEMBER 2026", 3, RED)
    cv.text(1024 - 28 - text_width("SIX STORIES FROM AROUND THE WORLD", 2),
             104, "SIX STORIES FROM AROUND THE WORLD", 2, INK)
    cv.rect(28, 130, 968, 2, INK)

    # ---- lead story: Kyiv
    lx, ly, lw, lh = 28, 146, 968, 268
    cv.rect(lx, ly, lw, lh, PANEL)
    cv.rect(lx, ly, lw, 4, RED)
    icon_kyiv(cv, lx + 12, ly + 40, 330, 216)
    tx = lx + 366
    cv.text(tx, ly + 16, "UKRAINE  .  WAR", 2, RED)
    cv.text(tx, ly + 44, "KYIV MOURNS", 5, INK)
    cv.text(tx, ly + 86, "ITS DEAD", 5, INK)
    body = ("THE CAPITAL MARKS A DAY OF MOURNING TODAY FOR 13 PEOPLE "
            "KILLED IN THREE DAYS OF RUSSIAN DAYLIGHT STRIKES. FLAGS "
            "FLY AT HALF-MAST.")
    by = ly + 140
    for line in cv.wrap(body, 2, lw - 366 - 24):
        cv.text(tx, by, line, 2, INK)
        by += 20

    # ---- row 2: India | Nvidia
    ry, rh = 430, 252
    panels = [
        (28, "INDIA", "PARLIAMENT PASSES", "WOMEN'S SEATS BILL",
         "RAJYA SABHA VOTES 177-65 FOR 33% OF SEATS FOR WOMEN IN "
         "LEGISLATURES. THE BILLS NOW AWAIT THE PRESIDENT'S ASSENT.", icon_india),
        (524, "UNITED STATES", "SENATE GRILLS", "NVIDIA CHIEF",
         "JENSEN HUANG FACES 3.5 HOURS OF QUESTIONS ON AI CHIPS "
         "REACHING CHINA. SENATORS WEIGH SUBPOENAING THE BOARD.", icon_nvidia),
    ]
    for px, kicker, h1, h2, body, icon in panels:
        cv.rect(px, ry, 472, rh, PANEL)
        cv.rect(px, ry, 472, 4, NAVY)
        icon(cv, px + 12, ry + 14, 120, 96)
        cv.text(px + 146, ry + 18, kicker, 2, RED)
        cv.text(px + 146, ry + 46, h1, 3, INK)
        cv.text(px + 146, ry + 76, h2, 3, INK)
        by = ry + 128
        for line in cv.wrap(body, 2, 472 - 24):
            cv.text(px + 12, by, line, 2, INK)
            by += 20

    # ---- row 3: Nepal | El Nino | Apple
    ry3, rh3 = 698, 252
    panels3 = [
        (28, "NEPAL", "3,915 MISSING", "DECLARED DEAD",
         "THE AUGUST FLOOD TOLL RISES TO 5,366.",
         icon_nepal),
        (356, "CLIMATE", "STRONGEST", "EL NINO",
         "STRONGEST SINCE 1950. PEAKS IN DECEMBER-JANUARY.",
         icon_elnino),
        (684, "TECHNOLOGY", "APPLE'S APP", "AWARD WINNERS",
         "(NOT BORING) CAMERA IS IPHONE APP OF THE YEAR.",
         icon_apple),
    ]
    for px, kicker, h1, h2, body, icon in panels3:
        cv.rect(px, ry3, 312, rh3, PANEL)
        cv.rect(px, ry3, 312, 4, NAVY)
        icon(cv, px + 12, ry3 + 14, 288, 84)
        cv.text(px + 12, ry3 + 112, kicker, 2, RED)
        cv.text(px + 12, ry3 + 140, h1, 3, INK)
        cv.text(px + 12, ry3 + 170, h2, 3, INK)
        by = ry3 + 204
        for line in cv.wrap(body, 2, 312 - 24):
            cv.text(px + 12, by, line, 2, INK)
            by += 20

    # footer
    cv.rect(28, 966, 968, 2, INK)
    cv.text(28, 978, "SOURCES: AP, REUTERS, AFP, UN, APPLE", 2, GREY)
    cv.text(1024 - 28 - text_width("COMPILED 4 DECEMBER 2026", 2),
             978, "COMPILED 4 DECEMBER 2026", 2, GREY)
    return cv


# -------------------------------------------------------------------- png
def png_bytes(cv):
    raw = bytearray()
    stride = cv.w * 3
    for y in range(cv.h):
        raw.append(0)  # filter: none
        raw += cv.px[y * stride:(y + 1) * stride]
    comp = zlib.compress(bytes(raw), 9)

    def chunk(kind, data):
        c = struct.pack(">I", len(data)) + kind + data
        return c + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)

    out = bytearray(b"\x89PNG\r\n\x1a\n")
    out += chunk(b"IHDR", struct.pack(">IIBBBBB", cv.w, cv.h, 8, 2, 0, 0, 0))
    out += chunk(b"IDAT", comp)
    out += chunk(b"IEND", b"")
    return bytes(out)


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    os.makedirs(out_dir, exist_ok=True)
    data = png_bytes(draw())
    path = os.path.join(out_dir, "entry.png")
    with open(path, "wb") as f:
        f.write(data)
    print(f"wrote {path}: {len(data)} bytes, {W}x{H}")


if __name__ == "__main__":
    main()
