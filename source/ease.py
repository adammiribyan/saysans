"""One slider inside the font, HELP, from full help at 100 to plain text at 0.

Hints leave one kind at a time, the most common first, because a reader meets those most often. Then silent letters fill out and
stressed letters settle back. The IPA font marks a word in full or not at all, so there everything leaves together at 50. This works because every voice is the same drawing, so one can turn into another point by point.
"""

import ipa
import uk
from fontTools.cu2qu import curves_to_quadratic
from fontTools.fontBuilder import FontBuilder
from fontTools.otlLib.builder import buildStatTable
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib.tables import otTables as ot
from fontTools.ttLib.tables.TupleVariation import TupleVariation
from fontTools.varLib import featureVars

COMMON = "z ee eye oh ay oo s e aw ah uu j uh sh t yoo ur ch wuh y f i zh yuu gz a yuh juh v k th ow oy".split() + ["o", "air"] * uk.MODE
SWITCH = 50, 49
FIRST, STEP, OFF = 97, 2, 49.99 if ipa.MODE else 3
LETTERS = SWITCH if ipa.MODE else (28, 6)


def together(one, dx, other, dx2):
    """Two voices of a letter as one quadratic outline, and how far each point travels between them."""
    pens, paths = TTGlyphPen(None), []
    if [[len(s) for s in r] for r in one] != [[len(s) for s in r] for r in other]:
        raise ValueError("the voices are not the same drawing")
    for a, b in zip(one, other):
        points = [((a[0][0], b[0][0]), True)]
        for s, t in zip(a, b):
            if len(s) == 2:
                points.append(((s[1], t[1]), True))
                continue
            p, q = curves_to_quadratic([s, t], [0.6, 0.6])
            points += [((x, y), n == len(p) - 2) for n, (x, y) in enumerate(zip(p[1:], q[1:]))]
        whole = lambda x, d: (round(x[0] + d), round(x[1]))
        points = [((whole(x, dx), whole(y, dx2)), on) for (x, y), on in points]
        kept = [p for n, p in enumerate(points) if not (n and p[1] and points[n - 1][1] and p[0] == points[n - 1][0])]
        if kept[0][0] == kept[-1][0] and kept[-1][1]:
            kept.pop()
        paths.append(list(reversed(kept)))
    moves = []
    for path in paths:
        start = next(n for n, (_, on) in enumerate(path) if on)
        path = path[start:] + path[:start]
        pens.moveTo(path[0][0][0])
        off = []
        for (x, _), on in path[1:]:
            if on:
                pens.qCurveTo(*off, x) if off else pens.lineTo(x)
                off = []
            else:
                off.append(x)
        if off:
            pens.qCurveTo(*off, path[0][0][0])
        pens.closePath()
        moves += [(y[0] - x[0], y[1] - x[1]) for (x, y), _ in path]
    made = pens.glyph(dropImpliedOnCurves=False)
    if len(made.coordinates) != len(moves):
        raise ValueError("points were lost")
    return made, moves


def journey(moves, start, end):
    """Points at rest above `start`, fully moved at `end` and below."""
    low, high = (end - 100) / 100, (start - 100) / 100
    moves = [*moves, (0, 0), (0, 0), (0, 0), (0, 0)]
    out = [TupleVariation({"HELP": (-1.0, low, high)}, list(moves))]
    return out + ([TupleVariation({"HELP": (-1.0, -1.0, low)}, list(moves))] if low > -1 else [])


def leave(label):
    """When this hint starts to go and when it is gone. At every whole number a hint is either all there or not there."""
    if ipa.MODE:
        return SWITCH
    label = "ur" if label == "er" else label
    start = FIRST - STEP * (COMMON.index(label) if label in COMMON else len(COMMON))
    return start, start - 1


def add(font, letters, hints):
    """Put the slider in. `letters` holds each changed letter's points, `hints` each hint glyph's label."""
    glyf, variations = font["glyf"], {}
    for g, moves in letters.items():
        variations[g] = journey(moves, *LETTERS)
    for g, label in hints.items():
        c = glyf[g].coordinates
        mid = (glyf[g].xMin + glyf[g].xMax) / 2
        variations[g] = journey([(round(mid - x), -y) for x, y in c], *leave(label))
    fb = FontBuilder(font=font)
    fb.setupFvar([("HELP", 0, 100, 100, "Help")], [dict(location={"HELP": 100}, stylename="Regular")] + [dict(location={"HELP": 0}, stylename="Plain")] * (not uk.MODE))
    fb.setupGvar({g: variations.get(g, []) for g in font.getGlyphOrder()})
    buildStatTable(font, [dict(tag="HELP", name="Help", values=[dict(value=100, name="Regular", flags=2), dict(value=0, name="Plain")])], elidedFallbackName="Regular")
    table = font["GSUB"].table
    swaps = []
    for n, r in enumerate(table.FeatureList.FeatureRecord):
        if r.FeatureTag in ("zero", "cv01"):
            continue
        s = ot.FeatureTableSubstitutionRecord()
        s.FeatureIndex, s.Feature = n, ot.Feature()
        s.Feature.FeatureParams, s.Feature.LookupListIndex, s.Feature.LookupCount = r.Feature.FeatureParams, [], 0
        swaps.append(s)
    when = featureVars.buildConditionTable(0, -1.0, (OFF - 100) / 100)
    table.Version = 0x00010001
    table.FeatureVariations = featureVars.buildFeatureVariations([featureVars.buildFeatureVariationRecord([when], swaps)])
    font["name"].removeNames(platformID=1)
