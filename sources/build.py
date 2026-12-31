#!/usr/bin/env python3
"""Add GF Latin Core coverage to Baksei Pro: accented Latin-1 and
Latin Extended-A letters as composites of the bird letters plus
bold accent marks, plus common punctuation."""
import os, unicodedata
from fontTools.ttLib import TTFont
from fontTools.ttLib.tables._g_l_y_f import Glyph, GlyphComponent
from fontTools.ttLib.tables.ttProgram import Program

BASE = os.path.expanduser("~/workspace/your_files/baksei-pro")
TTF = os.path.join(BASE, "BakseiPro-Regular.ttf")
font = TTFont(TTF)
glyf, hmtx = font["glyf"], font["hmtx"]
cmap = font.getBestCmap()

# --- accent mark glyphs (bold shapes, ~560 wide, baseline at 0) ---
def poly(points):
    return [(round(x), round(y), True) for x, y in points]

ACCENTS = {
    "grave":      [poly([(60, 430), (300, 430), (520, 60), (300, 60)])],
    "acute":      [poly([(40, 60), (260, 60), (500, 430), (280, 430)])],
    "circumflex": [poly([(20, 60), (280, 460), (540, 60), (420, 60),
                          (280, 300), (140, 60)])],
    "tilde":      [poly([(20, 200), (160, 340), (320, 200), (540, 320),
                          (540, 180), (380, 60), (220, 200), (20, 80)])],
    "macron":     [poly([(40, 200), (520, 200), (520, 330), (40, 330)])],
    "breve":      [poly([(40, 330), (160, 330), (200, 180), (280, 140),
                          (360, 180), (400, 330), (520, 330),
                          (460, 90), (280, 20), (100, 90)])],
    "dotaccent":  [poly([(200, 90), (360, 90), (360, 300), (200, 300)])],
    "dieresis":   [poly([(60, 110), (220, 110), (220, 320), (60, 320)]),
                   poly([(340, 110), (500, 110), (500, 320), (340, 320)])],
    "ring":       [poly([(280, 440), (440, 380), (500, 220), (440, 60),
                          (280, 0), (120, 60), (60, 220), (120, 380)]),
                   poly([(280, 330), (380, 290), (400, 220), (380, 150),
                          (280, 110), (180, 150), (160, 220), (180, 290)])[::-1]],
    "ogonek":     [poly([(300, 320), (460, 320), (460, 60), (300, -160),
                          (140, -160), (300, 40), (300, 320)])],
    "caron":      [poly([(20, 430), (140, 430), (280, 190), (420, 430),
                          (540, 430), (280, 20)])],
    "cedilla":    [poly([(180, 320), (380, 320), (380, 200), (460, 60),
                          (360, -120), (140, -120), (220, 20), (180, 120)])],
    "hungarumlaut": [poly([(60, 430), (200, 430), (300, 60), (180, 60)]),
                     poly([(320, 430), (460, 430), (560, 60), (440, 60)])],
    "slash":      [poly([(420, 1500), (620, 1500), (140, -100), (-60, -100)])],
}
MARK_TO_ACCENT = {
    0x0300: "grave", 0x0301: "acute", 0x0302: "circumflex",
    0x0303: "tilde", 0x0304: "macron", 0x0306: "breve",
    0x0307: "dotaccent", 0x0308: "dieresis", 0x030A: "ring",
    0x0328: "ogonek", 0x030C: "caron", 0x0327: "cedilla",
    0x030B: "hungarumlaut",
}
BELOW = {"cedilla", "ogonek"}

def add_glyph(name, contours, advance):
    g = Glyph(); g.program = Program()
    coords, end_pts, flags = [], [], []
    for contour in contours:
        for x, y, on in contour:
            coords.append((x, y)); flags.append(1 if on else 0)
        end_pts.append(len(coords) - 1)
    from fontTools.ttLib.tables._g_l_y_f import GlyphCoordinates
    g.coordinates = GlyphCoordinates(coords)
    g.endPtsOfContours = end_pts
    g.flags = flags
    g.numberOfContours = len(end_pts)
    glyf[name] = g
    hmtx[name] = (advance, min(x for x, y in coords) if coords else 0)
    g.recalcBounds(glyf)
    return g

for accent, contours in ACCENTS.items():
    if accent not in glyf:
        add_glyph(accent, contours, 560)

def add_composite(name, parts, advance):
    """parts: [(glyph_name, dx, dy, scale_x, scale_y)]"""
    g = Glyph(); g.program = Program()
    g.numberOfContours = -1
    g.components = []
    for gn, dx, dy, sx, sy in parts:
        c = GlyphComponent()
        c.glyphName = gn
        c.x, c.y = round(dx), round(dy)
        c.flags = 0x0004  # ROUND_XY_TO_GRID
        if sx != 1.0 or sy != 1.0:
            c.transform = [[sx, 0], [0, sy]]
        g.components.append(c)
    glyf[name] = g
    hmtx[name] = (advance, 0)
    g.recalcBounds(glyf)
    return g

added = []
# accented letters from Unicode decomposition (Latin-1 + Ext-A)
for cp in list(range(0xC0, 0x100)) + list(range(0x100, 0x180)):
    if cp in cmap or cp in (0xD7, 0xF7):
        continue
    decomp = unicodedata.decomposition(chr(cp))
    if not decomp or decomp.startswith("<"):
        continue
    parts_cp = [int(p, 16) for p in decomp.split()]
    if len(parts_cp) != 2 or parts_cp[1] not in MARK_TO_ACCENT:
        continue
    base_cp, mark_cp = parts_cp
    if base_cp not in cmap:
        continue
    base_gn = cmap[base_cp]
    accent = MARK_TO_ACCENT[mark_cp]
    adv, _ = hmtx[base_gn]
    base_g = glyf[base_gn]
    cx = (base_g.xMin + base_g.xMax) / 2
    if accent in BELOW:
        dy = -330
    else:
        top = base_g.yMax
        dy = top - 30
    dx = cx - 280
    name = f"uni{cp:04X}"
    add_composite(name, [(base_gn, 0, 0, 1, 1), (accent, dx, dy, 1, 1)], adv)
    cmap[cp] = name
    added.append(cp)

# special letters approximated from existing bird letters
SPECIALS = {
    0xC6: ("A", "E"), 0xE6: ("a", "e"),      # Æ æ
    0x152: ("O", "E"), 0x153: ("o", "e"),    # Œ œ
    0x132: ("I", "J"), 0x133: ("i", "j"),    # Ĳ ĳ
}
for cp, (a, b) in SPECIALS.items():
    if cp in cmap:
        continue
    ga, gb = cmap[ord(a)], cmap[ord(b)]
    adv_a, _ = hmtx[ga]
    adv = round(adv_a * 1.35)
    add_composite(f"uni{cp:04X}",
                  [(ga, 0, 0, 0.82, 1), (gb, adv_a * 0.62, 0, 0.82, 1)], adv)
    cmap[cp] = f"uni{cp:04X}"; added.append(cp)

for cp, base in [(0xD8, "O"), (0xF8, "o")]:   # Ø ø
    if cp in cmap:
        continue
    gn = cmap[ord(base)]; adv, _ = hmtx[gn]
    g = glyf[gn]; cx = (g.xMin + g.xMax) / 2
    add_composite(f"uni{cp:04X}",
                  [(gn, 0, 0, 1, 1), ("slash", cx - 280, 0, 1, 1)], adv)
    cmap[cp] = f"uni{cp:04X}"; added.append(cp)

for cp, base in [(0xD0, "D"), (0xF0, "o"), (0xDE, "P"), (0xFE, "p"),
                 (0xDF, "B"), (0x110, "D"), (0x111, "d"), (0x126, "H"),
                 (0x127, "h"), (0x141, "L"), (0x142, "l"), (0x14A, "N"),
                 (0x14B, "n"), (0x166, "T"), (0x167, "t"), (0x192, "f"),
                 (0x17F, "s"), (0x131, "i"), (0x138, "k"),
                 (0x13F, "L"), (0x140, "l"), (0x149, "n")]:
    if cp in cmap:
        continue
    gn = cmap[ord(base)]; adv, _ = hmtx[gn]
    add_composite(f"uni{cp:04X}", [(gn, 0, 0, 1, 1)], adv)
    cmap[cp] = f"uni{cp:04X}"; added.append(cp)

# punctuation / symbols from existing glyphs
hyphen, apostrophe = cmap[0x2D], cmap[0x27]
period, comma = cmap[0x2E], cmap[0x2C]
PUNCT = {
    0x2013: [(hyphen, 0, 0, 1.6, 1)],                    # en dash
    0x2014: [(hyphen, 0, 0, 1.6, 1), (hyphen, 900, 0, 1.6, 1)],
    0x2018: [(apostrophe, 0, 0, -1, 1)],
    0x2019: [(apostrophe, 0, 0, 1, 1)],
    0x201C: [(apostrophe, 0, 0, -1, 1), (apostrophe, 420, 0, -1, 1)],
    0x201D: [(apostrophe, 0, 0, 1, 1), (apostrophe, 420, 0, 1, 1)],
    0x2022: [(period, 0, 420, 1.4, 1.4)],                # bullet
    0x2026: [(period, 0, 0, 1, 1), (period, 460, 0, 1, 1),
             (period, 920, 0, 1, 1)],                    # ellipsis
    0x00A1: [(cmap[0x21], 0, 0, 1, -1)],                 # ¡
    0x00BF: [(cmap[0x3F], 0, 0, 1, -1)],                 # ¿
    0x20AC: [(cmap[ord("C")], 0, 0, 1, 1)],              # € approx
    0x00A3: [(cmap[ord("L")], 0, 0, 1, 1)],              # £ approx
    0x00A5: [(cmap[ord("Y")], 0, 0, 1, 1)],              # ¥ approx
    0x00A9: [(cmap[ord("C")], 0, 0, 0.8, 0.8)],          # © approx
    0x00AE: [(cmap[ord("R")], 0, 0, 0.8, 0.8)],          # ® approx
    0x00B0: [("ring", 0, 900, 0.8, 0.8)],                # °
    0x00B1: [(cmap[0x2B], 0, 0, 1, 1)],                  # ± approx
    0x00D7: [(cmap[ord("x")], 0, 0, 1, 1)],              # ×
    0x00F7: [(hyphen, 0, 260, 1.4, 1)],                  # ÷ approx
    0x00A7: [(cmap[ord("S")], 0, 0, 0.85, 0.85)],        # § approx
    0x00B6: [(cmap[ord("P")], 0, 0, 0.9, 0.9)],          # ¶ approx
    0x2020: [(cmap[0x2B], 0, 0, 0.9, 1.1)],              # † approx
    0x2021: [(cmap[0x2B], 0, 0, 0.9, 1.1)],              # ‡ approx
    0x2030: [(cmap[0x25], 0, 0, 1, 1)],                  # ‰ approx
    0x2039: [(cmap[0x3C], 0, 0, 0.8, 0.8)],
    0x203A: [(cmap[0x3E], 0, 0, 0.8, 0.8)],
    0x00A2: [(cmap[ord("c")], 0, 0, 1, 1)],              # ¢ approx
    0x00A4: [(cmap[ord("o")], 0, 0, 0.7, 0.7)],          # ¤ approx
    0x00A6: [(cmap[0x7C], 0, 0, 1, 1)],
    0x00A8: [("dieresis", 0, 900, 1, 1)],
    0x00AA: [(cmap[ord("a")], 0, 500, 0.7, 0.7)],
    0x00BA: [(cmap[ord("o")], 0, 500, 0.7, 0.7)],
    0x00AC: [(hyphen, 0, 300, 1.4, 1)],
    0x00AD: [(hyphen, 0, 0, 1, 1)],
    0x00AF: [("macron", 0, 900, 1, 1)],
    0x00B2: [(cmap[ord("2")], 0, 700, 0.65, 0.65)],
    0x00B3: [(cmap[ord("3")], 0, 700, 0.65, 0.65)],
    0x00B4: [("acute", 0, 900, 1, 1)],
    0x00B5: [(cmap[ord("u")], 0, 0, 1, 1)],
    0x00B7: [(period, 0, 420, 1, 1)],
    0x00B8: [("cedilla", 0, 330, 1, 1)],
    0x00B9: [(cmap[ord("1")], 0, 700, 0.65, 0.65)],
    0x00BC: [(cmap[ord("1")], 0, 0, 0.7, 0.7)],
    0x00BD: [(cmap[ord("1")], 0, 0, 0.7, 0.7)],
    0x00BE: [(cmap[ord("3")], 0, 0, 0.7, 0.7)],
}
for cp, parts in PUNCT.items():
    if cp in cmap:
        continue
    adv = round(max(hmtx[p[0]][0] * abs(p[3]) + p[1] for p in parts) + 160)
    add_composite(f"uni{cp:04X}", parts, adv)
    cmap[cp] = f"uni{cp:04X}"; added.append(cp)

# write cmap back into all unicode subtables
for table in font["cmap"].tables:
    if table.isUnicode():
        if table.format == 12:
            table.cmap.update(cmap)
        else:
            table.cmap.update({cp: gn for cp, gn in cmap.items()
                               if cp <= 0xFFFF})
font.setGlyphOrder(font.getGlyphOrder() +
                   [n for n in glyf.keys()
                    if n not in font.getGlyphOrder()])
font.save(TTF)
font.flavor = "woff2"
font.save(os.path.join(BASE, "BakseiPro-Regular.woff2"))
print("added", len(added), "glyphs; cmap now", len(cmap))
for name, rng in [("Latin-1", range(0xA0, 0x100)),
                  ("Latin Ext-A", range(0x100, 0x180))]:
    print(name, sum(1 for cp in rng if cp in cmap), "/", len(list(rng)))
