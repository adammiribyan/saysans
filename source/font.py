"""Build an ordinary font from one voice of the drawings, with no pronunciation in it.

`uv run source/font.py FOLDER` saves all four voices to a folder that exists.
"""

import sys

import kern
import letters
import signs
from font_tools import extent, trace
from fontTools.feaLib.builder import addOpenTypeFeaturesFromString
from fontTools.fontBuilder import FontBuilder
from fontTools.pens.cu2quPen import Cu2QuPen
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import newTable
from fontTools.ttLib.tables.ttProgram import Program

WORD = 252
OWNER = "Copyright 2026 Adam Miribyan"
LICENCE = "This Font Software is licensed under the SIL Open Font License, Version 1.1. This license is available with a FAQ at: https://openfontlicense.org"
FIGURES = "zero one two three four five six seven eight nine".split()
DRAWN = letters.LETTERS | signs.every()
BASES = signs.bases()
ALL = DRAWN | {n: (None, f) for n, (_, f) in signs.ALTERNATES.items()}


def placed(name, voice):
    """A drawing with its left shift and width. Every voice takes the width of the plain one and sits centred in it."""
    make = ALL[name][1]
    if name in BASES:
        _, dx, advance = placed(BASES[name], voice)
        return make(voice)[0], dx, advance
    plain, (left, right) = make(letters.PLAIN)
    snug = 4 * (len(name) == 1 and name.islower())
    left, right = (n - snug + 5 * (len(name) == 1 and name.isupper() or name in FIGURES) for n in (left, right))
    x0, _, x1, _ = extent(plain)
    start = 0 if name in letters.ANCHORED else x0
    advance = round(x1 - start + left + right)
    if voice is letters.PLAIN:
        return plain, left - start, advance
    drawn = make(voice)[0]
    a, _, b, _ = extent(drawn)
    return drawn, left - start + (x0 + x1) / 2 - (a + b) / 2, advance


def glyph(contours, dx=0, **how):
    pen = TTGlyphPen(None)
    trace(contours, Cu2QuPen(pen, 0.6, reverse_direction=True), dx, **how)
    return pen.glyph()


def smooth(font):
    """Ask screens to smooth the letters at every size."""
    font["gasp"], font["prep"] = newTable("gasp"), newTable("prep")
    font["gasp"].version, font["gasp"].gaspRange = 1, {0xFFFF: 15}
    font["prep"].program = Program()
    font["prep"].program.fromBytecode([0xB8, 0x01, 0xFF, 0x85, 0xB0, 0x04, 0x8D])


def build(path, voice=letters.PLAIN, family="Say Letters"):
    order = [".notdef", "space", "uni00AD", "uni000A", "uni02BB", *ALL]
    glyphs, metrics = {n: TTGlyphPen(None).glyph() for n in order[:5]}, {".notdef": (560, 70), "space": (WORD, 0), "uni00AD": (0, 0), "uni000A": (WORD, 0), "uni02BB": (0, 0)}
    glyphs[".notdef"] = glyph(signs.empty_box(letters.PLAIN))
    for n in ALL:
        drawn, dx, advance = placed(n, voice)
        glyphs[n] = glyph(drawn, dx)
        metrics[n] = advance, round(extent(drawn)[0] + dx)
    glyphs["uni02BB"], metrics["uni02BB"] = glyphs["quoteleft"], metrics["quoteleft"]
    fb = FontBuilder(1000, isTTF=True)
    fb.setupGlyphOrder(order)
    fb.setupCharacterMap({32: "space"} | {ord(c): n for n, (c, _) in DRAWN.items()} | {9: "uni000A", 10: "uni000A", 13: "uni000A", 0xA0: "space", 0xAD: "uni00AD", 0x2010: "hyphen", 0x2011: "hyphen", 0x2BC: "quoteright", 0x2BB: "uni02BB"})
    fb.setupGlyf(glyphs)
    fb.setupHorizontalMetrics(metrics)
    fb.setupHorizontalHeader(ascent=950, descent=-260)
    fb.setupNameTable({"copyright": OWNER, "familyName": family, "styleName": "Regular", "licenseDescription": LICENCE, "licenseInfoURL": "https://openfontlicense.org"}, mac=False)
    fb.setupOS2(sTypoAscender=950, sTypoDescender=-260, usWinAscent=950, usWinDescent=260, sxHeight=voice.x, sCapHeight=voice.cap, version=4, fsSelection=0x40, fsType=0, ulCodePageRange1=0x20000093, ulUnicodeRange1=0x2F, achVendID="NONE", usDefaultChar=0, usBreakChar=32, usMaxContext=8)
    fb.setupPost(underlinePosition=-110, underlineThickness=round(voice.bar * 0.85))
    smooth(fb.font)
    addOpenTypeFeaturesFromString(fb.font, kern.rules(order))
    fb.save(path)


if __name__ == "__main__":
    for n in ("PLAIN", "STRESSED", "SILENT", "HINT"):
        build(f"{sys.argv[1]}/{n.lower()}.ttf", getattr(letters, n))
