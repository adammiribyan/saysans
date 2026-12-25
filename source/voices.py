"""The voices of a letter as they go into the font, and whole sounds drawn as small hints."""

import ease
import letters
from font import glyph, placed
from font_tools import extent

WIDE, TALL, TAIL, TRACK, CLOSE = 0.47, 0.575, 0.62, 6, 0.72


def voiced(name, voice):
    """A letter in one voice, and the way back to its plain form."""
    drawn, dx, _ = placed(name, voice)
    plain, home, _ = placed(name, letters.PLAIN)
    return ease.together(drawn, dx, plain, home)


def hint(text):
    """A sound drawn as one unit, its letters fitted closely together."""
    parts, x = [], 0
    for c in text:
        drawn, (left, right) = letters.LETTERS[c][1](letters.HINT)
        a, _, b, _ = extent(drawn)
        x += left * WIDE * CLOSE + TRACK if parts else 0
        parts += [[tuple((px * WIDE + x - a * WIDE, py * TALL * (TAIL if py < 0 else 1)) for px, py in seg) for seg in ring] for ring in drawn]
        x += (b - a) * WIDE + right * WIDE * CLOSE + TRACK
    made = glyph(parts)
    made.recalcBounds(None)
    made.coordinates.translate((-made.xMin, 0))
    width = made.xMax - made.xMin
    made.recalcBounds(None)
    return made, round(width)
