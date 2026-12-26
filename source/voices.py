"""The voices of a letter as they go into the font, and whole sounds drawn as small hints."""

import ease
import ipa
import letters
from font import glyph, placed
from font_tools import extent

OVERLAP = 0x40
WIDE, TALL, TAIL, TRACK, CLOSE = 0.47, 0.575, 0.62, 6, 0.72
WIDE, TALL = WIDE * ipa.BIGGER, TALL * ipa.BIGGER


def voiced(name, voice):
    """A letter in one voice, and the way back to its plain form."""
    drawn, dx, _ = placed(name, voice)
    plain, home, _ = placed(name, letters.PLAIN)
    return ease.together(drawn, dx, plain, home)


def hint(text):
    """A sound drawn as one unit, its letters fitted closely together."""
    parts, x = [], 0
    for c in ipa.written(text) if ipa.MODE else text:
        drawn, (left, right) = (ipa.drawing(c) if ipa.MODE else letters.LETTERS[c][1])(letters.HINT)
        a, _, b, _ = extent(drawn)
        x += left * WIDE * CLOSE + TRACK if parts else 0
        parts += [[tuple((px * WIDE + x - a * WIDE, py * TALL * (TAIL if py < 0 and not (ipa.MODE and c in ipa.HANGING) else 1)) for px, py in seg) for seg in ring] for ring in drawn]
        x += (b - a) * WIDE + right * WIDE * CLOSE + TRACK
    made = glyph(parts)
    made.recalcBounds(None)
    made.coordinates.translate((-made.xMin, 0))
    if ipa.MODE and made.numberOfContours > 1:
        made.flags[0] |= OVERLAP
    width = made.xMax - made.xMin
    made.recalcBounds(None)
    return made, round(width)
