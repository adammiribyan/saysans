"""Say Sans letters, drawn from scratch. One skeleton, four voices: each function draws its letter plain, stressed, silent
or as a hint, depending on the pen it is given. Distances are in thousandths of an em.

The system: stems start and end flat, and a curve ends in a near-upright cut that keeps
the letter open. Arches leave the stem low and lean right. Rounds are a little squarer than an ellipse.
"""

from types import SimpleNamespace

from shape import IN, INNER, OUT, L, S, X, ring, swing, wound


def pen(stem, side, thin, bar, **more):
    """Stroke widths for one voice; capitals run slightly heavier than lowercase."""
    grow = stem / 86
    base = dict(x=510, cap=690, asc=736, desc=-222, over=11, slant=0, stem=stem, side=side, thin=thin, bar=bar, cs=stem + 2 * grow, cside=side + 3 * grow, cthin=thin + 5 * grow, cbar=bar + 9 * grow, dot=56 * grow**0.55, g=grow)
    return SimpleNamespace(**base | more)


PLAIN = pen(86, 89, 75, 69)
STRESSED = pen(128, 131, 92, 82)
SILENT = pen(78, 81, 68, 63)
HINT = pen(116, 118, 84, 78, asc=700, desc=-150, slant=0)


def solid(*nodes):
    return wound(ring(*nodes), True)


def hole(*nodes):
    return wound(ring(*nodes, k=INNER), False)


def meet(a, b, c, d):
    """Where the line through a and b crosses the line through c and d."""
    (x1, y1), (x2, y2), (x3, y3), (x4, y4) = a, b, c, d
    den = (x1 - x2) * (y3 - y4) - (y1 - y2) * (x3 - x4)
    m, n = x1 * y2 - y1 * x2, x3 * y4 - y3 * x4
    return (m * (x3 - x4) - (x1 - x2) * n) / den, (m * (y3 - y4) - (y1 - y2) * n) / den


def oval(x0, x1, y0, y1, r, h):
    """A ring of thickness r at the sides and h above and below."""
    mx, my = (x0 + x1) / 2, (y0 + y1) / 2
    return [solid(S(x1, my, 90), S(mx, y1, 180), S(x0, my, 270), S(mx, y0, 0)), hole(S(x1 - r, my, 90), S(mx, y1 - h, 180), S(x0 + r, my, 270), S(mx, y0 + h, 0))]


def dot(cx, cy, r):
    return solid(S(cx + r, cy, 90, 0.57), S(cx, cy + r, 180, 0.57), S(cx - r, cy, 270, 0.57), S(cx, cy - r, 0, 0.57))


def a(p):
    s, w, v, h, top, b = p.stem, 446, p.over, p.thin, p.x + p.over, p.bar
    q, cut = w - s, 86 * p.g**0.8
    low = h - v - 6
    return [solid(L(q, 0), L(w, 0), OUT(w, 338, 90, 0.63), S(228, top, 180, 0.62, 0.60), IN(52, 466, 180 + swing(228, top, 52, 466)), OUT(60, 466 - cut, swing(222, top - h, 60, 466 - cut)), S(222, top - h, 0, 0.60, 0.62), IN(q, 334, 270, 0.62),
                  L(q, 311), OUT(q - 70, 306, 185, 0.66), S(0, 150, 270, 0.68, 0.60), S(170, -v, 0, 0.60), IN(q, 92, swing(170, -v, q, 92, 0.93))),
            hole(L(q, 311 - b * 0.97), OUT(q - 60, 306 - b * 0.97, 185, 0.68), S(p.side - 1, (306 - b + low) / 2 + 2, 270, 0.70, 0.62), S(p.side + 101 - (s - 86) * 0.35, low, 0, 0.60), IN(q, 176, 80))], (46, 76)


def bowl(p, w, left, top, base):
    """Counter of b, d, p, q and g, before mirroring: straight side on the left."""
    s, h, d = p.stem, p.thin, (p.stem - 86) * 0.35
    m = (top + base) / 2
    return hole(OUT(s, base + 169 + d * 0.4, 284), S(248 + d, base + h, 0), S(w - p.side, m + 2, 90), S(251 + d, top - h, 180), IN(s, top - 177 - d * 0.4, 258))


def b(p):
    s, w, v, top = p.stem, 470, p.over, p.x + p.over
    return [solid(L(0, 0), L(s - 6, 0), OUT(s, 80, 360 - swing(266, -v, s, 80, 0.93)), S(266, -v, 0), S(w, 260, 90), S(270, top, 180), IN(s, 420, 180 + swing(270, top, s, 420, 0.93)), L(s, p.asc), L(0, p.asc - p.slant)), bowl(p, w, 0, top, -v)], (82, 50)


def c(p):
    s, w, v, h, top, m, t = p.side, 414, p.over, p.thin, p.x + p.over, p.x / 2, 85 * p.g**0.8
    lo, hi = 58 + t, 452 - t
    return [solid(IN(w, 58, swing(258, -v, w, 58)), OUT(w - 9, lo, 180 + swing(266, h - v, w - 9, lo)), S(266, h - v, 180), S(s, m, 90), S(266, top - h, 0), IN(w - 9, hi, 360 - swing(266, top - h, w - 9, hi)),
                  OUT(w, 452, 180 - swing(258, top, w, 452)), S(258, top, 180), S(0, m, 270), S(258, -v, 0))], (50, 30)


def d(p):
    s, w, v, top = p.stem, 470, p.over, p.x + p.over
    q = w - s
    return [solid(L(w, 0), L(w, p.asc), L(q, p.asc - p.slant), OUT(q, 430, 180 - swing(206, top, q, 430, 0.93)), S(206, top, 180), S(0, 250, 270), S(200, -v, 0), IN(q, 88, swing(200, -v, q, 88, 0.93)), L(q, 0)), wound([tuple((w - x, y) for x, y in seg) for seg in bowl(p, w, 0, top, -v)], False)], (50, 80)


def e(p):
    s, w, v, h, top, b, t = p.side, 486, p.over, p.thin, p.x + p.over, p.bar, 85 * p.g**0.8
    y = 261 - b / 2
    return [solid(L(w - 1, y), OUT(w, y + 36, 90, 0.59), S(248, top, 180), S(0, 254, 270), S(262, -v, 0), IN(446, 62, swing(262, -v, 446, 62)), OUT(437, 62 + t, 180 + swing(270, h - v, 437, 62 + t)), S(270, h - v, 180), IN(s + 1, y, 92)),
            hole(L(s + 1, y + b), OUT(w - s, y + b, 91), S(248, top - h, 180), IN(s + 1, y + b, 269))], (50, 46)


def f(p):
    s, b, top, h = p.stem, p.bar, p.asc + 8, p.stem * 0.9
    l = 119 - s / 2
    return [solid(L(l, 0), L(l + s, 0), L(l + s, p.x - b), L(278, p.x - b), L(278, p.x), L(l + s, p.x), OUT(l + s, p.asc - 160, 90), S(256, top - h, 0), IN(316, top - h - 10, 343), OUT(325, top - 12, 163), S(262, top, 180), IN(l, p.asc - 150, 270), L(l, p.x), L(0, p.x), L(0, p.x - b), L(l, p.x - b))], (24, 2)


def g(p):
    s, w, top, low, h = p.stem, 470, p.x + p.over, p.desc - 6, p.thin
    q, t = w - s, 84 * p.g**0.8
    return [solid(L(w, p.x), L(q, p.x - p.slant), OUT(q, 430, 180 - swing(206, top, q, 430, 0.93)), S(206, top, 180), S(0, 257, 270), S(200, 4, 0), IN(q, 98, swing(200, 4, q, 98, 0.93)), OUT(q, -18, 270), S(214, low + h, 180), IN(54, low + 34 + t, 180 - swing(214, low + h, 54, low + 34 + t)), OUT(44, low + 34, 360 - swing(216, low, 44, low + 34)), S(216, low, 0), IN(w, -14, 90)),
            wound([tuple((w - x, y) for x, y in seg) for seg in bowl(p, w, 0, top, 4)], False)], (50, 80)


def arch(p, w, tall):
    """n and h: one ring, the arch thinning as it leaves the stem."""
    s, top, v, d = p.stem, p.x + p.over, p.thin, p.stem - 86
    return solid(L(0, 0), L(s, 0), OUT(s, 316 - d * 0.35, 80), S(w * 0.57 + d * 0.15, top - v, 0, 0.58, 0.60), IN(w - s, 312, 270, 0.64), L(w - s, 0), L(w, 0),
                 OUT(w, 326, 90, 0.63), S(w * 0.60, top, 180, 0.60), IN(s, 410, 180 + swing(w * 0.60, top, s, 410, 0.93)), L(s, tall), L(0, tall - p.slant))


def h(p):
    return [arch(p, 442, p.asc)], (82, 77)


def flag(p, below, foot):
    """i and j share a flagged start."""
    s, f, g, y = p.stem, 57 - (p.stem - 86) * 0.25, 56 * p.g**0.6, p.x - p.slant
    return L(s, p.x), L(-f, y - 5), L(-f, y - 5 - g), L(0, y - g)


def i(p):
    s = p.stem
    return [solid(L(0, 0), L(s, 0), *flag(p, 0, 0)), dot(s / 2 - 2, p.asc - 26 - p.dot, p.dot)], (104, 78)


def j(p):
    s, low, h = p.stem, p.desc, p.stem * 0.9
    return [solid(*flag(p, 0, 0), OUT(0, -46, 270, 0.62), S(-92, low + h, 180), IN(-160, low + h + 11, 180 - swing(-92, low + h, -160, low + h + 11)), OUT(-169, low + 12, 360 - swing(-84, low, -169, low + 12)), S(-84, low, 0), IN(s, -56, 90, 0.62)), dot(s / 2 - 2, p.asc - 26 - p.dot, p.dot)], (104, 78)


def k(p):
    s, y, t, u = p.stem, p.x, p.stem * 1.23, p.stem * 1.21
    w, e = 414, 436
    j0, j1 = (s, 278 - (s - 86) * 0.35), (s, 278 - (s - 86) * 0.35 - s * 1.12)
    up0, up1 = (w - t, y), (w, y)
    low = meet(j1, (j1[0] + w - t - s, j1[1] + y - j0[1]), (e - u, 0), (222 - u, 314))
    top = meet(up1, (up1[0] - (w - t - s), up1[1] - (y - j0[1])), (e, 0), (222, 314))
    return [solid(L(0, 0), L(s, 0), L(*j1), L(*low), L(e - u, 0), L(e, 0), L(*top), L(*up1), L(*up0), L(*j0), L(s, p.asc), L(0, p.asc - p.slant))], (82, 10)


def l(p):
    s, v, h = p.stem, 8, p.stem * 0.92
    return [solid(L(0, p.asc - p.slant), OUT(0, 122, 270), S(124 + (s - 86) * 0.4, -v, 0), IN(186, 2, 14), OUT(178, 2 + h, 194), S(142 + (s - 86) * 0.4, h - v, 180), IN(s, 138, 90), L(s, p.asc))], (80, 18)


def m(p):
    s, top, h = p.stem, p.x + p.over, p.thin
    w = 706 + (s - 86) * 0.5
    a = (w - s) / 2
    b, d, c = a + s, s - 86, a + s - 14
    return [solid(L(0, 0), L(s, 0), OUT(s, 316 - d * 0.35, 80), S(a * 0.75 + d * 0.3, top - h, 0, 0.58, 0.60), IN(a, 322, 270, 0.62), L(a, 0), L(b, 0), OUT(b, 316 - d * 0.35, 80), S(a * 1.75 + d * 0.3, top - h, 0, 0.58, 0.60), IN(w - s, 322, 270, 0.62), L(w - s, 0), L(w, 0),
                  OUT(w, 336, 90, 0.62), S(a * 1.806, top, 180, 0.60), IN(c, 420, 180 + swing(a * 1.806, top, c, 420, 0.93)), OUT(c, 420, 118), S(a * 0.806, top, 180, 0.60), IN(s, 410, 180 + swing(a * 0.806, top, s, 410, 0.93)), L(s, p.x), L(0, p.x - p.slant))], (82 - d * 0.25, 77 - d * 0.25)


def n(p):
    return [arch(p, 442, p.x)], (82, 77)


def o(p):
    return oval(0, 512, -p.over, p.x + p.over, p.side, p.thin), (50, 50)


def p_(p):
    s, w, v, top = p.stem, 470, p.over, p.x + p.over
    return [solid(L(0, p.desc), L(s, p.desc), OUT(s, 80, 360 - swing(266, -v, s, 80, 0.93)), S(266, -v, 0), S(w, 260, 90), S(270, top, 180), IN(s, 420, 180 + swing(270, top, s, 420, 0.93)), L(s, p.x), L(0, p.x - p.slant)), bowl(p, w, 0, top, -v)], (82, 50)


def q(p):
    s, w, v, top = p.stem, 470, p.over, p.x + p.over
    r = w - s
    return [solid(L(w, p.desc), L(w, p.x), L(r, p.x - p.slant), OUT(r, 430, 180 - swing(206, top, r, 430, 0.93)), S(206, top, 180), S(0, 250, 270), S(200, -v, 0), IN(r, 88, swing(200, -v, r, 88, 0.93)), L(r, p.desc)), wound([tuple((w - x, y) for x, y in seg) for seg in bowl(p, w, 0, top, -v)], False)], (50, 80)


def r(p):
    s, top, h = p.stem, p.x + p.over, p.stem * 0.93
    return [solid(L(0, 0), L(s, 0), OUT(s, 300 - (s - 86) * 0.4, 82), S(238, top - h, 0, 0.60), IN(289, top - h - 10, 343), OUT(298, top - 11, 163), S(246, top, 180, 0.58), IN(s, 402, 180 + swing(246, top, s, 402, 0.93)), L(s, p.x), L(0, p.x - p.slant))], (82, 2)


def snake(w, height, v, h, r, cut, lift, spine, x0):
    """s, S: two open bowls and a heavier spine; the lower bowl is larger."""
    top, cy, g = height + v, height * 0.494, spine / 86
    lx, ly, ux, uy = 6, height * 0.145, w - 29, height * 0.914
    a0, a1, dx, dy = w * 0.495, w * 0.52, 20 * g, 38 * g
    mid = w * 0.51
    hi, lo = (top + cy) / 2 - height * 0.012, (cy - v) / 2 + height * 0.02
    return solid(X(lx, ly, None, 360 - swing(a0, -v, lx, ly)), S(a0, -v, 0), S(w, lo + 3, 90), S(mid + dx, cy + dy, 162), S(x0 + r, hi + 5, 90), S(a1, top - h, 0), IN(ux - 9, uy - cut, 360 - swing(a1, top - h, ux - 9, uy - cut)),
                 OUT(ux, uy, 180 - swing(a1, top, ux, uy)), S(a1, top, 180), S(x0, hi - 2, 270), S(mid - dx, cy - dy, 342), S(w - r, lo - 3, 270), S(a0, h - v, 180), IN(lx + 10, ly + cut, 180 - swing(a0, h - v, lx + 10, ly + cut)))


def s(p):
    return [snake(404, p.x, p.over, p.thin, p.side - 2, 82 * p.g**0.8, 0, p.stem, 16)], (38, 42)


def t(p):
    s, v, b, h = p.stem, 8, p.bar, p.stem * 0.9
    l = 125 - s / 2
    return [solid(L(l, 640), L(l, p.x), L(0, p.x), L(0, p.x - b), L(l, p.x - b), OUT(l, 140, 270), S(222, -v, 0), IN(316, 12, 20), OUT(307, 12 + h, 200), S(240, h - v, 180), IN(l + s, 152, 90), L(l + s, p.x - b), L(306, p.x - b), L(306, p.x), L(l + s, p.x), L(l + s, 653))], (22, 26)


def u(p):
    s, w, v, b, d = p.stem, 438, p.over, p.thin, p.stem - 86
    return [solid(L(w, 0), L(w, p.x), L(w - s, p.x - p.slant), OUT(w - s, 194 + d * 0.35, 260), S(w * 0.43 - d * 0.15, b - v, 180, 0.58, 0.60), IN(s, 198, 90, 0.64),
                  L(s, p.x), L(0, p.x - p.slant), OUT(0, 184, 270, 0.63), S(w * 0.40, -v, 0, 0.60), IN(w - s, 100, swing(w * 0.40, -v, w - s, 100, 0.93)), L(w - s, 0))], (78, 80)


def vee(w, y, t, u, f):
    """Two strokes meeting at the foot, thinning a little as they meet."""
    a = (w - f) / 2
    b = a - 0.09 * t
    k = (w - t - u) / (2 * b)
    return a, (t + b * k, y - y * k)


def v(p):
    w, y, t = 484, p.x, p.stem * 1.07
    a, deep = vee(w, y, t, t * 0.96, p.stem)
    return [solid(L(0, y), L(t, y), L(*deep), L(w - t * 0.96, y), L(w, y), L(w - a, 0), L(a, 0))], (14, 12)


def double(w, y, t, f, lean):
    """w and W: two narrow vees; the middle reaches full height."""
    c, m = w / 2, t * 0.46
    b1, b2 = w * lean, w * (1 - lean)
    one = meet((t, y), (b1 - f / 2 + t * 0.95, 0), (c - m, y), (b1 + f / 2 - t * 0.95, 0))
    crotch = meet((b1 + f / 2, 0), (c + m, y), (b2 - f / 2, 0), (c - m, y))
    return solid(L(0, y), L(t, y), L(*one), L(c - m, y), L(c + m, y), L(w - one[0], one[1]), L(w - t, y), L(w, y), L(b2 + f / 2, 0), L(b2 - f / 2, 0), L(*crotch), L(b1 + f / 2, 0), L(b1 - f / 2, 0))


def w_(p):
    return [double(736 + (p.stem - 86) * 0.8, p.x, p.stem * 1.03, p.stem, 0.29)], (14, 12)


def cross(w, y, t, u, inset):
    """x and X: the falling stroke is heavier and the top is narrower."""
    a0, a1, a2, a3 = (inset, y), (inset + t, y), (w - t, 0), (w, 0)
    b0, b1, b2, b3 = (w - inset - u - 3, y), (w - inset - 3, y), (0, 0), (u, 0)
    top, right, foot, left = meet(a1, a3, b0, b2), meet(a1, a3, b1, b3), meet(a0, a2, b1, b3), meet(a0, a2, b0, b2)
    return solid(L(*a0), L(*a1), L(*top), L(*b0), L(*b1), L(*right), L(*a3), L(*a2), L(*foot), L(*b3), L(*b2), L(*left))


def x(p):
    return [cross(462, p.x, p.stem * 1.17, p.stem * 1.13, 9)], (14, 12)


def y(p):
    w, x, low, t, h = 486, p.x, p.desc, p.stem * 1.07, p.stem * 0.88
    a, deep = vee(w, x, t, t * 0.96, p.stem)
    edge = lambda y: w - (x - y) * a / x
    turn = low + 158
    return [solid(L(0, x), L(t, x), L(*deep), L(w - t * 0.96, x), L(w, x), OUT(edge(turn), turn, 248.6, 0.62), S(92, low, 180, 0.60), IN(4, low + 13, 180 - swing(92, low, 4, low + 13)), OUT(13, low + 13 + h, 360 - swing(84, low + h, 13, low + 13 + h)), S(84, low + h, 0, 0.60), IN(a + 6, 0, 67, 0.62))], (12, 10)


def zed(w, y, h, d, inset):
    """z and Z: level strokes and a heavier diagonal."""
    return solid(L(inset, y), L(w - inset, y), L(w - inset, y - h * 0.88), L(d, h), L(w, h), L(w, 0), L(0, 0), L(0, h * 0.88), L(w - inset - d, y - h * 0.96), L(inset, y - h * 0.96))


def z(p):
    return [zed(398, p.x, p.bar, p.stem * 1.36, 10)], (38, 36)


def A(p):
    w, y, t, f = 610, p.cap, p.cs * 1.06, p.cs * 1.1
    lean = (w - f) / 2 / y
    bar, high = 176, 176 + p.cbar * 0.92
    inner = lambda q: t + q * (lean - 0.012)
    k = (w / 2 - t) / (lean - 0.012)
    return [solid(L(0, 0), L(t, 0), L(inner(bar), bar), L(w - inner(bar), bar), L(w - t, 0), L(w, 0), L(w / 2 + f / 2, y), L(w / 2 - f / 2, y)), hole(L(inner(high), high), L(w - inner(high), high), L(w / 2, k))], (18, 18)


def B(p):
    s, r, h, y, b = p.cs, p.cside, p.cthin, p.cap, p.cbar
    m = y * 0.515
    lo, hi = m - b / 2, m + b / 2
    return [solid(L(0, 0), OUT(258, 0, 0), S(484, m / 2 + 4, 90), X(384, m + 6, 158, 32), S(452, (y + m) / 2 + 2, 90), IN(246, y, 180), L(0, y)),
            hole(L(s, h), OUT(250, h, 0), S(484 - r, (h + lo) / 2, 90), IN(246, lo, 180), L(s, lo)), hole(L(s, hi), OUT(236, hi, 0), S(452 - r, (hi + y - h) / 2, 90), IN(236, y - h, 180), L(s, y - h))], (92, 48)


def C(p):
    s, w, v, h, y, t = p.cside, 566, p.over, p.cthin, p.cap, 92 * p.g**0.8
    top, m, lo, hi = y + v, y / 2, 88, y - 88
    return [solid(IN(w, lo, swing(340, -v, w, lo)), OUT(w - 11, lo + t, 180 + swing(348, h - v, w - 11, lo + t)), S(348, h - v, 180), S(s, m, 90), S(348, top - h, 0), IN(w - 11, hi - t, 360 - swing(348, top - h, w - 11, hi - t)),
                  OUT(w, hi, 180 - swing(340, top, w, hi)), S(340, top, 180), S(0, m, 270), S(340, -v, 0))], (57, 34)


def D(p):
    s, r, h, y, w = p.cs, p.cside, p.cthin, p.cap, 584
    return [solid(L(0, 0), OUT(236, 0, 0), S(w, y / 2, 90), IN(236, y, 180), L(0, y)), hole(L(s, h), OUT(230, h, 0), S(w - r, y / 2, 90), IN(230, y - h, 180), L(s, y - h))], (92, 57)


def E(p):
    s, b, y, w = p.cs, p.cbar, p.cap, 420
    m = y * 0.514
    return [solid(L(0, 0), L(w, 0), L(w, b), L(s, b), L(s, m - b / 2), L(w - 34, m - b / 2), L(w - 34, m + b / 2), L(s, m + b / 2), L(s, y - b), L(w - 8, y - b), L(w - 8, y), L(0, y))], (92, 52)


def F(p):
    s, b, y, w = p.cs, p.cbar, p.cap, 406
    m = y * 0.49
    return [solid(L(0, 0), L(s, 0), L(s, m - b / 2), L(w - 34, m - b / 2), L(w - 34, m + b / 2), L(s, m + b / 2), L(s, y - b), L(w, y - b), L(w, y), L(0, y))], (92, 34)


def G(p):
    s, w, v, h, y, t, b = p.cside, 604, p.over, p.cthin, p.cap, 92 * p.g**0.8, p.cbar
    top, m, hi = y + v, y / 2, y - 92
    r = w - p.cs
    return [solid(L(w, 352), L(336, 352), L(336, 352 - b), L(r, 352 - b), OUT(r, 128, 224), S(352, h - v, 180), S(s, m, 90), S(354, top - h, 0), IN(w - 33, hi - t, 360 - swing(354, top - h, w - 33, hi - t)),
                  OUT(w - 22, hi, 180 - swing(346, top, w - 22, hi)), S(346, top, 180), S(0, m, 270), S(346, -v, 0), IN(w, 88, 44))], (57, 84)


def H(p):
    s, w, y, b = p.cs, 540, p.cap, p.cbar
    m = y * 0.514
    return [solid(L(0, 0), L(s, 0), L(s, m - b / 2), L(w - s, m - b / 2), L(w - s, 0), L(w, 0), L(w, y), L(w - s, y), L(w - s, m + b / 2), L(s, m + b / 2), L(s, y), L(0, y))], (92, 92)


def I(p):
    return [solid(L(0, 0), L(p.cs, 0), L(p.cs, p.cap), L(0, p.cap))], (94, 94)


def J(p):
    s, y, v, h, w = p.cs, p.cap, p.over, p.cthin, 366
    t = 88 * p.g**0.8
    return [solid(L(w, y), L(w - s, y), OUT(w - s, 208, 270), S(164, h - v, 180), IN(11, 82 + t, 180 - swing(164, h - v, 11, 82 + t)), OUT(0, 82, 360 - swing(166, -v, 0, 82)), S(166, -v, 0), IN(w, 200, 90))], (26, 86)


def K(p):
    s, y, t, u = p.cs, p.cap, p.cs * 1.26, p.cs * 1.24
    w, e = 492, 520
    j0 = (s, 330 - (s - 90) * 0.35)
    j1 = (s, j0[1] - s * 1.22)
    run = (w - t - s, y - j0[1])
    low = meet(j1, (j1[0] + run[0], j1[1] + run[1]), (e - u, 0), (246 - u, 412))
    top = meet((w, y), (w - run[0], y - run[1]), (e, 0), (246, 412))
    return [solid(L(0, 0), L(s, 0), L(*j1), L(*low), L(e - u, 0), L(e, 0), L(*top), L(w, y), L(w - t, y), L(*j0), L(s, y), L(0, y))], (92, 14)


def L_(p):
    s, y, b = p.cs, p.cap, p.cbar
    return [solid(L(0, 0), L(402, 0), L(402, b), L(s, b), L(s, y), L(0, y))], (92, 30)


def M(p):
    s, y, w, t = p.cs * 0.93, p.cap, 690, p.cs * 1.03
    c, f = w / 2, p.cs * 0.48
    a = meet((s, y - 160 * p.g**0.6), (c - f, 122), (s, 0), (s, 1))
    vtx = meet((t, y), (c + t - f - 14, 122), (c, 0), (c, 1))
    return [solid(L(0, 0), L(s, 0), L(*a), L(c - f, 122), L(c + f, 122), L(w - s, a[1]), L(w - s, 0), L(w, 0), L(w, y), L(w - t, y), L(*vtx), L(t, y), L(0, y))], (92, 92)


def N(p):
    s, y, w, t = p.cs * 0.93, p.cap, 566, p.cs * 1.1
    gap = 142 * p.g**0.8
    return [solid(L(0, 0), L(s, 0), L(s, y - gap), L(w - t, 0), L(w, 0), L(w, y), L(w - s, y), L(w - s, gap), L(t, y), L(0, y))], (92, 92)


def O(p):
    return oval(0, 646, -p.over, p.cap + p.over, p.cside, p.cthin), (57, 57)


def P(p):
    s, r, h, y, w, lo = p.cs, p.cside, p.cthin, p.cap, 462, 266
    return [solid(L(0, 0), L(s, 0), L(s, lo), OUT(238, lo, 0), S(w, (lo + y) / 2, 90), IN(238, y, 180), L(0, y)), hole(L(s, lo + h), OUT(232, lo + h, 0), S(w - r, (lo + y) / 2, 90), IN(232, y - h, 180), L(s, y - h))], (92, 40)


def Q(p):
    t = p.cs * 1.16
    return O(p)[0] + [solid(L(392, 74), L(392 + t, 100), OUT(392 + t, 100, 312), IN(676, -46, 342), L(664, -46 - p.cthin * 0.98), OUT(664, -46 - p.cthin * 0.98, 162), IN(392, 74, 124))], (57, 30)


def R(p):
    s, r, h, y, w, lo = p.cs, p.cside, p.cthin, p.cap, 462, 286
    t = p.cs * 1.18
    return [solid(L(0, 0), L(s, 0), L(s, lo), L(222, lo), L(502 - t, 0), L(502, 0), L(334, lo + 14), OUT(334, lo + 14, 24), S(w, (lo + y) / 2 + 4, 90), IN(238, y, 180), L(0, y)), hole(L(s, lo + h), OUT(232, lo + h, 0), S(w - r, (lo + y + 0) / 2, 90), IN(232, y - h, 180), L(s, y - h))], (92, 24)


def S_(p):
    return [snake(478, p.cap, p.over, p.cthin, p.cside - 1, 94 * p.g**0.8, 0, p.cs * 1.04, 18)], (46, 50)


def T(p):
    s, y, b, w = p.cs, p.cap, p.cbar, 520
    a = (w - s) / 2
    return [solid(L(a, 0), L(a + s, 0), L(a + s, y - b), L(w, y - b), L(w, y), L(0, y), L(0, y - b), L(a, y - b))], (26, 26)


def U(p):
    s, y, w, h, v = p.cs, p.cap, 526, p.cthin, p.over
    return [solid(L(w, y), L(w - s, y), OUT(w - s, 244, 270), S(w / 2, h - v, 180), IN(s, 244, 90), L(s, y), L(0, y), OUT(0, 238, 270), S(w / 2, -v, 0), IN(w, 238, 90))], (84, 84)


def V(p):
    w, y, t = 588, p.cap, p.cs * 1.08
    a, deep = vee(w, y, t, t * 0.96, p.cs * 1.06)
    return [solid(L(0, y), L(t, y), L(*deep), L(w - t * 0.96, y), L(w, y), L(w - a, 0), L(a, 0))], (18, 18)


def W(p):
    return [double(868 + (p.stem - 86) * 0.6, p.cap, p.cs * 1.05, p.cs * 1.04, 0.272)], (20, 20)


def X_(p):
    return [cross(560, p.cap, p.cs * 1.2, p.cs * 1.15, 18)], (18, 18)


def Y(p):
    w, y, t, s, f = 552, p.cap, p.cs * 1.14, p.cs, 278
    a = (w - s) / 2
    deep = meet((t, y), (a + t * 0.94, f), (w - t, y), (w - a - t * 0.94, f))
    return [solid(L(a, 0), L(a + s, 0), L(a + s, f), L(w, y), L(w - t, y), L(*deep), L(t, y), L(0, y), L(a, f))], (12, 12)


def Z(p):
    return [zed(492, p.cap, p.cbar, p.cs * 1.4, 10)], (44, 42)


def zero(p):
    return oval(0, 474, -p.over, p.cap + p.over, p.side, p.cthin - 2), (48, 48)


def one(p):
    s, y = p.cs, p.cap
    return [solid(L(176, 0), L(176 + s, 0), L(176 + s, y), L(176 + s * 0.12, y), L(0, y - 128), L(0, y - 128 - s), L(176, y - 128 + 4))], (64, 104)


def two(p):
    v, h, y, r = p.over, p.cthin, p.cap, p.side
    top, t = y + v, 88 * p.g**0.8
    return [solid(X(22, 588, None, swing(230, top, 22, 588)), S(230, top, 0), S(436, 506, 270), IN(p.stem * 1.5, p.cbar, 226), L(456, p.cbar), L(456, 0), L(0, 0), L(0, p.cbar * 0.8), OUT(0, p.cbar * 0.8, 44), S(436 - r, 502, 90), S(226, top - h, 180), IN(33, 588 - t, 180 + swing(226, top - h, 33, 588 - t)))], (50, 50)


def three(p):
    v, h, y, r, b = p.over, p.cthin, p.cap, p.side, p.cbar
    top, t, m = y + v, 88 * p.g**0.8, y * 0.522
    return [solid(X(24, 600, None, swing(222, top, 24, 600)), S(222, top, 0), S(420, 526, 270), X(316, m + 6, 206, 338), S(450, 190, 270), S(216, -v, 180), IN(0, 80, 180 - swing(216, -v, 0, 80)), OUT(11, 80 + t, 360 - swing(214, h - v, 11, 80 + t)), S(214, h - v, 0), S(450 - r, 188, 90), IN(228, m - b / 2, 180),
                  L(142, m - b / 2), L(142, m + b / 2), OUT(222, m + b / 2, 0), S(420 - r, 522, 90), S(218, top - h, 180), IN(35, 600 - t, 180 + swing(218, top - h, 35, 600 - t)))], (44, 48)


def four(p):
    s, y, b, x0 = p.cs, p.cap, p.cbar * 0.95, 312
    x1, lo = x0 + s, 152
    t = p.cs * 1.1
    return [solid(L(x0, 0), L(x1, 0), L(x1, lo), L(498, lo), L(498, lo + b), L(x1, lo + b), L(x1, y), L(x0 - 14, y), L(0, lo + b), L(0, lo), L(x0, lo)), hole(L(t, lo + b), L(x0, lo + b), L(x0, y - t * 1.18))], (26, 30)


def five(p):
    v, h, y, r, b = p.over, p.cthin, p.cap, p.side, p.cbar
    t = 88 * p.g**0.8
    return [solid(L(420, y), L(420, y - b), L(56 + r, y - b), L(46 + r, 408), OUT(46 + r, 408, 22), S(236, 442, 0), S(454, 220, 270), S(208, -v, 180), IN(0, 78, 180 - swing(208, -v, 0, 78)), OUT(11, 78 + t, 360 - swing(208, h - v, 11, 78 + t)), S(208, h - v, 0), S(454 - r, 216, 90), S(218, 442 - h, 180), IN(108, 330, 212), L(40, 330), L(62, y))], (50, 46)


def six_shape(p):
    v, h, y, r, t = p.over, p.cthin - 2, p.cap, p.side, 86 * p.g**0.8
    top = y + v
    return [solid(IN(418, y - 62 - t, 360 - swing(276, top - h, 418, y - 62 - t)), OUT(429, y - 62, 180 - swing(272, top, 429, y - 62)), S(272, top, 180, 0.60), S(0, 316, 270, 0.62), S(240, -v, 0), S(474, 214, 90), S(256, 434, 180), IN(r + 2, 344, 218), OUT(r + 2, 344, 86), S(276, top - h, 0, 0.60)),
            hole(S(474 - r, 211, 90), S(244, 434 - h, 180), S(r - 1, 216, 270), S(240, h - v, 0))]



def six(p):
    return six_shape(p), (50, 46)


def nine(p):
    y = p.cap
    return [wound([tuple((474 - a, y - b) for a, b in seg) for seg in c], n == 0) for n, c in enumerate(six_shape(p))], (46, 50)


def seven(p):
    y, b, t = p.cap, p.cbar, p.cs * 1.14
    return [solid(L(0, y), L(440, y), L(440, y - b * 0.86), L(96 + t, 0), L(96, 0), L(440 - t - 10, y - b), L(0, y - b))], (40, 28)


def eight(p):
    v, h, y, r = p.over, p.cthin - 4, p.cap, p.side - 1
    top, m, c = y + v, y * 0.523, 240
    return [solid(S(480, m / 2 + 4, 90), X(384, m, 146, 36), S(450, (top + m) / 2 - 4, 90), S(c, top, 180), S(30, (top + m) / 2 - 4, 270), X(96, m, 324, 214), S(0, m / 2 + 4, 270), S(c, -v, 0)),
            hole(S(450 - r, (top + m) / 2 - 4, 90), S(c, top - h, 180), S(30 + r, (top + m) / 2 - 4, 270), S(c, m + h * 0.5, 0)), hole(S(480 - r, m / 2, 90), S(c, m - h * 0.5, 180), S(r, m / 2, 270), S(c, h - v, 0))], (44, 44)


def period(p):
    return [dot(0, 47, p.dot + 2)], (62, 62)


def comma_shape(p, y):
    s = 104 * p.g**0.7
    return solid(L(24, y), L(24 + s, y), L(58, y - 230), L(0, y - 230))


def comma(p):
    return [comma_shape(p, 104)], (52, 60)


def colon(p):
    return [dot(0, 47, p.dot + 2), dot(0, p.x - 58, p.dot + 2)], (66, 66)


def semicolon(p):
    return [comma_shape(p, 104), dot(76, p.x - 58, p.dot + 2)], (56, 62)


def hyphen(p):
    return [solid(L(0, 253 - p.bar / 2), L(262, 253 - p.bar / 2), L(262, 253 + p.bar / 2), L(0, 253 + p.bar / 2))], (46, 46)


def tick(p, x):
    return solid(L(x + 10, p.asc), L(x + 104, p.asc), L(x + 84, 492), L(x + 30, 492))


def quote(p):
    return [tick(p, 0)], (56, 56)


def quotes(p):
    return [tick(p, 0), tick(p, 156)], (56, 56)


def close(p):
    return [comma_shape(p, p.asc)], (46, 46)


def opened(p):
    return [wound([tuple((130 - x, 2 * p.asc - 230 - y) for x, y in seg) for seg in comma_shape(p, p.asc)], True)], (46, 46)


def two_of(one):
    def both(p):
        c, sides = one(p)
        return c + [[tuple((x + 174, y) for x, y in seg) for seg in ring] for ring in c], sides
    return both


def bang(p):
    s, y = p.cs, p.cap
    return [solid(L(-s * 0.36, 206), L(s * 0.36, 206), L(s * 0.56, y), L(-s * 0.56, y)), dot(0, 47, p.dot + 2)], (72, 72)


def query(p):
    v, h, y, r = p.over, p.cthin, p.cap, p.side
    top, t = y + v, 88 * p.g**0.8
    c = 184
    return [solid(X(0, 606, None, swing(188, top, 0, 606)), S(188, top, 0), S(380, 520, 270), S(300, 372, 232), IN(c + p.stem / 2, 206, 270), L(c - p.stem / 2, 206), OUT(c - p.stem / 2, 232, 90), S(240, 402, 52), S(380 - r, 514, 90), S(184, top - h, 180), IN(11, 606 - t, 180 + swing(184, top - h, 11, 606 - t))), dot(c, 47, p.dot + 2)], (32, 40)


def paren(p):
    s = p.stem
    return [solid(X(212, p.asc + 24, None, 228), S(0, 290, 270), IN(212, -156, 312), L(212 + s * 0.95, -156), OUT(212 + s * 0.95, -156, 132), S(s, 290, 90), IN(212 + s * 0.95, p.asc + 24, 48))], (58, 22)


def paren_r(p):
    c, (l, r) = paren(p)
    return [wound([tuple((-x, y) for x, y in seg) for seg in ring], True) for ring in c], (r, l)


NAMES = dict(zip("abcdefghijklmnopqrstuvwxyz", (a, b, c, d, e, f, g, h, i, j, k, l, m, n, o, p_, q, r, s, t, u, v, w_, x, y, z)))
NAMES |= dict(zip("ABCDEFGHIJKLMNOPQRSTUVWXYZ", (A, B, C, D, E, F, G, H, I, J, K, L_, M, N, O, P, Q, R, S_, T, U, V, W, X_, Y, Z)))
SIGNS = {"zero": ("0", zero), "one": ("1", one), "two": ("2", two), "three": ("3", three), "four": ("4", four), "five": ("5", five), "six": ("6", six), "seven": ("7", seven), "eight": ("8", eight), "nine": ("9", nine), "period": (".", period), "comma": (",", comma), "colon": (":", colon), "semicolon": (";", semicolon), "hyphen": ("-", hyphen), "quotesingle": ("'", quote), "quotedbl": ('"', quotes),
         "quoteright": ("\u2019", close), "quoteleft": ("\u2018", opened), "quotedblright": ("\u201d", two_of(close)), "quotedblleft": ("\u201c", two_of(opened)), "exclam": ("!", bang), "question": ("?", query), "parenleft": ("(", paren), "parenright": (")", paren_r)}
LETTERS = {n: (n, f) for n, f in NAMES.items()} | SIGNS
ANCHORED = "ij"
