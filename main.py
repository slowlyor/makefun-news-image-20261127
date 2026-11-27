#!/usr/bin/env python3
"""make.fun news-image-20261127: draw Friday 27 November 2026's world news
as a newspaper front page, with a hand-authored bitmap font and a
self-written PNG encoder. Standard library only, deterministic, no network.
Writes /output/entry.png (or $MAKEFUN_OUTPUT_DIR/entry.png).
"""

import os
import struct
import sys
import zlib

W, H = 1024, 1024

# ---------------------------------------------------------------- font ----
# A hand-authored 5x7 bitmap font. Each glyph is 7 rows of 5 bits.
FONT = {
    "A": ("01110", "10001", "10001", "11111", "10001", "10001", "10001"),
    "B": ("11110", "10001", "10001", "11110", "10001", "10001", "11110"),
    "C": ("01110", "10001", "10000", "10000", "10000", "10001", "01110"),
    "D": ("11110", "10001", "10001", "10001", "10001", "10001", "11110"),
    "E": ("11111", "10000", "10000", "11110", "10000", "10000", "11111"),
    "F": ("11111", "10000", "10000", "11110", "10000", "10000", "10000"),
    "G": ("01110", "10001", "10000", "10111", "10001", "10001", "01111"),
    "H": ("10001", "10001", "10001", "11111", "10001", "10001", "10001"),
    "I": ("01110", "00100", "00100", "00100", "00100", "00100", "01110"),
    "J": ("00111", "00010", "00010", "00010", "00010", "10010", "01100"),
    "K": ("10001", "10010", "10100", "11000", "10100", "10010", "10001"),
    "L": ("10000", "10000", "10000", "10000", "10000", "10000", "11111"),
    "M": ("10001", "11011", "10101", "10101", "10001", "10001", "10001"),
    "N": ("10001", "11001", "10101", "10011", "10001", "10001", "10001"),
    "O": ("01110", "10001", "10001", "10001", "10001", "10001", "01110"),
    "P": ("11110", "10001", "10001", "11110", "10000", "10000", "10000"),
    "Q": ("01110", "10001", "10001", "10001", "10101", "10010", "01101"),
    "R": ("11110", "10001", "10001", "11110", "10100", "10010", "10001"),
    "S": ("01111", "10000", "10000", "01110", "00001", "00001", "11110"),
    "T": ("11111", "00100", "00100", "00100", "00100", "00100", "00100"),
    "U": ("10001", "10001", "10001", "10001", "10001", "10001", "01110"),
    "V": ("10001", "10001", "10001", "10001", "10001", "01010", "00100"),
    "W": ("10001", "10001", "10001", "10101", "10101", "10101", "01010"),
    "X": ("10001", "10001", "01010", "00100", "01010", "10001", "10001"),
    "Y": ("10001", "10001", "01010", "00100", "00100", "00100", "00100"),
    "Z": ("11111", "00001", "00010", "00100", "01000", "10000", "11111"),
    "0": ("01110", "10001", "10011", "10101", "11001", "10001", "01110"),
    "1": ("00100", "01100", "00100", "00100", "00100", "00100", "01110"),
    "2": ("01110", "10001", "00001", "00110", "01000", "10000", "11111"),
    "3": ("11111", "00010", "00100", "00010", "00001", "10001", "01110"),
    "4": ("00010", "00110", "01010", "10010", "11111", "00010", "00010"),
    "5": ("11111", "10000", "11110", "00001", "00001", "10001", "01110"),
    "6": ("00110", "01000", "10000", "11110", "10001", "10001", "01110"),
    "7": ("11111", "00001", "00010", "00100", "01000", "01000", "01000"),
    "8": ("01110", "10001", "10001", "01110", "10001", "10001", "01110"),
    "9": ("01110", "10001", "10001", "01111", "00001", "00010", "01100"),
    " ": ("00000", "00000", "00000", "00000", "00000", "00000", "00000"),
    ".": ("00000", "00000", "00000", "00000", "00000", "01100", "01100"),
    ",": ("00000", "00000", "00000", "00000", "01100", "00100", "01000"),
    ":": ("00000", "01100", "01100", "00000", "01100", "01100", "00000"),
    ";": ("00000", "01100", "01100", "00000", "01100", "00100", "01000"),
    "'": ("00100", "00100", "01000", "00000", "00000", "00000", "00000"),
    "-": ("00000", "00000", "00000", "01110", "00000", "00000", "00000"),
    "!": ("00100", "00100", "00100", "00100", "00100", "00000", "00100"),
    "?": ("01110", "10001", "00001", "00110", "00100", "00000", "00100"),
    "(": ("00010", "00100", "01000", "01000", "01000", "00100", "00010"),
    ")": ("01000", "00100", "00010", "00010", "00010", "00100", "01000"),
    "/": ("00001", "00010", "00010", "00100", "01000", "01000", "10000"),
    "&": ("01100", "10010", "10100", "01000", "10101", "10010", "01101"),
    "%": ("11001", "11010", "00010", "00100", "01000", "01011", "10011"),
    '"': ("01010", "01010", "00000", "00000", "00000", "00000", "00000"),
    "$": ("00100", "01111", "10100", "01110", "00101", "11110", "00100"),
    "+": ("00000", "00100", "00100", "01110", "00100", "00100", "00000"),
    "=": ("00000", "00000", "11111", "00000", "11111", "00000", "00000"),
    "*": ("00000", "10101", "01110", "10101", "00000", "00000", "00000"),
    "#": ("01010", "01010", "11111", "01010", "11111", "01010", "01010"),
}

CHAR_W, CHAR_H = 6, 7  # 5 px glyph + 1 px spacing; 7 px tall


def text_width(text, scale):
    return len(text) * CHAR_W * scale - scale


# ------------------------------------------------------------- PNG out ----
def _chunk(kind, data):
    out = struct.pack(">I", len(data)) + kind + data
    return out + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)


def encode_png(pixels, width, height):
    """pixels: list of rows, each a list of (r, g, b). Returns PNG bytes."""
    raw = bytearray()
    for row in pixels:
        raw.append(0)  # filter: none
        for r, g, b in row:
            raw.extend((r, g, b))
    png = b"\x89PNG\r\n\x1a\n"
    png += _chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0))
    png += _chunk(b"IDAT", zlib.compress(bytes(raw), 9))
    png += _chunk(b"IEND", b"")
    return png


# -------------------------------------------------------------- canvas ----
PAPER = (247, 243, 232)
INK = (18, 18, 18)
RED = (178, 34, 34)
GREY = (110, 105, 95)
BLUE = (38, 84, 124)
DARKBLUE = (24, 52, 82)
GOLD = (176, 141, 60)
LIGHT = (232, 226, 210)


class Canvas:
    def __init__(self, w, h, bg=PAPER):
        self.w, self.h = w, h
        self.px = [[bg] * w for _ in range(h)]

    def set(self, x, y, color):
        if 0 <= x < self.w and 0 <= y < self.h:
            self.px[y][x] = color

    def rect(self, x, y, w, h, color):
        for yy in range(y, y + h):
            for xx in range(x, x + w):
                self.set(xx, yy, color)

    def hline(self, x, y, w, color, thick=1):
        self.rect(x, y, w, thick, color)

    def vline(self, x, y, h, color, thick=1):
        self.rect(x, y, thick, h, color)

    def line(self, x0, y0, x1, y1, color, thick=1):
        dx, dy = abs(x1 - x0), abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx - dy
        x, y = x0, y0
        while True:
            self.rect(x - thick // 2, y - thick // 2, thick, thick, color)
            if x == x1 and y == y1:
                break
            e2 = 2 * err
            if e2 > -dy:
                err -= dy
                x += sx
            if e2 < dx:
                err += dx
                y += sy

    def circle(self, cx, cy, r, color, fill=True):
        for yy in range(cy - r, cy + r + 1):
            for xx in range(cx - r, cx + r + 1):
                d2 = (xx - cx) ** 2 + (yy - cy) ** 2
                if fill:
                    if d2 <= r * r:
                        self.set(xx, yy, color)
                else:
                    if r * r - 2 * r <= d2 <= r * r:
                        self.set(xx, yy, color)

    def glyph(self, x, y, ch, scale, color):
        rows = FONT.get(ch.upper(), FONT["?"])
        for ry, row in enumerate(rows):
            for rx, bit in enumerate(row):
                if bit == "1":
                    self.rect(x + rx * scale, y + ry * scale, scale, scale, color)

    def text(self, x, y, s, scale, color=INK):
        cx = x
        for ch in s:
            if ch == "\n":
                continue
            self.glyph(cx, y, ch, scale, color)
            cx += CHAR_W * scale
        return cx

    def text_center(self, x, y, w, s, scale, color=INK):
        tw = text_width(s, scale)
        self.text(x + (w - tw) // 2, y, s, scale, color)

    def wrap(self, s, max_width, scale):
        """Greedy word wrap; returns list of lines fitting max_width px."""
        words = s.split(" ")
        lines, cur = [], ""
        for word in words:
            trial = (cur + " " + word).strip()
            if text_width(trial, scale) <= max_width or not cur:
                cur = trial
            else:
                lines.append(cur)
                cur = word
        if cur:
            lines.append(cur)
        return lines

    def paragraph(self, x, y, s, max_width, scale, color=INK, leading=None):
        if leading is None:
            leading = 7 * scale + 4
        for line in self.wrap(s, max_width, scale):
            self.text(x, y, line, scale, color)
            y += leading
        return y

    def png_bytes(self):
        return encode_png(self.px, self.w, self.h)


# ----------------------------------------------------------- pictograms ----
def draw_drone(c, x, y, w, h):
    """A quadcopter drone over a stylised Gulf coastline, in a framed box."""
    c.rect(x, y, w, h, (214, 228, 236))
    # sea at the bottom, land at the top
    c.rect(x, y + h - 46, w, 46, (168, 196, 214))
    c.rect(x, y, w, h - 46, (233, 224, 196))
    # coastline
    for i in range(w):
        yy = y + h - 46 + int(6 * (1 if (i // 14) % 2 == 0 else -1))
        c.set(x + i, yy, BLUE)
    # sun
    c.circle(x + w - 52, y + 34, 16, GOLD)
    # drone body
    bx, by = x + w // 2, y + h // 2 - 14
    c.line(bx - 58, by - 26, bx + 58, by - 26, INK, 3)
    c.line(bx - 58, by + 26, bx + 58, by + 26, INK, 3)
    c.line(bx - 58, by - 26, bx, by, INK, 3)
    c.line(bx + 58, by - 26, bx, by, INK, 3)
    c.line(bx - 58, by + 26, bx, by, INK, 3)
    c.line(bx + 58, by + 26, bx, by, INK, 3)
    for rx, ry in ((bx - 58, by - 26), (bx + 58, by - 26),
                   (bx - 58, by + 26), (bx + 58, by + 26)):
        c.hline(rx - 26, ry - 3, 52, INK, 5)
        c.circle(rx, ry, 5, INK)
    c.rect(bx - 26, by - 12, 52, 24, INK)
    c.circle(bx, by, 7, RED)
    # camera eye
    c.circle(bx, by, 3, PAPER)
    # blast / smoke below the strike point
    c.circle(bx + 96, by + 62, 14, (120, 120, 120))
    c.circle(bx + 108, by + 52, 10, (150, 150, 150))
    c.circle(bx + 84, by + 54, 8, (150, 150, 150))
    # caption strip
    c.rect(x, y + h - 22, w, 22, INK)
    c.text(x + 10, y + h - 18, "DRONES OVER THE GULF", 1, PAPER)


def draw_storm(c, x, y, w, h):
    """Dark storm cloud, rain, and a wind-bent tree over a flooded street."""
    c.rect(x, y, w, h, (208, 220, 232))
    # cloud, sized to the box: overlapping circles, no flat base
    cx0, cy0 = x + w // 2, y + 36
    for dx, dy, r in ((-56, 6, 30), (-16, -8, 38), (28, 4, 32),
                     (-40, 14, 30), (8, 14, 30)):
        c.circle(cx0 + dx, cy0 + dy, r, (70, 78, 92))
    # rain below the cloud
    for i in range(11):
        rx = x + 16 + i * (w - 32) // 10
        c.line(rx, y + 74, rx - 10, y + 94, BLUE, 3)
    # lightning
    c.line(x + 30, y + 72, x + 22, y + 88, GOLD, 4)
    c.line(x + 22, y + 88, x + 32, y + 88, GOLD, 4)
    c.line(x + 32, y + 88, x + 22, y + 102, GOLD, 4)
    # flooded street, thin strip at the bottom
    c.rect(x, y + h - 14, w, 14, (120, 158, 190))
    c.hline(x + 10, y + h - 8, 60, PAPER, 2)
    c.hline(x + w - 90, y + h - 6, 70, PAPER, 2)
    # bent tree
    c.line(x + w - 46, y + h - 14, x + w - 64, y + h - 56, (70, 52, 32), 5)
    c.circle(x + w - 72, y + h - 62, 14, (46, 96, 58))
    c.circle(x + w - 56, y + h - 70, 10, (46, 96, 58))


def draw_chess(c, x, y, w, h):
    """A chessboard mid-game: a drawn-out world title match."""
    sq = min(w, h) // 8
    bw = sq * 8
    ox = x + (w - bw) // 2
    for r in range(8):
        for col in range(8):
            if (r + col) % 2 == 0:
                c.rect(ox + col * sq, y + r * sq, sq, sq, (240, 232, 214))
            else:
                c.rect(ox + col * sq, y + r * sq, sq, sq, (52, 52, 52))
    # a few pieces: white king, black king, pawns
    def piece(px, py, color, crown):
        c.circle(px, py, max(3, sq // 3), color)
        c.rect(px - sq // 4, py - sq // 2, sq // 2, sq // 4, color)
        if crown:
            c.rect(px - 2, py - sq // 2 - 5, 4, 7, color)
    piece(ox + 4 * sq + sq // 2, y + 7 * sq + sq // 2, PAPER, True)
    piece(ox + 4 * sq + sq // 2, y + 0 * sq + sq // 2, INK, True)
    piece(ox + 3 * sq + sq // 2, y + 6 * sq + sq // 2, PAPER, False)
    piece(ox + 5 * sq + sq // 2, y + 1 * sq + sq // 2, INK, False)
    piece(ox + 2 * sq + sq // 2, y + 4 * sq + sq // 2, PAPER, False)
    piece(ox + 6 * sq + sq // 2, y + 3 * sq + sq // 2, INK, False)


def draw_gavel(c, x, y, w, h):
    """A courtroom gavel resting on its sounding block."""
    c.rect(x, y, w, h, (226, 218, 200))
    # bench
    c.rect(x, y + h - 22, w, 22, (120, 88, 52))
    # sounding block
    c.rect(x + w // 2 - 36, y + h - 44, 72, 22, (96, 66, 38))
    # gavel head: two horizontal bars
    c.rect(x + 36, y + 26, 96, 16, (96, 66, 38))
    c.rect(x + 36, y + 46, 96, 12, (120, 88, 52))
    # handle, angled down to the block
    c.line(x + 84, y + 58, x + 128, y + h - 42, (140, 100, 58), 8)
    # sound lines above the head
    for i, yy in enumerate((y + 8, y + 14, y + 20)):
        c.hline(x + 152, yy, 18, INK, 3)


def draw_tanker(c, x, y, w, h):
    """A tanker listing in the sea off Ibiza, with waves and a life ring."""
    c.rect(x, y, w, h, (206, 224, 236))
    # sky
    c.circle(x + w - 40, y + 26, 14, GOLD)
    # sea
    c.rect(x, y + h - 52, w, 52, (52, 110, 150))
    for i in range(6):
        wx = x + 8 + i * 34
        c.line(wx, y + h - 30, wx + 18, y + h - 30, PAPER, 3)
        c.line(wx + 6, y + h - 16, wx + 24, y + h - 16, PAPER, 3)
    # listing hull
    c.line(x + 26, y + h - 78, x + w - 26, y + h - 44, (140, 40, 32), 6)
    c.line(x + 26, y + h - 78, x + 30, y + h - 52, (140, 40, 32), 6)
    c.line(x + w - 26, y + h - 44, x + w - 34, y + h - 24, (140, 40, 32), 6)
    c.rect(x + 60, y + h - 96, 46, 22, (140, 40, 32))
    c.rect(x + 116, y + h - 88, 30, 16, (140, 40, 32))
    # funnel smoke
    c.circle(x + 130, y + h - 108, 9, (120, 120, 120))
    c.circle(x + 142, y + h - 118, 7, (150, 150, 150))
    # life ring
    c.circle(x + w - 44, y + h - 26, 12, PAPER)
    c.circle(x + w - 44, y + h - 26, 6, (52, 110, 150))


# -------------------------------------------------------------- layout ----
def draw_page():
    c = Canvas(W, H)
    M = 32  # margin
    inner = W - 2 * M

    # ---- masthead ----
    c.text_center(M, 26, inner, "THE WORLD TODAY", 7)
    c.hline(M, 92, inner, INK, 4)
    c.hline(M, 100, inner, INK, 2)
    c.text_center(M, 112, inner, "FRIDAY 27 NOVEMBER 2026", 3, RED)
    c.text_center(M, 142, inner, "THE DAY IN ONE PICTURE", 2, GREY)
    c.hline(M, 168, inner, INK, 2)

    # ---- lead story: Kuwait drone strike ----
    ly = 184
    c.text(M, ly, "KUWAIT  -  THE GULF IN CRISIS", 2, RED)
    ly += 34
    c.text(M, ly, "DRONE STRIKE", 5)
    ly += 42
    c.text(M, ly, "KILLS TWO IN", 5)
    ly += 42
    c.text(M, ly, "KUWAIT", 5)
    # illustration on the right of the lead
    draw_drone(c, M + 620, 184, 340, 176)
    # standfirst + body under the headline, left column
    ly = 184 + 34 + 42 * 3 + 8
    ly = c.paragraph(M, ly, "TWO ITALIANS DIE AT A KUWAIT AIR-DEFENCE SITE. "
                     "ROME BLAMES IRAN; TEHRAN DENIES ANY ROLE.", 580, 2,
                     INK, leading=20)
    ly += 8
    ly = c.paragraph(M, ly, "The two men worked for Rheinmetall Italia on "
                     "Kuwait's Skyguard defences when drones hit the site. "
                     "Two more people were hurt.", 580, 2, GREY, leading=20)
    c.hline(M, 470, inner, INK, 2)

    # ---- second row: storm + Zelensky ----
    y2 = 486
    half = (inner - 24) // 2
    # storm (left)
    c.text(M, y2, "STORM WRECKS", 3)
    c.text(M, y2 + 28, "THANKSGIVING", 3)
    draw_storm(c, M, y2 + 62, half, 110)
    sy = c.paragraph(M, y2 + 182,
                     "900,000 homes lose power on the US East Coast. The "
                     "100th Macy's parade in New York is put off for the "
                     "first time ever, to Saturday.", half, 2, INK,
                     leading=20)
    # Zelensky (right)
    zx = M + half + 24
    c.text(zx, y2, "ZELENSKY: US", 3)
    c.text(zx, y2 + 28, "LOOKS AWAY", 3)
    zy = c.paragraph(zx, y2 + 62,
                     "Ukraine's president tells the BBC Washington is too "
                     "focused on the Middle East and is not pressing Russia "
                     "hard enough. Donald Trump says he asked Vladimir "
                     "Putin to pull back his military aggression in Europe.",
                     half, 2, INK, leading=20)
    zy = c.paragraph(zx, zy + 6,
                     "Kyiv fears a peace deal is being struck over its head.",
                     half, 2, GREY, leading=20)
    c.hline(M, 748, inner, INK, 2)

    # ---- third row: three small items ----
    y3 = 764
    third = (inner - 48) // 3
    cols = [
        ("DEPARDIEU TO", "FACE TRIAL",
         "A Paris court orders the actor to stand trial over an alleged "
         "rape in 2018.", draw_gavel),
        ("TANKER SINKS", "OFF IBIZA",
         "A tanker carrying 7,000 tonnes of diesel capsizes off Ibiza. "
         "One is killed.", draw_tanker),
        ("CHESS CROWN", "STILL LEVEL",
         "Gukesh and Sindarov draw a marathon Game 3. The title match "
         "stays level.", draw_chess),
    ]
    for i, (h1, h2, body, art) in enumerate(cols):
        cx = M + i * (third + 24)
        c.text(cx, y3, h1, 2, RED)
        c.text(cx, y3 + 20, h2, 2)
        art(c, cx, y3 + 46, third, 100)
        c.paragraph(cx, y3 + 156, body, third, 2, INK, leading=20)

    # ---- footer ----
    c.hline(M, 992, inner, INK, 2)
    c.text_center(M, 1002, inner, "THE WORLD TODAY  -  27 NOVEMBER 2026", 1,
                  GREY)
    return c


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    page = draw_page()
    data = page.png_bytes()
    path = os.path.join(out_dir, "entry.png")
    with open(path, "wb") as f:
        f.write(data)
    print(f"wrote {path}: {len(data)} bytes, {W}x{H}")


if __name__ == "__main__":
    main()

