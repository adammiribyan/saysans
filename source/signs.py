"""Accents, the letters of other European languages, and symbols, drawn with the same pen as the alphabet."""

import unicodedata

import letters as A
from font_tools import extent
from letters import comma_shape, dot, hole, oval, solid
from shape import IN, OUT, L, S, X, swing, wound


def shift(contours, dx=0, dy=0, sx=1, sy=1):
    return [[tuple((x * sx + dx, y * sy + dy) for x, y in seg) for seg in ring] for ring in contours]


def turned(contours, w, h):
    """The same shape turned upside down inside a box."""
    return [[tuple((w - x, h - y) for x, y in seg) for seg in ring] for ring in contours]


def bar(x0, y0, x1, y1):
    return solid(L(x0, y0), L(x1, y0), L(x1, y1), L(x0, y1))


def slash(x0, y0, x1, y1, t):
    """A stroke from low left to high right, thickness t measured level."""
    return solid(L(x0, y0), L(x0 + t, y0), L(x1 + t, y1), L(x1, y1))


def acute(p):
    k = p.g**0.6
    return [solid(L(-40 * k, 0), L(26 * k, 0), L(86 * k, 142), L(-8 * k, 142))]


def grave(p):
    return [wound([tuple((-x, y) for x, y in seg) for seg in r], True) for r in acute(p)]


def circumflex(p):
    t = 72 * p.g**0.7
    return [solid(L(-112, 0), L(-112 + t, 0), L(0, 66), L(112 - t, 0), L(112, 0), L(42, 136), L(-42, 136))]


def caron(p):
    return [wound([tuple((x, 136 - y) for x, y in seg) for seg in r], True) for r in circumflex(p)]


def dieresis(p):
    r = p.dot * 0.88
    return [dot(-88, r + 14, r), dot(88, r + 14, r)]


def dotaccent(p):
    return [dot(0, p.dot + 10, p.dot * 0.96)]


def macron(p):
    return [bar(-112, 34, 112, 34 + p.bar * 0.92)]


def tilde(p):
    h = 58 * p.g**0.6
    return [solid(OUT(-122, 14, 82), S(-56, 52 + h, 0), S(52, 10 + h, 0), IN(66, 108, 82), L(122, 108), OUT(122, 108, 262), S(56, 10, 180), S(-52, 52, 180), IN(-66, 14, 262))]


def breve(p):
    h = 58 * p.g**0.6
    return [solid(L(-112, 128), L(-52, 128), OUT(-52, 128, 285), S(0, h, 0), IN(52, 128, 75), L(112, 128), OUT(112, 128, 262), S(0, 0, 180), IN(-112, 128, 98))]


def ringed(p):
    return oval(-84, 84, 0, 164, 50 * p.g**0.7, 46 * p.g**0.7)


def hungarian(p):
    return shift(acute(p), -74) + shift(acute(p), 74)


def cedilla(p):
    return [solid(L(-24, 12), L(34, 12), L(18, -44), OUT(18, -44, 4), S(88, -114, 270), S(2, -190, 180), IN(-78, -177, 161), L(-70, -126), OUT(-70, -126, 343), S(-6, -137, 0), S(24, -112, 90), S(-10, -88, 180), IN(-46, -92, 188))]


def ogonek(p):
    return [solid(OUT(14, 8, 222), S(-58, -102, 270), S(18, -186, 0), IN(74, -174, 20), L(65, -120), OUT(65, -120, 199), S(32, -128, 180), S(6, -94, 90), IN(80, 8, 42))]


def comma_below(p):
    return shift([comma_shape(p, 0)], -78, -62, 0.92, 0.72)


MARKS = {"\u0301": acute, "\u0300": grave, "\u0302": circumflex, "\u030c": caron, "\u0308": dieresis, "\u0307": dotaccent, "\u0304": macron, "\u0303": tilde, "\u0306": breve, "\u030a": ringed, "\u030b": hungarian, "\u0327": cedilla, "\u0328": ogonek, "\u0326": comma_below}
LOWERED = "\u0327\u0328\u0326"


def dotless(p, name):
    contours, sides = A.NAMES[name](p)
    return contours[:1], sides


def accented(c):
    """A letter with its mark placed over or under the middle of its body."""
    base, mark = unicodedata.normalize("NFD", c)
    if mark == "\u0327" and base in "GgKkLlNnRrTt":
        mark = "\u0326"

    def make(p):
        body, sides = dotless(p, base) if base in "ij" else A.NAMES[base](p)
        x0, _, x1, y1 = extent(body)
        mid = (x0 + x1) / 2
        if base in "ij" and mark not in LOWERED:
            mid = p.stem / 2 - 6
        if mark == "\u030c" and base in "dltL":
            top = p.asc if base in "dlt" else p.cap
            return body + shift([comma_shape(p, top)], {"d": x1 + 34, "l": p.stem + 40, "t": p.stem + 150, "L": 250}[base], 0, 0.92, 1), (sides[0], 24 if base != "L" else sides[1])
        if mark == "\u0326" and base == "g":
            return body + shift(turned(comma_below(p), 0, 0), mid + 4, 584), sides
        if mark in LOWERED:
            at = {"\u0328": x1 - (74 if base in "aAuU" else 96 if base in "eE" else x1 - mid)}.get(mark, mid)
            return body + shift(MARKS[mark](p), at, 0), sides
        if base == "h":
            return body + shift(MARKS[mark](p), p.stem / 2 + 40, p.asc + 34), sides
        high = p.cap + 46 if base.isupper() else p.asc + 34 if base == "l" else p.x + 78
        if base == "l":
            mid = p.stem / 2 + 14
        if mark == "\u030a" and base == "A":
            high -= 30
        return body + shift(MARKS[mark](p), mid, high), sides

    return make


def ae(p):
    s, w, v, h, top, b = p.stem, 446, p.over, p.thin, p.x + p.over, p.bar
    q, cut, low, r = w - s, 86 * p.g**0.8, h - v - 6, w - s / 2
    left = [solid(L(q, 92), L(r, 160), OUT(r, 338, 90, 0.63), S(228, top, 180, 0.62, 0.60), IN(52, 466, 180 + swing(228, top, 52, 466)), OUT(60, 466 - cut, swing(222, top - h, 60, 466 - cut)), S(222, top - h, 0, 0.60, 0.62), IN(q, 334, 270, 0.62),
                  L(q, 311), OUT(q - 70, 306, 185, 0.66), S(0, 150, 270, 0.68, 0.60), S(170, -v, 0, 0.60), IN(q, 92, swing(170, -v, q, 92, 0.93))),
            hole(L(q, 311 - b * 0.97), OUT(q - 60, 306 - b * 0.97, 185, 0.68), S(p.side - 1, (306 - b + low) / 2 + 2, 270, 0.70, 0.62), S(p.side + 101, low, 0, 0.60), IN(q, 176, 80))]
    return left + shift(A.e(p)[0], q - 2), (46, 46)


def oe(p):
    return A.o(p)[0] + shift(A.e(p)[0], 512 - p.side), (50, 46)


def AE(p):
    s, y, b, t = p.cs, p.cap, p.cbar, p.cs * 1.04
    x, m = 360, p.cap * 0.514
    lo, hi = 176, 176 + b * 0.92
    e = solid(L(x, 0), L(x + 400, 0), L(x + 400, b), L(x + s, b), L(x + s, m - b / 2), L(x + 366, m - b / 2), L(x + 366, m + b / 2), L(x + s, m + b / 2), L(x + s, y - b), L(x + 392, y - b), L(x + 392, y), L(x - 60, y), L(-20, 0), L(t - 20, 0), L(t - 20 + lo * (x - 60 + 20) / y, lo), L(x, lo))
    return [e, hole(L(t - 20 + hi * (x - 40) / y, hi), L(x, hi), L(x, y - b), L(x - 60 + t - b * 0.55, y - b))], (14, 52)


def OE(p):
    s, y, b = p.cs, p.cap, p.cbar
    x, m = 330, y * 0.514
    e = solid(L(x, 0), L(x + 408, 0), L(x + 408, b), L(x + s, b), L(x + s, m - b / 2), L(x + 372, m - b / 2), L(x + 372, m + b / 2), L(x + s, m + b / 2), L(x + s, y - b), L(x + 400, y - b), L(x + 400, y), L(x, y))
    return [solid(L(x + 10, 0), L(x + 10, y), OUT(x, y, 180), S(0, y / 2, 270), IN(x, 0, 0)), hole(L(x, b), L(x, y - b), OUT(x - 6, y - b, 180), S(p.cside, y / 2, 270), IN(x - 6, b, 0)), e], (57, 52)


def o_slash(p):
    body, sides = A.o(p)
    t = p.stem * 0.92
    return body + [slash(6, -44, 506 - t, p.x + 44, t)], sides


def O_slash(p):
    body, sides = A.O(p)
    t = p.cs * 0.92
    return body + [slash(34, -48, 612 - t, p.cap + 48, t)], sides


def crossed(name, x0, x1, y, tilt=0):
    """A letter with a short bar through its stem."""
    def make(p):
        body, sides = A.NAMES[name](p)
        b = p.bar * 0.94
        a, c = x0(p), x1(p)
        x0_, _, x1_, _ = extent(body)
        return body + [solid(L(a, y), L(c, y + tilt), L(c, y + tilt + b), L(a, y + b))], (max(16, sides[0] - max(0, x0_ - a) * 0.8), max(16, sides[1] - max(0, c - x1_) * 0.8))
    return make


def eszett(p):
    s, v, h, T, r, w = p.stem, p.over, p.thin, p.asc + 8, p.side - 2, 466
    return [solid(L(0, 0), L(s, 0), OUT(s, 548, 90), S(222, T - h, 0), S(392 - r, 584, 270), IN(214, 424, 214), L(214, 374), OUT(214, 374, 338), S(w - r, 176, 270), S(262, h - v, 180), IN(178, 82, 158), L(170, 4), OUT(170, 4, 346), S(268, -v, 0), S(w, 184, 90), X(320, 418, 146, 48), S(392, 586, 90), S(222, T, 180), IN(0, 544, 270))], (82, 44)


def thorn(p):
    body, sides = A.p_(p)
    return body + [solid(L(0, 300), L(p.stem, 300), L(p.stem, p.asc), L(0, p.asc - p.slant))], sides


def Thorn(p):
    s, r, h, w, y = p.cs, p.cside, p.cthin, 462, p.cap
    lo, hi = 142, 566
    return [solid(L(0, 0), L(s, 0), L(s, lo), OUT(238, lo, 0), S(w, (lo + hi) / 2, 90), IN(238, hi, 180), L(s, hi), L(s, y), L(0, y)), hole(L(s, lo + h), OUT(232, lo + h, 0), S(w - r, (lo + hi) / 2, 90), IN(232, hi - h, 180), L(s, hi - h))], (92, 40)


def eth(p):
    w, r = 484, p.side
    body = oval(0, w, -p.over, 440, r, p.thin)
    return body + [solid(OUT(w, 214, 90), IN(150, p.asc, 142), L(104, p.asc - 66), OUT(104, p.asc - 66, 322), IN(w - r, 214, 270)), solid(L(140, 528), L(400, 634), L(400, 634 + p.bar * 0.86), L(140, 528 + p.bar * 0.86))], (50, 50)


def eng(p):
    s, w, low, h, top = p.stem, 442, p.desc, p.stem * 0.9, p.x + p.over
    v = p.thin
    return [solid(L(0, 0), L(s, 0), OUT(s, 316, 80), S(w * 0.57, top - v, 0, 0.58, 0.60), IN(w - s, 312, 270, 0.64), L(w - s, -46), OUT(w - s, -46, 270, 0.62), S(w - s - 92, low + h, 180), IN(w - s - 160, low + h + 11, 171), OUT(w - s - 169, low + 12, 351), S(w - s - 84, low, 0), IN(w, -56, 90, 0.62),
                  OUT(w, 326, 90, 0.63), S(w * 0.60, top, 180, 0.60), IN(s, 410, 180 + swing(w * 0.60, top, s, 410, 0.93)), L(s, p.x), L(0, p.x - p.slant))], (82, 77)


def Eng(p):
    body, sides = A.N(p)
    s, h = p.cs * 0.98, p.stem * 0.9
    return body + [solid(L(552 - s, 60), OUT(552 - s, -40, 270, 0.62), S(552 - s - 96, -196 + h, 180), IN(552 - s - 164, -185 + h, 171), OUT(552 - s - 173, -184, 351), S(552 - s - 88, -196, 0), IN(552, -50, 90, 0.62), L(552, 60))], sides


def ampersand(p):
    v, h, s, d = p.over, p.cthin * 0.94, p.cside * 0.9, (p.stem - 86) * 0.5 - 4
    top = p.cap + v
    return [solid(L(522 - d, 0), L(640 + d, 0), L(480 + d, 156), OUT(480 + d, 156, 56), IN(572, 356, 80), L(480, 356), OUT(480, 356, 260), IN(420, 220, 230), L(282, 356), OUT(282, 356, 32), S(446, 540, 90), S(250, top, 180), S(56, 538, 270), X(132, 384, 303, 206), S(0, 188, 270), S(236, -v, 0), IN(440, 78, 36)),
            hole(S(446 - s, 541, 90), S(250, top - h, 180), S(56 + s, 540, 270), X(222, 412, 306, 34)), hole(L(192, 334), OUT(192, 334, 209), S(s, 192, 270), S(244, h - v, 0), IN(386, 138, 38))], (48, 22)


def at(p):
    r, h = 70 * p.g**0.8, 66 * p.g**0.8
    small = shift(A.d(SimpleD(p))[0], 224, 138, 0.74, 0.70)
    return [solid(OUT(650, -66, 180 + swing(430, -132, 650, -66)), S(430, -132, 180), S(0, 274, 270 - 180), S(426, 690, 0), S(828, 330, 270), S(690, 128, 180), S(560, 236, 90), L(560, 236), IN(560, 236, 90), L(560 + r, 236), OUT(560 + r, 236, 270), S(696, 186, 0), S(828 - r, 330, 90), S(426, 690 - h, 180), S(r, 274, 270), S(432, h - 132, 0), IN(630, -10 , swing(432, h - 132, 630, -10)))] + small, (48, 48)


def SimpleD(p):
    q = A.pen(p.stem * 1.12, p.side * 1.1, p.thin * 1.16, p.bar)
    q.asc = q.x + 0
    return q


def number_sign(p):
    b, t = p.bar * 0.94, p.stem * 0.9
    return [slash(70, 0, 160, p.cap, t), slash(290, 0, 380, p.cap, t), bar(0, 190, 500, 190 + b), bar(26, 436, 526, 436 + b)], (36, 36)


def dollar(p):
    body, sides = A.S_(p)
    s = p.stem * 0.86
    x = 238 - s / 2
    return body + [bar(x, -92, x + s, 20), bar(x, p.cap - 20, x + s, p.cap + 92)], sides


def cent(p):
    body, sides = A.c(p)
    s = p.stem * 0.86
    return body + [bar(256 - s / 2, -96, 256 + s / 2, 20), bar(256 - s / 2, p.x - 20, 256 + s / 2, p.x + 96)], sides


def euro(p):
    body, sides = A.C(p)
    b = p.cbar * 0.8
    return shift(body, 40) + [bar(-6, 252, 400, 252 + b), bar(-6, 376, 424, 376 + b)], (26, 34)


def pound(p):
    h, top, b = p.cthin, p.cap + p.over, p.cbar
    t = 88 * p.g**0.8
    return [solid(L(0, 0), L(452, 0), L(452, b), L(152, b), OUT(152, b, 58), S(200, 230, 90), L(200, 230), IN(200, 230, 90), L(182, 470), OUT(182, 470, 90), S(300, top - h, 0), IN(420, 620 - t * 0.55, 330), L(434, 616 + 24), OUT(434, 640, 152), S(300, top, 180), S(88, 480, 270), IN(108, 240, 276), OUT(108, 240, 272), IN(0, b * 0.9, 218)), bar(16, 312, 356, 312 + b * 0.86)], (34, 36)


def yen(p):
    body, sides = A.Y(p)
    b = p.cbar * 0.8
    return body + [bar(72, 96, 480, 96 + b), bar(72, 218, 480, 218 + b)], sides


def percent(p):
    r, h = p.side * 0.82, p.thin * 0.86
    return oval(0, 300, 358, p.cap + p.over, r, h) + oval(424, 724, -p.over, 332, r, h) + [slash(172, 0, 472, p.cap, p.stem * 0.86)], (44, 44)


def asterisk(p):
    import math
    t, r, cx, cy = 34 * p.g**0.8, 170, 0, 540
    arms = []
    for k in range(5):
        a = math.radians(90 + 72 * k)
        ux, uy = math.cos(a), math.sin(a)
        put = lambda along, across: L(cx + ux * along - uy * across, cy + uy * along + ux * across)
        arms.append(solid(put(0, -t * 0.7), put(r, -t), put(r, t), put(0, t * 0.7)))
    return arms, (36, 36)


def plus(p):
    b, m = p.bar, 296
    return [bar(0, m - b / 2, 440, m + b / 2), bar(220 - b / 2, m - 220, 220 + b / 2, m + 220)], (62, 62)


def minus(p):
    return [bar(0, 296 - p.bar / 2, 440, 296 + p.bar / 2)], (62, 62)


def equal(p):
    b = p.bar
    return [bar(0, 208 - b / 2, 440, 208 + b / 2), bar(0, 384 - b / 2, 440, 384 + b / 2)], (62, 62)


def plus_minus(p):
    return shift(plus(p)[0], 0, 70) + [bar(0, 0, 440, p.bar)], (62, 62)


def empty_box(p):
    """Shown when a character is missing."""
    return [solid(L(70, 0), L(490, 0), L(490, p.cap), L(70, p.cap)), hole(L(70 + 50, 50), L(490 - 50, 50), L(490 - 50, p.cap - 50), L(70 + 50, p.cap - 50))]


def times(p):
    t = p.bar * 0.71
    pts = [(-t, 0), (0, -t), (170 + 0, 170 - t), (340, -t), (340 + t, 0), (170 + t, 170), (340 + t, 340), (340, 340 + t), (170, 170 + t), (0, 340 + t), (-t, 340), (170 - t, 170)]
    return shift([solid(*[L(x, y) for x, y in pts])], 0, 126), ((224 - p.bar * 1.42) / 2, (224 - p.bar * 1.42) / 2)


def divide(p):
    return minus(p)[0] + [dot(220, 122, p.dot * 0.92), dot(220, 470, p.dot * 0.92)], (62, 62)


def less(p):
    b = p.bar * 1.08
    return [solid(L(0, 296 - b * 0.5), L(424, 84), L(424, 84 + b * 1.12), L(110, 296), L(424, 508 - b * 1.12), L(424, 508), L(0, 296 + b * 0.5))], (70, 70)


def greater(p):
    c, (l, r) = less(p)
    return [wound([tuple((424 - x, y) for x, y in seg) for seg in ring], True) for ring in c], (r, l)


def with_bar(make):
    def both(p):
        c, sides = make(p)
        return shift(c, 0, 84) + [bar(0, 40, 424, 40 + p.bar)], sides
    return both


def approx(p):
    one = shift(tilde(p), 0, 0, 1.72, 1.35)
    return shift(one, 210, 150) + shift(one, 210, 330), (62, 62)


def tilde_sign(p):
    return shift(tilde(p), 210, 212, 1.72, 1.35), (62, 62)


def caret(p):
    t = p.bar * 1.3
    return [solid(L(0, 380), L(t, 380), L(190, 610), L(380 - t, 380), L(380, 380), L(226, p.cap), L(154, p.cap))], (50, 50)


def alone(mark, high):
    return lambda p: (shift(mark(p), 0, high(p)), (70, 70))


def underscore(p):
    return [bar(0, -130, 500, -130 + p.bar)], (0, 0)


def vertical(p):
    return [bar(0, -190, p.bar, p.asc + 40)], (104, 104)


def broken(p):
    return [bar(0, -190, p.bar, 210), bar(0, 340, p.bar, p.asc + 40)], (104, 104)


def solidus(p):
    t = p.stem * 0.92
    return [slash(0, -96, 300, p.asc + 24, t)], (18, 18)


def backslash(p):
    return [wound([tuple((-x, y) for x, y in seg) for seg in r], True) for r in solidus(p)[0]], (18, 18)


def fraction(p):
    return [slash(0, 0, 300, p.cap, p.stem * 0.84)], (-46, -46)


def bracket(p):
    b, s = p.bar * 0.9, p.stem * 0.92
    return [solid(L(0, -160), L(212, -160), L(212, -160 + b), L(s, -160 + b), L(s, p.asc + 24 - b), L(212, p.asc + 24 - b), L(212, p.asc + 24), L(0, p.asc + 24))], (88, 28)


def mirrored(make):
    def other(p):
        c, (l, r) = make(p)
        return [wound([tuple((-x, y) for x, y in seg) for seg in ring], True) for ring in c], (r, l)
    return other


def brace(p):
    b, s, t = p.bar * 0.94, p.stem * 0.92, p.asc + 24
    m, a = (t - 160) / 2, 96
    return [solid(L(262, -160), L(262, -160 + b), OUT(226, -160 + b, 180), S(a + s, -30, 90), L(a + s, 160), OUT(a + s, 160, 90), IN(60, m, 150), OUT(60, m, 30), IN(a + s, m + 132, 90), L(a + s, t - 130), OUT(a + s, t - 130, 90), IN(226, t - b, 0), L(262, t - b), L(262, t), OUT(218, t, 180), IN(a, t - 124, 270), L(a, m + 124), OUT(a, m + 124, 270), IN(0, m + b * 0.42, 180), L(0, m - b * 0.42), OUT(0, m - b * 0.42, 0), IN(a, m - 124, 270), L(a, -36), OUT(a, -36, 270), IN(218, -160, 0))], (30, 34)


def dash(w):
    return lambda p: ([bar(0, 253 - p.bar * 0.47, w, 253 + p.bar * 0.47)], (40, 40))


def ellipsis(p):
    return [dot(x, 47, p.dot + 2) for x in (0, 232, 464)], (66, 66)


def bullet(p):
    return [dot(0, 300, 96)], (70, 70)


def middle(p):
    return [dot(0, 272, p.dot + 2)], (66, 66)


def degree(p):
    return shift(oval(-118, 118, 0, 236, 62 * p.g**0.7, 58 * p.g**0.7), 0, p.cap - 226), (44, 44)


def guillemet(n, right=False):
    def make(p):
        t = p.stem * 1.0
        one = solid(L(0, 252), L(146, 60), L(146 + t, 60), L(t, 252), L(146 + t, 444), L(146, 444))
        c = [r for k in range(n) for r in shift([one], k * 190)]
        if right:
            c = [wound([tuple((-x, y) for x, y in seg) for seg in r], True) for r in c]
        return c, (48, 48)
    return make


def low_quote(n):
    return lambda p: ([r for k in range(n) for r in shift([comma_shape(p, 104)], 174 * k)], (46, 46))


def over_turn(make, h):
    def flipped(p):
        c, (l, r) = make(p)
        return turned(c, 0, h(p)), (r, l)
    return flipped


def dagger(p):
    s, b = p.stem * 0.94, p.bar
    return [solid(L(172 - s * 0.36, -140), L(172 + s * 0.36, -140), L(172 + s / 2, p.cap), L(172 - s / 2, p.cap)), bar(0, 462, 344, 462 + b)], (40, 40)


def double_dagger(p):
    s, b = p.stem * 0.94, p.bar
    return [bar(172 - s / 2, -140, 172 + s / 2, p.cap), bar(0, 474, 344, 474 + b), bar(0, 20, 344, 20 + b)], (40, 40)


def section(p):
    one = [A.snake(356, 470, 0, p.thin * 0.8, p.side * 0.76, 66 * p.g**0.8, 0, p.stem * 0.76, 10)]
    return shift(one, 0, 246) + shift(one, 0, -116), (52, 52)


def pilcrow(p):
    s = p.stem * 0.72
    return [solid(L(214, 356), OUT(214, 356, 180), S(20, 523, 90), IN(214, p.cap, 0), L(480, p.cap), L(480, -110), L(480 - s, -110), L(480 - s, p.cap - p.bar), L(214 + s, p.cap - p.bar), L(214 + s, -110), L(214, -110))], (40, 72)


def circled(name, scale, up):
    def make(p):
        r, h = 50 * p.g**0.8, 48 * p.g**0.8
        body, _ = A.NAMES[name](A.pen(p.stem * 1.12, p.side * 1.12, p.thin * 1.12, p.bar * 1.12))
        x0, _, x1, _ = extent(body)
        return oval(0, 720, -14, 704, r, h) + shift(body, 360 - (x0 + x1) / 2 * scale, 345 - p.cap * scale / 2 + up, scale, scale), (50, 50)
    return make


def trade(p):
    q = A.pen(118 * p.g, 118 * p.g, 100 * p.g, 100 * p.g)
    return shift(A.T(q)[0], 0, p.cap - 690 * 0.46, 0.46, 0.46) + shift(A.M(q)[0], 268, p.cap - 690 * 0.46, 0.46, 0.46), (36, 40)


def raised(name, up=None, scale=0.6):
    """Small figures and letters, drawn with a sturdier pen and then scaled down."""
    def make(p):
        c, (l, r) = A.LETTERS[name][1](A.pen(120 * p.g, 120 * p.g, 102 * p.g, 98 * p.g))
        lift = p.cap + 10 - p.cap * scale if up is None else up
        return shift(c, 0, lift, scale * 0.95, scale), (l * scale * 0.9, r * scale * 0.9)
    return make


def beside(first, second):
    def make(p):
        one, (l, _) = raised(first)(p)
        two, (_, r) = raised(second, up=0)(p)
        x0, _, x1, _ = extent(one)
        y0, _, y1, _ = extent(two)
        t = p.stem * 0.84
        two = shift(two, x1 - y0 + 206)
        return one + [slash(x1 - 62, 0, x1 + 238 - t * 0.3, p.cap, t)] + two, (l, r)
    return make


def ordinal(name):
    def make(p):
        c, sides = raised(name, up=0, scale=0.62)(p)
        return shift(c, 0, p.cap - p.x * 0.62) + [bar(6, p.cap - p.x * 0.62 - 118, 290, p.cap - p.x * 0.62 - 118 + p.bar * 0.8)], (30, 30)
    return make


def slashed_zero(p):
    body, sides = A.zero(p)
    t = p.stem * 0.8
    return body + [slash(118, 176, 356 - t, p.cap - 176, t)], sides


def based_one(p):
    body, _ = A.one(p)
    return body + [bar(20, 0, 422, p.cbar)], (48, 48)


stem_bar = lambda name, y: crossed(name, lambda p: -54, lambda p: 232, y)
OTHER = {
    "æ": ae, "œ": oe, "Æ": AE, "Œ": OE, "ø": o_slash, "Ø": O_slash, "ß": eszett, "þ": thorn, "Þ": Thorn, "ð": eth, "ŋ": eng, "Ŋ": Eng, "ı": lambda p: dotless(p, "i"),
    "đ": crossed("d", lambda p: 236, lambda p: 470 + 46, 582), "Đ": stem_bar("D", 308), "Ð": stem_bar("D", 308), "ħ": crossed("h", lambda p: -46, lambda p: 250, 582), "Ħ": crossed("H", lambda p: -40, lambda p: 580, 500),
    "ł": crossed("l", lambda p: -70, lambda p: p.stem + 70, 316, 112), "Ł": crossed("L", lambda p: -62, lambda p: 268, 250, 136), "ŧ": crossed("t", lambda p: 0, lambda p: 296, 262), "Ŧ": crossed("T", lambda p: 96, lambda p: 424, 300),
    "&": ampersand, "@": at, "#": number_sign, "$": dollar, "¢": cent, "€": euro, "£": pound, "¥": yen, "%": percent, "*": asterisk, "+": plus, "−": minus, "=": equal, "±": plus_minus, "×": times, "÷": divide,
    "<": less, ">": greater, "≤": with_bar(less), "≥": with_bar(greater), "≈": approx, "~": tilde_sign, "^": caret, "`": alone(grave, lambda p: p.x + 78), "´": alone(acute, lambda p: p.x + 78), "¨": alone(dieresis, lambda p: p.x + 78), "¯": alone(macron, lambda p: p.x + 78), "¸": alone(cedilla, lambda p: 0),
    "_": underscore, "|": vertical, "¦": broken, "/": solidus, "\\": backslash, "⁄": fraction, "[": bracket, "]": mirrored(bracket), "{": brace, "}": mirrored(brace), "–": dash(500), "—": dash(920), "…": ellipsis, "•": bullet, "·": middle, "°": degree,
    "«": guillemet(2), "»": guillemet(2, True), "‹": guillemet(1), "›": guillemet(1, True), "‚": low_quote(1), "„": low_quote(2), "¡": over_turn(A.bang, lambda p: p.x), "¿": over_turn(A.query, lambda p: p.x), "†": dagger, "‡": double_dagger, "§": section, "¶": pilcrow,
    "©": circled("C", 0.54, 0), "®": circled("R", 0.54, 0), "™": trade, "¹": raised("one"), "²": raised("two"), "³": raised("three"), "½": beside("one", "two"), "¼": beside("one", "four"), "¾": beside("three", "four"), "ª": ordinal("a"), "º": ordinal("o"),
}
WANTED = "".join(chr(n) for n in (*range(0xC0, 0x180), *range(0x1E80, 0x1E86), 0x1EF2, 0x1EF3, *range(0x218, 0x21C)))


def bases():
    """Accented letters that take the width of the letter they are built on."""
    from fontTools.agl import UV2AGL
    name = lambda c: UV2AGL.get(ord(c), f"uni{ord(c):04X}")
    return {name(c): "i" if d[0] == "i" else d[0] for c in WANTED for d in [unicodedata.normalize("NFD", c)] if len(d) == 2 and c not in OTHER and c not in "ďťľĽ"}


def every():
    """Glyph name to character and drawing."""
    from fontTools.agl import UV2AGL
    name = lambda c: UV2AGL.get(ord(c), f"uni{ord(c):04X}")
    out = {}
    for c in WANTED:
        parts = unicodedata.normalize("NFD", c)
        if c not in OTHER and len(parts) == 2 and parts[1] in MARKS:
            out[name(c)] = c, accented(c)
    return out | {name(c): (c, f) for c, f in OTHER.items()}


ALTERNATES = {"zero.slash": ("zero", slashed_zero), "one.base": ("one", based_one)}
