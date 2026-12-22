#!/usr/bin/env python3
"""VBXE Fireplace - tune data generator (milestone 2).

All eight melodies are traditional / 18th-19th century and in the
public domain.  Writes music.asm: pitch tables (PAL + NTSC), tune
table and note streams.

Stream format (per voice): pairs (note, frames); note 0 = rest,
1..72 = semitone from C2; $FF ends the voice.
Durations below are in 16th-note units:
  s=1 e=2 e.=3 q=4 q.=6 h=8 h.=12 w=16
"""
import re

DUR = {'s': 1, 'e': 2, 'e.': 3, 'q': 4, 'q.': 6, 'h': 8, 'h.': 12, 'w': 16}
NOTE = {'C': 0, 'C#': 1, 'Db': 1, 'D': 2, 'D#': 3, 'Eb': 3, 'E': 4, 'F': 5, 'F#': 6,
        'Gb': 6, 'G': 7, 'G#': 8, 'Ab': 8, 'A': 9, 'A#': 10, 'Bb': 10, 'B': 11}


def pitch(n):                       # 'F#4' -> semitone index (C2 = 1)
    m = re.match(r"([A-G][#b]?)(\d)$", n)
    return NOTE[m.group(1)] + (int(m.group(2)) - 2) * 12 + 1


def melody(text):
    out = []
    for tok in text.replace('|', ' ').split():
        n, d = tok.split(':')
        out.append((0 if n == 'R' else pitch(n), DUR[d]))
    return out


def bass(text, octave_root=None):
    """'G:16 C:8 ...' -> bass notes in E2..D#3 (rests as R)."""
    out = []
    for tok in text.replace('|', ' ').split():
        n, d = tok.split(':')
        if n == 'R':
            out.append((0, int(d)))
            continue
        p = NOTE[n] + 1                 # C2..B2
        if p < 5:                       # keep C..D# up an octave (C3..)
            p += 12
        out.append((p, int(d)))
    return out


TUNES = []

# 1. Jingle Bells (J. Pierpont, 1857) - chorus twice, key G
jb = """B4:q B4:q B4:h | B4:q B4:q B4:h | B4:q D5:q G4:q. A4:e | B4:w |
C5:q C5:q C5:q. C5:e | C5:q B4:q B4:q B4:e B4:e | B4:q A4:q A4:q B4:q | A4:h D5:h |
B4:q B4:q B4:h | B4:q B4:q B4:h | B4:q D5:q G4:q. A4:e | B4:w |
C5:q C5:q C5:q. C5:e | C5:q B4:q B4:q B4:e B4:e | D5:q D5:q C5:q A4:q | G4:w"""
jbb = "G:8 D:8 " * 4 + "C:8 G:8 G:8 D:8 A:8 E:8 D:8 A:8 " + "G:8 D:8 " * 4 + "C:8 G:8 G:8 D:8 D:8 A:8 G:16"
TUNES.append(("Jingle Bells", 6, melody(jb + " | " + jb), bass(jbb + " " + jbb)))

# 2. Deck the Halls (Welsh traditional) - key G
dh_a = """D5:q. C5:e B4:q A4:q | G4:q A4:q B4:q G4:q | A4:e B4:e C5:e A4:e B4:q. A4:e | G4:q F#4:q G4:h |"""
dh = dh_a + dh_a + """
A4:q. B4:e C5:q A4:q | B4:q. C5:e D5:q A4:q | B4:e C#5:e D5:q E5:e F#5:e G5:q | F#5:q E5:q D5:h |
D5:q. C5:e B4:q A4:q | G4:q A4:q B4:q G4:q | E5:e E5:e E5:e E5:e D5:q. C5:e | B4:q A4:q G4:h"""
dhb_a = "G:16 G:16 D:16 G:8 D:8 "
dhb = dhb_a + dhb_a + "D:16 G:8 D:8 A:8 D:8 D:16 G:16 G:16 C:8 D:8 G:16"
TUNES.append(("Deck the Halls", 6, melody(dh), bass(dhb)))

# 3. We Wish You a Merry Christmas (English traditional) - key G, 3/4
ww_a = """G4:q G4:e A4:e G4:e F#4:e | E4:q E4:q E4:q | A4:q A4:e B4:e A4:e G4:e | F#4:q D4:q D4:q |
B4:q B4:e C5:e B4:e A4:e | G4:q E4:q D4:e D4:e | E4:q A4:q F#4:q |"""
ww = "D4:q | " + ww_a + " G4:h D4:q | " + """
G4:q G4:q G4:q | F#4:h F#4:q | G4:q F#4:q E4:q | D4:h A4:q | B4:q A4:q G4:q | D5:q D4:q D4:e D4:e |
E4:q A4:q F#4:q | G4:h D4:q | """ + ww_a + " G4:h R:q"
wwb_a = "G:12 C:12 A:12 D:12 B:12 E:12 C:4 D:8 "
wwb = "R:4 " + wwb_a + "G:12 G:12 D:12 E:12 D:12 G:12 D:12 C:4 D:8 G:12 " + wwb_a + "G:12"
TUNES.append(("We Wish You a Merry Christmas", 5, melody(ww), bass(wwb)))

# 4. O Christmas Tree (German traditional) - key G, 3/4
ot_a = """G4:e. G4:s G4:q. A4:e | B4:e. B4:s B4:q. B4:e | A4:e B4:e C5:q F#4:q |"""
ot = ("D4:q | " + ot_a + " A4:q G4:q D4:q | " + ot_a + " A4:q G4:q D5:q | " + """
D5:e. B4:s E5:q. D5:e | D5:e. C5:s C5:q. C5:e | C5:e. A4:s D5:q. C5:e | C5:q B4:q D4:q | """
      + ot_a + " A4:q G4:h")
otb_a = "G:12 G:12 C:6 D:6 G:12 "
otb = "R:4 " + otb_a + otb_a + "G:6 C:6 D:12 D:12 G:12 " + otb_a
TUNES.append(("O Christmas Tree", 8, melody(ot), bass(otb)))

# 5. Joy to the World (Watts 1719 / Mason 1839) - key D, 2/4
jw = """D5:q C#5:e. B4:s | A4:q. G4:e | F#4:q E4:q | D4:q. A4:e | B4:q. B4:e | C#5:q. C#5:e | D5:q. D5:e |
D5:e C#5:e B4:e A4:e | A4:e. G4:s F#4:e D5:e | D5:e C#5:e B4:e A4:e | A4:e. G4:s F#4:e F#4:e |
F#4:e F#4:e F#4:e F#4:s G4:s | A4:q. G4:s F#4:s | E4:e E4:e E4:e E4:s F#4:s | G4:q. F#4:s E4:s |
D4:e D5:q B4:e | A4:e. G4:s F#4:e G4:e | F#4:q E4:q | D4:h"""
jwb = ("D:8 D:8 A:8 D:8 G:8 A:8 D:8 D:8 D:8 D:8 D:8 D:8 D:8 A:8 A:8 "
       "D:4 G:4 D:8 A:8 D:8")
TUNES.append(("Joy to the World", 7, melody(jw), bass(jwb)))

# 6. Silent Night (Gruber, 1818) - key C, 6/8
sn = """G4:q. A4:e G4:q | E4:h. | G4:q. A4:e G4:q | E4:h. | D5:h D5:q | B4:h. | C5:h C5:q | G4:h. |
A4:h A4:q | C5:q. B4:e A4:q | G4:q. A4:e G4:q | E4:h. | A4:h A4:q | C5:q. B4:e A4:q | G4:q. A4:e G4:q | E4:h. |
D5:h D5:q | F5:q. D5:e B4:q | C5:h. | E5:h. | C5:q G4:q E4:q | G4:q. F4:e D4:q | C4:h. | R:h."""
snb = ("C:12 " * 4 + "G:12 G:12 C:12 C:12 F:12 F:12 C:12 C:12 F:12 F:12 C:12 C:12 "
       "G:12 G:12 C:12 C:12 C:12 G:12 C:12 R:12")
TUNES.append(("Silent Night", 8, melody(sn), bass(snb)))

# 7. Away in a Manger ("Mueller", J. R. Murray, 1887) - key F, 3/4
am = """C5:q | C5:q Bb4:q A4:q | A4:q G4:q F4:q | F4:q E4:q D4:q | C4:h C4:q | C4:q D4:q C4:q | C4:q G4:q E4:q |
D4:q C4:q F4:q | A4:h C5:q | C5:q Bb4:q A4:q | A4:q G4:q F4:q | F4:q E4:q D4:q | C4:h C4:q |
Bb4:q A4:q G4:q | A4:q G4:q F4:q | G4:q D4:q E4:q | F4:h."""
amb = ("R:4 F:12 F:12 A#:12 F:12 C:12 C:12 C:12 F:12 "
       "F:12 F:12 A#:12 F:12 C:12 F:12 C:12 F:12")
TUNES.append(("Away in a Manger", 8, melody(am), bass(amb)))

# 8. Good King Wenceslas (Piae Cantiones 1582 / Neale 1853) - key G
gk_a = """G4:q G4:q G4:q A4:q | G4:q G4:q D4:h | E4:q D4:q E4:q F#4:q | G4:h G4:h |"""
gk = gk_a + gk_a + """
D5:q C5:q B4:q A4:q | B4:q A4:q G4:h | E4:q D4:q E4:q F#4:q | G4:h G4:h |
D4:q D4:q E4:q F#4:q | G4:q G4:q A4:h | D5:q C5:q B4:q A4:q | G4:h C5:h | G4:w"""
gkb_a = "G:16 G:8 D:8 C:8 D:8 G:16 "
gkb = gkb_a + gkb_a + "G:16 G:16 C:8 D:8 G:16 G:16 G:8 D:8 G:8 D:8 G:8 C:8 G:16"
TUNES.append(("Good King Wenceslas", 7, melody(gk), bass(gkb)))

# ---------------------------------------------------------------------
PAL_CLK, NTSC_CLK = 1773447, 1789790


def f_of(p):                         # p: 1 = C2
    midi = p + 35
    return 440.0 * 2 ** ((midi - 69) / 12)


def tab16(clk):                      # 16-bit, 1.79 MHz: f = clk / (2 (N+7))
    return [0] + [round(clk / (2 * f_of(p)) - 7) for p in range(1, 73)]


def tab8_15k(clk):                   # 8-bit, 15 kHz: f = (clk/114) / (2 (N+1))
    out = [0]
    for p in range(1, 73):
        n = round(clk / 114 / (2 * f_of(p)) - 1)
        out.append(n if 0 <= n <= 255 else 0)
    return out


def check():
    for name, unit, mel, bas in TUNES:
        lm = sum(d for _, d in mel)
        lb = sum(d for _, d in bas)
        assert lm == lb, f"{name}: melody {lm} units, bass {lb} units"
        for _, d in mel + bas:
            assert d * unit <= 255, f"{name}: note too long"
        for p, _ in bas:
            assert p == 0 or 5 <= p <= 16, (name, p)


def stream(notes, unit):
    b = []
    for p, d in notes:
        b += [p, d * unit]
    return b + [0xFF]


def dbytes(name, data):
    s = [name]
    for i in range(0, len(data), 16):
        s.append("        .byte " + ",".join(f"${x:02X}" for x in data[i:i + 16]))
    return "\n".join(s) + "\n"


def write(path="music.asm"):
    check()
    out = ["; VBXE Fireplace - music data, generated by music.py\n"]
    out.append(f"NTUNES  = {len(TUNES)}\n")
    p16, n16 = tab16(PAL_CLK), tab16(NTSC_CLK)
    out.append(dbytes("mel_lo_pal", [v & 0xFF for v in p16]))
    out.append(dbytes("mel_hi_pal", [v >> 8 for v in p16]))
    out.append(dbytes("mel_lo_ntsc", [v & 0xFF for v in n16]))
    out.append(dbytes("mel_hi_ntsc", [v >> 8 for v in n16]))
    out.append(dbytes("bas_pal", tab8_15k(PAL_CLK)))
    out.append(dbytes("bas_ntsc", tab8_15k(NTSC_CLK)))
    lo_m, hi_m, lo_b, hi_b = [], [], [], []
    body = []
    for i, (name, unit, mel, bas) in enumerate(TUNES):
        body.append(f"; {i + 1}. {name}\n")
        body.append(dbytes(f"tune{i}_m", stream(mel, unit)))
        body.append(dbytes(f"tune{i}_b", stream(bas, unit)))
    out.append("tune_mlo .byte " + ",".join(f"<tune{i}_m" for i in range(len(TUNES))) + "\n")
    out.append("tune_mhi .byte " + ",".join(f">tune{i}_m" for i in range(len(TUNES))) + "\n")
    out.append("tune_blo .byte " + ",".join(f"<tune{i}_b" for i in range(len(TUNES))) + "\n")
    out.append("tune_bhi .byte " + ",".join(f">tune{i}_b" for i in range(len(TUNES))) + "\n")
    out += body
    open(path, "w").write("".join(out))
    for name, unit, mel, bas in TUNES:
        secs = sum(d for _, d in mel) * unit / 50
        print(f"{name:32s} {secs:5.1f} s PAL")


if __name__ == "__main__":
    write()
