#!/usr/bin/env python3
"""Fireplace Classic - milestone 1 generator.

Turns the mock-up room (mockup.build, GTIA 10 + tree, static parts only)
into real screen memory, a display list, and generated DLI routines.

Screen layout (192 lines):
  lines   0- 95  ANTIC mode E, 40 bytes/line   at SCR_E1 ($8000)
  lines  96-165  ANTIC mode F + GTIA 10, 35 rows each shown on 2 lines
                 (two LMS lines per row)       at SCR_B  ($9000)
  lines 166-191  ANTIC mode E                  at SCR_E2 ($9600)
  display list at DL ($9C00)

GTIA 10 pixel values 0-8 select COLPM0-3, COLPF0-3, COLBK.  The band uses:
  0 PM0 wall (also the border)  1 PM1 fire orange   2 PM2 fire dark red
  3 PM3 tree green    4 PF0 brick         5 PF1 mortar / silver
  6 PF2 wood          7 PF3 fire yellow   8 BAK black (firebox)
"""
import random
import numpy as np
import mockup

H, B0, B1 = 192, 96, 166
SCR_E1, SCR_B, SCR_E2, DL = 0x8000, 0x9000, 0x9600, 0x9C00
FW, FH = 38, 28                      # fire cells (1 GTIA px x 2 lines)
FX0 = 36                             # first fire column (GTIA px)
FROW0 = 1                            # first band row the fire covers

s = mockup.build(10, 12, tree=True, static=True)


def col(c):
    h, l = c
    return (h << 4) | (l & 14)


# ---- mode E screen bytes -----------------------------------------------
def pack_e(y):
    row = [s.e[y][0]] + list(s.e[y][:-1])   # one pixel right, to line up with GTIA
    return [(int(row[4 * i]) << 6) | (int(row[4 * i + 1]) << 4) | (int(row[4 * i + 2]) << 2)
            | int(row[4 * i + 3]) for i in range(40)]


e1 = sum((pack_e(y) for y in range(0, B0)), [])
e2 = sum((pack_e(y) for y in range(B1, H)), [])

# ---- decoration on/off patches (mode E bytes that differ) ---------------
def e1_of(sc):
    global s
    keep, s = s, sc
    out = sum((pack_e(y) for y in range(0, B0)), [])
    s = keep
    return out


def patch_runs(off_scene):
    off = e1_of(off_scene)
    idx = [i for i in range(len(e1)) if e1[i] != off[i]]
    runs = []
    for i in idx:
        if runs and i // 40 == runs[-1][0] // 40 and i - (runs[-1][0] + runs[-1][1]) <= 2:
            runs[-1][1] = i - runs[-1][0] + 1
        else:
            runs.append([i, 1])
    out = []
    for a, n in runs:
        adr = SCR_E1 + a
        out += [adr & 0xFF, adr >> 8, n] + e1[a:a + n] + off[a:a + n]
    return out + [0, 0, 0]


PATCH = {"pt_stock": patch_runs(mockup.build(10, 12, tree=True, static=True, stock=False)),
         "pt_garl": patch_runs(mockup.build(10, 12, tree=True, static=True, garl=False)),
         "pt_cand": patch_runs(mockup.build(10, 12, tree=True, static=True, cand=False))}

# ---- band (GTIA 10) bytes: mock-up index -> hardware value ---------------
# mock-up GTIA 10 indices: 0 black, 1 dark red, 2 orange, 3 yellow, 4 tree,
# 5 brick, 6 mortar, 7 wood, 8 wall
# PM0 is also the border colour in GTIA 10, so it holds the wall green;
# fire yellow goes to PF3 (later the missiles use PF3 too: sparks)
IDX2HW = {0: 8, 1: 2, 2: 1, 3: 7, 4: 3, 5: 4, 6: 5, 7: 6, 8: 0}
band = []
for r in range(35):
    y = B0 + 2 * r
    row = [IDX2HW[int(v)] for v in s.g[y]]
    band += [(row[2 * i] << 4) | row[2 * i + 1] for i in range(40)]
mreg = s.g10[B0]                     # band registers (mock-up order)
BAND_HW = {}                         # hardware register -> colour
names = ["COLPM0", "COLPM1", "COLPM2", "COLPM3", "COLPF0", "COLPF1", "COLPF2", "COLPF3", "COLBK"]
for mi, hw in IDX2HW.items():
    BAND_HW[names[hw]] = col(mreg[mi])

# ---- per-line register states and DLI change points ----------------------
E_NAMES = ["COLBK", "COLPF0", "COLPF1", "COLPF2"]


def e_state(y):
    return {E_NAMES[i]: col(s.regs[y][i]) for i in range(4)}


states = {}
for y in range(H):
    if B0 <= y < B1:
        st = dict(BAND_HW)
        st["PRIOR"] = 0x91                # GTIA 10 + fifth player + players on top
    else:
        st = e_state(y)
        st["PRIOR"] = 0x18 if y < 44 else 0x11   # window: PF0/PF1 over players
    states[y] = st

dlis = []                                 # (line whose end triggers, writes)
cur = dict(states[0])
for y in range(1, H):
    want = states[y]
    ch = {k: v for k, v in want.items() if cur.get(k) != v}
    # in mode E lines the PM and PF3 colours are not visible: drop those
    if not (B0 <= y < B1):
        ch = {k: v for k, v in ch.items() if k in E_NAMES + ["PRIOR"]}
    if ch:
        dlis.append((y - 1, ch))
        cur.update(ch)

# the band needs 9 colours + PRIOR: put the invisible ones (PM0-3, PF3)
# on an earlier DLI so the line-boundary DLI only writes 5 registers
pre = {k: v for k, v in states[B0].items() if k.startswith("COLPM") or k == "COLPF3"}
merged = []
for line, ch in dlis:
    if line == B0 - 1:
        late = {k: v for k, v in ch.items() if k not in pre}
        merged.append((B0 - 3, dict(pre)))
        merged.append((line, late))
    else:
        merged.append((line, ch))
dlis = sorted(merged, key=lambda t: t[0])
EXTRA = {63: [("HPOSP3", "#STAR_HPOS"), ("COLPM3", "#$1E")],
         B0 - 3: [("HPOSM0", "spx"), ("HPOSM1", "spx+1"), ("HPOSM2", "spx+2"), ("HPOSM3", "spx+3")]}
assert all(l in [d[0] for d in dlis] for l in EXTRA), "extra writes need an existing DLI line" 
lines = [l for l, _ in dlis]
assert len(lines) == len(set(lines)), "two DLIs on one line"

# ---- display list ------------------------------------------------------
dli_lines = set(lines)
dl = [0x70, 0x70, 0x70]
for y in range(H):
    flag = 0x80 if y in dli_lines else 0
    if y == 0:
        dl += [0x4E | flag, SCR_E1 & 0xFF, SCR_E1 >> 8]
    elif y < B0:
        dl += [0x0E | flag]
    elif y < B1:
        a = SCR_B + ((y - B0) // 2) * 40
        dl += [0x4F | flag, a & 0xFF, a >> 8]
    elif y == B1:
        dl += [0x4E | flag, SCR_E2 & 0xFF, SCR_E2 >> 8]
    else:
        dl += [0x0E | flag]
dl += [0x41, DL & 0xFF, DL >> 8]
assert len(dl) < 1024 - (DL & 0x3FF)
MENU_DL, MENU_SCR = 0x6500, 0x6600
mdl = [0x70, 0x70, 0x70, 0x42, MENU_SCR & 0xFF, MENU_SCR >> 8] + [0x02] * 12 + [0xF0]
for y in range(B0, B1):
    a = SCR_B + ((y - B0) // 2) * 40
    mdl += [0x4F, a & 0xFF, a >> 8]
mdl += [0x41, MENU_DL & 0xFF, MENU_DL >> 8]
assert len(mdl) < 256

# ---- DLI routines (generated, unrolled) ------------------------------------
HW = {"HPOSP3": "$D003", "HPOSM0": "$D004", "HPOSM1": "$D005", "HPOSM2": "$D006",
      "HPOSM3": "$D007", "COLPM0": "$D012", "COLPM1": "$D013", "COLPM2": "$D014", "COLPM3": "$D015",
      "COLPF0": "$D016", "COLPF1": "$D017", "COLPF2": "$D018", "COLPF3": "$D019",
      "COLBK": "$D01A", "PRIOR": "$D01B"}
# write order: what must change exactly at the line boundary first
ORDER = ["PRIOR", "COLBK", "COLPF0", "COLPF1", "COLPF2", "COLPF3",
         "COLPM0", "COLPM1", "COLPM2", "COLPM3"]
# DLI immediates the program changes on the fly (firelight, ember glow,
# garland bulbs): label the lda so the code can poke label+1
LIGHT = {(65, "COLPF1"): "lt_bulb"}
for (l, r) in LIGHT:
    assert any(d[0] == l and r in d[1] for d in dlis), f"no DLI write for {l} {r}"
code = ["; generated by gen_classic.py - DLI chain",
        "; Lean on purpose: mode E lines leave the CPU few cycles, so only A",
        "; is saved and one value loaded before WSYNC; the rest follow it.\n"]
for i, (line, ch) in enumerate(dlis):
    nxt = f"dli{i + 1}" if i + 1 < len(dlis) else "dli0"
    regs = [k for k in ORDER if k in ch]
    code.append(f"dli{i}                            ; end of line {line}")
    code.append("        pha")
    code.append(f"{(LIGHT[(line, regs[0])] + ' ') if (line, regs[0]) in LIGHT else '':8}lda #${ch[regs[0]]:02X}")
    code.append("        sta WSYNC")
    code.append(f"        sta {HW[regs[0]]}")
    for r in regs[1:]:
        code.append(f"{(LIGHT[(line, r)] + ' ') if (line, r) in LIGHT else '':8}lda #${ch[r]:02X}")
        code.append(f"        sta {HW[r]}")
    for r, src in EXTRA.get(line, []):
        code.append(f"        lda {src}")
        code.append(f"        sta {HW[r]}")
    code.append(f"        lda #<{nxt}")
    code.append("        sta VDSLST")
    code.append(f"        lda #>{nxt}")
    code.append("        sta VDSLST+1")
    code.append("        pla")
    code.append("        rti")
# settings page: text at the top, the live firebox band underneath.  One
# DLI on the blank line between them sets the band's registers.
LT_SRC = {}
code.append("menu_dli                        ; settings page -> fire band")
code.append("        pha")
for r in ORDER[1:]:
    src = LT_SRC.get(r, f"#${BAND_HW[r]:02X}")
    code += [f"        lda {src}", f"        sta {HW[r]}"]
for k in range(4):
    code += [f"        lda spx+{k}", f"        sta {HW[f'HPOSM{k}']}"]
code += ["        lda #$3E                ; normal width for the band",
         "        sta $D400", "        lda #$91", "        sta WSYNC",
         "        sta $D01B", "        pla", "        rti"]
code.append("")
open("classic_dli.asm", "w").write("\n".join(code) + "\n")

# ---- tables ------------------------------------------------------------
rng = random.Random(1225)


def dbytes(name, data, align=False):
    out = ["        .align $100"] if align else []
    out.append(name)
    for i in range(0, len(data), 16):
        out.append("        .byte " + ",".join(f"${b:02X}" for b in data[i:i + 16]))
    return "\n".join(out) + "\n"


DECAY_SETS = [[0, 0, 4, 5, 6], [0, 0, 3, 4, 5], [0, 0, 3, 3, 4]]   # small/medium/roaring
DECAY = [[rng.choice(ds) for _ in range(256)] for ds in DECAY_SETS]
# fire rows are stored split: even columns first, then odd columns, so the
# renderer reads both halves with one index (logical column c lives at
# PHYS[c]).  The jitter table maps a physical column to the physical
# column of the cell it pushes into (left, same or right, edges clamped).
HALF = FW // 2
PHYS = [c // 2 if c % 2 == 0 else HALF + c // 2 for c in range(FW)]
LOGC = [0] * FW
for c in range(FW):
    LOGC[PHYS[c]] = c
JYT = []
for k in range(8):
    JYT += [PHYS[min(FW - 1, max(0, LOGC[x] + rng.choice([0, 1, 1, 2]) - 1))] for x in range(FW)]
HEAT_LO, HEAT_HI = [13, 9, 6], [25, 29, 32]


def nib(v):
    if v <= 6:
        return 8          # black (BAK)
    if v < 25:
        return 2          # dark red
    if v < 43:
        return 1          # orange
    return 7              # yellow (PF3)


HITAB = [nib(v) << 4 for v in range(64)]
LOTAB = [nib(v) for v in range(64)]

st0 = states[0]
consts = ["; generated by gen_classic.py\n",
          f"FW      = {FW}\nFH      = {FH}\n",
          f"SCR_E1  = ${SCR_E1:04X}\nSCR_B   = ${SCR_B:04X}\nSCR_E2  = ${SCR_E2:04X}\nDLADR   = ${DL:04X}\n",
          f"FIREDST = ${SCR_B + FROW0 * 40 + FX0 // 2:04X}   ; screen byte of fire cell (0,0)\n",
          f"TOP_BK  = ${st0['COLBK']:02X}\nTOP_PF0 = ${st0['COLPF0']:02X}\n",
          f"TOP_PF1 = ${st0['COLPF1']:02X}\nTOP_PF2 = ${st0['COLPF2']:02X}\n",
          f"TOP_PRIOR = ${st0['PRIOR']:02X}\nTOP_PF3 = $1E\n",
          f"GLASS_L = {48 + 12}\nGLASS_R = {48 + 51}   ; window glass, colour clocks\n",
          f"WIN_X0  = 12\nWIN_X1  = 52\nWIN_Y0  = 17\nWIN_Y1  = 59   ; glass, mode E px/lines\n",
          f"MENU_DL = ${MENU_DL:04X}\nMENU_SCR = ${MENU_SCR:04X}\n",
          f"STAR_HPOS = {48 + 31 + 1 - 3}\n",
          f"CANDLE_HP = {[48 + cx + 1 for cx in (70, 74, 150, 154)]}\n".replace('[', '').replace(']', '').replace('CANDLE_HP = ', '; candles HPOS: ')]
for i, cx in enumerate((70, 74, 150, 154)):
    consts.append(f"CANDLE{i}_HP = {48 + cx + 1}\nCANDLE{i}_TOP = {64 - (9, 6, 6, 9)[i] - 3}\n")
open("classic_const.asm", "w").write("".join(consts))

data = ["; generated by gen_classic.py - tables\n"]
data.append(dbytes("dec_small", DECAY[0], True))
data.append(dbytes("dec_medium", DECAY[1], True))
data.append(dbytes("dec_roar", DECAY[2], True))
data.append(dbytes("jyt", JYT, True))
data.append(dbytes("hitab", HITAB, True))
data.append(dbytes("lotab", LOTAB))
data.append(dbytes("heat_lo", HEAT_LO))
data.append(dbytes("logc", LOGC))
wl = [SCR_E1 + y * 40 for y in range(17, 59)]
data.append(dbytes("winl_lo", [v & 0xFF for v in wl]))
data.append(dbytes("wbrow_lo", [(y * 10) & 0xFF for y in range(42)]))
data.append(dbytes("wbrow_hi", [(y * 10) >> 8 for y in range(42)]))
# Santa: sleigh (8 px) + two reindeer (8 px each) = players 0, 1, 2
SLEIGH = ["...#....", "..###...", "#.####.#", "#######.", ".######."]
DEER_A = ["....#.#.", ".....#..", "######..", "#####...", "#...#..."]
DEER_B = ["....#.#.", ".....#..", "######..", "#####...", ".#.#...."]
sg = []
for deer in (DEER_A, DEER_B):
    for r in range(5):
        for part in (SLEIGH[r], deer[r], deer[r]):
            sg.append(int(part.replace('#', '1').replace('.', '0'), 2))
data.append(dbytes("santa_gfx", sg))
data.append(dbytes("winl_hi", [v >> 8 for v in wl]))
data.append(dbytes("heat_hi", HEAT_HI))
for nm, d in PATCH.items():
    data.append(dbytes(nm, d))
open("classic_data.asm", "w").write("".join(data))

scr = ["; generated by gen_classic.py - screens and display list (load directly)\n"]
for adr, d, nm in ((SCR_E1, e1, "data_e1"), (SCR_B, band, "data_band"), (SCR_E2, e2, "data_e2"), (DL, dl, "data_dl")):
    scr.append(f"        org ${adr:04X}\n")
    scr.append(dbytes(nm, d))
scr.append(f"        org ${MENU_DL:04X}\n")
scr.append(dbytes("data_mdl", mdl))
open("classic_screens.asm", "w").write("".join(scr))

print(f"DLIs: {len(dlis)} at lines {lines}")
print("patches:", {k: len(v) for k, v in PATCH.items()})
print(f"screen bytes: E1 {len(e1)}, band {len(band)}, E2 {len(e2)}, DL {len(dl)}")
