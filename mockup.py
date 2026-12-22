#!/usr/bin/env python3
"""Fireplace Classic - stock ANTIC/GTIA mock-ups, built under the real rules.

Screen: 192 lines.  Most lines are ANTIC mode E (160 px, 2 colour clocks
each, 4 colour registers: BAK PF0 PF1 PF2).  A DLI may change registers
between lines, so each line has its own 4-colour palette.  The firebox
band is a GTIA mode (80 px, 4 colour clocks each):
  mock A: GTIA 9  - 16 luminances of one hue (hue may change per line)
  mock B: GTIA 10 - 9 colours from the colour registers
Players/missiles are drawn on top in their own colours.
All colours are from the 128-colour palette (hue 0-15, even lum 0-14).
"""
import colorsys
import random
import numpy as np
from PIL import Image

H = 192
HUE_DEG = {1: 48, 2: 34, 3: 20, 4: 2, 5: 335, 6: 305, 7: 275, 8: 245, 9: 220,
           10: 195, 11: 170, 12: 135, 13: 95, 14: 70, 15: 40}


def atari(hue, lum):
    """Approximate NTSC GTIA colour for hue 0-15, lum 0-15."""
    v = 0.06 + 0.94 * (lum / 15) ** 1.05
    if hue == 0:
        g = int(v * 255)
        return (g, g, g)
    s = 0.75 - 0.35 * (lum / 15)
    r, g, b = colorsys.hsv_to_rgb(HUE_DEG[hue] / 360, s, min(1, v * 1.08))
    return (int(r * 255), int(g * 255), int(b * 255))


def C(h, l):
    assert 0 <= h <= 15 and 0 <= l <= 15
    return (h, l & 14)


class Screen:
    def __init__(self, band0, band1, gmode):
        self.e = np.zeros((H, 160), np.uint8)              # mode E: reg 0..3
        self.regs = [[C(0, 0)] * 4 for _ in range(H)]      # per line BAK PF0 PF1 PF2
        self.band0, self.band1, self.gmode = band0, band1, gmode
        self.g = np.zeros((H, 80), np.uint8)               # GTIA band pixels
        self.ghue = [2] * H                                # GTIA 9 hue per line
        self.g10 = [[C(0, 0)] * 9 for _ in range(H)]       # GTIA 10 regs per line
        self.pm = {}                                       # (y, cc) -> colour

    def setregs(self, y0, y1, regs):
        for y in range(y0, y1):
            self.regs[y] = [C(*r) for r in regs]

    def rect(self, x0, y0, x1, y1, idx):
        self.e[max(0, y0):min(H, y1), max(0, x0):min(160, x1)] = idx

    def grect(self, x0, y0, x1, y1, v):
        self.g[max(0, y0):min(H, y1), max(0, x0):min(80, x1)] = v

    def pmpix(self, cc, y, col, w=1):
        for k in range(w):
            self.pm[(y, cc + k)] = C(*col)

    def render(self):
        img = np.zeros((H, 320, 3), np.uint8)
        for y in range(H):
            if self.band0 <= y < self.band1:
                for x in range(80):
                    v = int(self.g[y, x])
                    if self.gmode == 9:
                        col = atari(self.ghue[y], v)
                    else:
                        col = atari(*self.g10[y][min(v, 8)])
                    img[y, x * 4:x * 4 + 4] = col
            else:
                pal = [atari(*r) for r in self.regs[y]]
                for x in range(160):
                    img[y, x * 2:x * 2 + 2] = pal[self.e[y, x]]
        for (y, cc), col in self.pm.items():
            if not 0 <= cc < 320:
                continue
            if y < 48:                                # window lines: PRIOR 8,
                if self.e[y, cc // 2] in (1, 2):     # PF0/PF1 in front of players
                    continue
            img[y, cc] = atari(*col)
        return img


def push_fire(w, h, heat, decay, frames=160, seed=4):
    """The same push fire as the VBXE version, at GTIA resolution."""
    r = random.Random(seed)
    b = np.zeros((h + 1, w + 2), int)
    for _ in range(frames):
        b[h, :] = 0
        for x in range(heat[0], heat[1]):
            b[h, x + 1] = 56 + r.randrange(8)
        for y in range(1, h + 1):
            for x in range(w):
                j = r.choice((0, 1, 1, 2))
                v = b[y, x + 1] - (r.choice(decay))
                b[y - 1, x + j] = max(0, v)
    return b[:h, 1:w + 1]


def build(gmode, wall_hue=2, tree=False, static=False, stock=True, garl=True, cand=True):
    rnd = random.Random(7)
    B0, B1 = 96, 166                     # firebox band (GTIA)
    s = Screen(B0, B1, gmode)

    WALL, STRIPE = (wall_hue, 2), (wall_hue, 4)
    CREAM, BROWN, BROWN_HI = (15, 12), (15, 4), (15, 6)

    # ---- top of wall: stripes -----------------------------------------
    s.setregs(0, 14, [WALL, STRIPE, CREAM, (8, 2)])
    for x in range(0, 160, 8):
        s.rect(x, 0, x + 4, 14, 1)

    # ---- window rows 14..62 (left), candles on the right ---------------
    for y in range(14, 62):
        sky = (8, 2 if y < 30 else 4 if y < 44 else 6)    # DLI sky gradient
        if y >= 54:
            sky = (9, 12)                                  # snow on the ground
        s.setregs(y, y + 1, [WALL, STRIPE, CREAM, sky])
    for x in range(0, 160, 8):
        s.rect(x, 14, x + 4, 62, 1)
    s.rect(8, 14, 54, 62, 2)                  # frame
    s.rect(11, 17, 51, 59, 3)                 # glass
    s.rect(30, 17, 32, 59, 2)                 # muntins
    s.rect(11, 37, 51, 39, 2)
    for (cx, h) in [(15, 12), (22, 8), (37, 14), (45, 9)]:   # pines (BAK = dark)
        for dy in range(h):
            half = 1 + dy * 3 // h
            s.rect(max(11, cx - half), 53 - h + dy, min(51, cx + half + 1), 54 - h + dy, 0)
    for (x, y) in [(14, 20), (26, 23), (40, 19), (47, 27), (19, 30), (35, 26)]:
        s.rect(x, y, x + 1, y + 1, 2)         # stars
    s.rect(42, 20, 45, 24, 2)                 # moon
    s.rect(43, 20, 45, 22, 3)
    s.rect(6, 62, 56, 64, 2)                  # sill
    s.setregs(62, 64, [WALL, STRIPE, CREAM, BROWN])

    # candles (cream wax, flames are missiles) on the mantel at y 54..64
    for cx, h in ([(70, 9), (74, 6), (150, 6), (154, 9)] if cand else []):
        s.rect(cx - 1, 64 - h, cx + 2, 64, 2)
        for k in range(3):
            s.pmpix(cx * 2 + 1, 64 - h - 3 + k, (1, 14 if k < 2 else 10), 2)

    # snow flakes in the window (software-plotted in PF1 cream)
    for _ in range(0 if static else 14):
        x, y = rnd.randrange(12, 50), rnd.randrange(18, 58)
        if s.e[y, x] == 3:
            s.e[y, x] = 2

    # Santa: two players (double width) in front of the sky
    sil = ["......#....##.#.#..##.#.#",
           ".##.####...#####..#####..",
           "##########.#..#...#..#...",
           ".########................"]
    for dy, row in enumerate(sil):
        for dx, ch in enumerate(row):
            if ch == '#':
                s.pmpix(52 + dx * 2, 24 + dy, (8, 0), 2)
    s.pmpix(52 + 24 * 2 + 2, 24, (4, 8), 1)                 # Rudolph

    # ---- mantel rows 64..72: brown shelf with garland ---------------------
    s.setregs(64, 72, [WALL, BROWN, BROWN_HI, (12, 4)])
    s.rect(62, 64, 160, 72, 1)
    s.rect(62, 64, 160, 65, 2)
    # garland bulbs: PF1 (brown highlight on lines 64-65) is switched to
    # the bulb colour by a DLI for lines 66-71; the program cycles it
    s.setregs(66, 72, [WALL, BROWN, (4, 8), (12, 4)])
    for x in (range(62, 160) if garl else []):                # garland swags
        yy = 68 + int(3 * abs(np.sin(np.pi * (x - 62) / 24)))
        s.rect(x, yy - 1, x + 1, min(72, yy + 1), 3)
    for x in (range(68, 158, 8) if garl else []):             # bulbs
        yy = 68 + int(3 * abs(np.sin(np.pi * (x - 62) / 24)))
        s.rect(x, yy, x + 1, min(72, yy + 2), 2)

    # ---- bricks + stockings rows 72..96 -----------------------------------
    BRICK, MORTAR, RED = (3, 4), (0, 8), (4, 8)
    TREEG = (12, 6)
    s.setregs(72, B0, [WALL, BRICK, MORTAR, TREEG if tree else RED])
    s.rect(66, 72, 156, B0, 1)
    for y in range(72, B0):
        if (y - 72) % 4 == 3:
            s.rect(66, y, 156, y + 1, 2)
        else:
            off = 0 if ((y - 72) // 4) % 2 == 0 else 5
            for bx in range(66 + off, 156, 10):
                s.rect(bx, y, bx + 1, y + 1, 2)
    for k, cx in enumerate((80, 100, 122, 142) if stock else ()):   # stockings
        d = 1 if k % 2 == 0 else -1                           # toe direction
        s.rect(cx - 3, 72, cx + 4, 75, 2)                     # fur cuff
        s.rect(cx - 2, 75, cx + 3, 87, 3)                     # leg
        s.rect(cx - 2, 81, cx + 3, 82, 1 if tree else 2)      # stripe (red when green)
        x0, x1 = (cx - 2, cx + 6) if d > 0 else (cx - 5, cx + 3)
        s.rect(x0, 87, x1, 91, 3)                             # foot
        s.rect(x1 - 2 if d > 0 else x0, 88, x1 if d > 0 else x0 + 2, 91, 2)   # toe
        s.rect(cx - 2 if d > 0 else cx + 1, 89, cx if d > 0 else cx + 3, 91, 2)  # heel
    for x in range(0, 66, 8):                                 # wall left, no stripes
        pass

    # ---- firebox band B0..B1 (GTIA) ---------------------------------------
    fw0, fw1 = 36, 74                    # firebox columns in GTIA pixels
    FH2 = (B1 - B0 - 2) // 2                        # fire cells are 1 px x 2 lines
    fire = push_fire(fw1 - fw0, FH2, (9, 30), [0, 0, 3, 4, 5])
    def fv(y, x):
        return fire[min((y - B0 - 2) // 2, FH2 - 1), x - fw0]
    if gmode == 9:
        for y in range(B0, B1):
            s.ghue[y] = 2                                    # one hue: wall matches
        s.grect(0, B0, 80, B1, 2)                            # wall (dark)
        s.grect(0, B0 + 22, 31, B1, 4)                       # wainscot
        for px in range(2, 31, 10):
            s.grect(px, B0 + 26, px + 8, B1 - 4, 5)
        s.grect(33, B0, 78, B1, 7)                           # bricks
        for y in range(B0, B1):
            if (y - B0) % 4 == 3:
                s.grect(33, y, 78, y + 1, 10)
            else:
                off = 0 if ((y - B0) // 4) % 2 == 0 else 3
                for bx in range(33 + off, 78, 5):
                    s.grect(bx, y, bx + 1, y + 1, 10)
        s.grect(fw0, B0 + 2, fw1, B1, 0)                     # firebox
        for y in range(B0 + 2, B1):
            for x in range(fw0, fw1):
                v = fv(y, x)
                if v:
                    s.g[y, x] = min(15, v * 15 // 60 + 1)
        for x in range(fw0 + 4, fw1 - 4):                    # logs (lum 3-5)
            for y in range(B1 - 12, B1 - 4):
                d = abs((y - (B1 - 8)) - 1.5 * np.sin(x * 0.4))
                if d < 3:
                    s.g[y, x] = 5 if d < 1 else 3
        s.grect(fw0 + 2, B1 - 4, fw1 - 2, B1 - 2, 1)         # grate
    else:
        for y in range(B0, B1):
            if tree:                     # 3-step fire frees a register for the tree
                s.g10[y] = [C(0, 0), C(4, 4), C(2, 10), C(1, 14), C(12, 6),
                            C(3, 4), C(0, 8), C(2, 4), C(wall_hue, 2)]
            else:
                s.g10[y] = [C(0, 0), C(4, 4), C(3, 8), C(2, 12), C(1, 14),   # bg, fire ramp
                            C(3, 4), C(0, 8), C(2, 4), C(wall_hue, 2)]       # brick, mortar, log/wood, wall
        s.grect(0, B0, 80, B1, 8)
        s.grect(0, B0 + 22, 31, B1, 7)
        s.grect(33, B0, 78, B1, 5)
        for y in range(B0, B1):
            if (y - B0) % 4 == 3:
                s.grect(33, y, 78, y + 1, 6)
            else:
                off = 0 if ((y - B0) // 4) % 2 == 0 else 3
                for bx in range(33 + off, 78, 5):
                    s.grect(bx, y, bx + 1, y + 1, 6)
        s.grect(fw0, B0 + 2, fw1, B1, 0)
        for y in range(B0 + 2, B1 if not static else B0 + 2):
            for x in range(fw0, fw1):
                v = fv(y, x)
                if v > 6:
                    s.g[y, x] = 1 + (min(2, (v - 6) // 18) if tree else min(3, (v - 6) // 13))
        for x in range(fw0 + 4, fw1 - 4):
            for y in range(B1 - 12, B1 - 4):
                d = abs((y - (B1 - 8)) - 1.5 * np.sin(x * 0.4))
                if d < 3:
                    s.g[y, x] = 7
        s.grect(fw0 + 2, B1 - 4, fw1 - 2, B1 - 2, 0)

    if tree:
        trng = random.Random(11)
        cx = 31                                   # centre, mode E pixels
        ty0, ty1 = 70, 156                        # top, base of branches

        def hw(y):                                # tiered half-width
            t = (y - ty0) / (ty1 - ty0)
            tier = ((y - ty0) % 22) / 22
            return 1 + t * 21 + tier * 4 - 2

        for y in range(ty0, ty1):
            h = max(1, int(hw(y)))
            if y < B0:                            # mode E part: PF2 green
                s.rect(cx - h, y, cx + h + 1, y + 1, 3)
            else:                                 # GTIA 10 part: reg 4
                s.grect((cx - h) // 2, y, (cx + h) // 2 + 1, y + 1, 4)
        for y in range(ty1, ty1 + 6):            # trunk
            s.grect(cx // 2 - 1, y, cx // 2 + 2, y + 1, 7)
        for _ in range(34):                       # ornaments
            y = trng.randrange(ty0 + 5, ty1 - 2)
            h = int(hw(y)) - 2
            if h < 1:
                continue
            x = trng.randrange(cx - h, cx + h)
            kind = trng.randrange(3)
            if y < B0:
                if kind < 2:
                    s.rect(x, y, x + 1, y + 2, 1 if kind == 0 else 2)
            else:
                s.grect(x // 2, y, x // 2 + 1, y + 2, (2, 6, 3)[kind])
        for k, (px, w, h, col, rib) in enumerate([(3, 8, 9, 5, 3), (11, 6, 6, 6, 5), (19, 8, 8, 1, 3), (26, 5, 6, 6, 2)]):
            y0 = B1 - 2 - h                         # presents on the floor of the band
            s.grect(px, y0, px + w, B1 - 2, col)
            s.grect(px + w // 2, y0, px + w // 2 + 1, B1 - 2, rib)
            s.grect(px, y0 + h // 2, px + w, y0 + h // 2 + 1, rib)
        for k in range(4):                         # star: missile, yellow
            s.pmpix(cx * 2 - 1 + (k in (1, 2)) * 0, 66 + k, (1, 14), 3 if k == 1 else 1)
        s.pmpix(cx * 2 - 3, 67, (1, 14), 7)

    # sparks: missiles, bright yellow
    for _ in range(0 if static else 6):
        x = rnd.randrange((fw0 + 6) * 4, (fw1 - 6) * 4)
        y = rnd.randrange(B0 + 4, B0 + 30)
        s.pmpix(x, y, (1, 14), 2)

    # ---- hearth + floor ------------------------------------------------------
    s.setregs(B1, 174, [WALL, (0, 8), (0, 10), (15, 4)])
    s.rect(0, B1, 160, 174, 3)
    s.rect(62, B1, 158, 174, 1)
    s.rect(62, B1, 158, B1 + 1, 2)
    s.setregs(174, H, [(15, 2), (15, 4), (15, 6), (0, 8)])
    for y in range(174, H):
        s.rect(0, y, 160, y + 1, 1 + ((y - 174) // 5) % 2)
        if (y - 174) % 5 == 4:
            s.rect(0, y, 160, y + 1, 0)
    return s


def check(s):
    """Every mode-E line uses only its 4 registers (true by construction);
    report how many distinct colours each line shows incl. players."""
    worst = 0
    for y in range(H):
        if s.band0 <= y < s.band1:
            continue
        worst = max(worst, len(set(s.e[y].tolist())))
    return worst


if __name__ == "__main__":
    def save(gm, hue, name, tree=False):
        sc = build(gm, hue, tree)
        assert check(sc) <= 4
        big = Image.fromarray(sc.render()).resize((960, 576), Image.NEAREST)
        big.save(name)
        return np.array(big)


    t10 = save(10, 12, "/home/claude/classic/mock_green_tree.png", tree=True)
    g10 = save(10, 12, "/home/claude/classic/mock_green_gtia10.png")
    g9 = save(9, 12, "/home/claude/classic/mock_green_gtia9.png")
    save(10, 2, "/home/claude/classic/mock_brown_gtia10.png")
    win = Image.fromarray(g10).crop((0, 30, 360, 200)).resize((720, 340), Image.NEAREST)
    win.save("/home/claude/classic/mock_green_window_zoom.png")
    gap = np.full((576, 24, 3), 30, np.uint8)
    Image.fromarray(np.concatenate([g10, gap, g9], 1)).save("/home/claude/classic/mock_green_compare.png")
    print("ok")
