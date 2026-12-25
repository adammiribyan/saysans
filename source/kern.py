"""Pair spacing worked out from the shapes: how far apart two letters really are, all the way up, against how far they should be."""

import functools
import unicodedata

import numpy as np

STEP, LOW, HIGH = 12, -240, 780
ROWS = np.arange(LOW, HIGH, STEP)
SLACK, SHARE, MOST, CLOSEST = 14, 0.62, 120, 34
OPEN = 1e4


def edges(contours, dx, advance):
    """Blank space left and right of the ink at every height."""
    left, right = np.full(len(ROWS), OPEN), np.full(len(ROWS), OPEN)
    t = np.linspace(0, 1, 40)[:, None]
    for ring in contours:
        for seg in ring:
            q = np.array(seg, float)
            pts = q[0] * (1 - t) + q[1] * t if len(q) == 2 else q[0] * (1 - t) ** 3 + 3 * q[1] * t * (1 - t) ** 2 + 3 * q[2] * t**2 * (1 - t) + q[3] * t**3
            for (x0, y0), (x1, y1) in zip(pts[:-1], pts[1:]):
                a, b = np.searchsorted(ROWS, [min(y0, y1), max(y0, y1)])
                rows = range(a, b) if b > a else [min(len(ROWS) - 1, a)] if abs(ROWS[min(len(ROWS) - 1, a)] - y0) < STEP else []
                for r in rows:
                    x = (x0 if y0 == y1 else x0 + (x1 - x0) * np.clip((ROWS[r] - y0) / (y1 - y0), 0, 1)) + dx
                    left[r], right[r] = min(left[r], x), min(right[r], advance - x)
                    if y0 == y1:
                        left[r], right[r] = min(left[r], x1 + dx), min(right[r], advance - x1 - dx)
    return left, right


def between(right, left):
    """Average nearness of two facing sides, close places counting most, and the closest place."""
    a, b = right < OPEN, left < OPEN
    gap = right[a][:, None] + left[b][None, :]
    apart = np.sqrt(np.maximum(gap, 1) ** 2 + (ROWS[a][:, None] - ROWS[b][None, :]) ** 2)
    near = np.concatenate([apart.min(1), apart.min(0)])
    level = right + left
    return float(np.mean(near**-2.0) ** -0.5), float(min(near.min(), level[a & b].min() if (a & b).any() else OPEN))


def base_of(c):
    parts = unicodedata.normalize("NFD", c)
    return parts[0] if len(parts) == 2 and c not in "ďťľĽ" else {"ø": "o", "Ø": "O", "đ": "d"}.get(c, c)


@functools.cache
def pairs():
    """Kerning by base glyph, and the glyphs that follow each base."""
    from font import DRAWN, placed
    from letters import PLAIN
    names = {c: n for n, (c, _) in DRAWN.items()}
    groups = {}
    for c, n in names.items():
        groups.setdefault(names[base_of(c)], []).append(n)
    letters = [names[c] for c in "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ"]
    marks = [names[c] for c in ".,:;-–—'\"‘’“”!?()[]/&*"]
    side = {n: edges(*placed(n, PLAIN)) for n in (*letters, *marks)}
    normal = {(k, j): max(between(side[a][1], side[b][0])[0] for a, b in (((x, y) for x in k_ for y in j_))) for k, k_ in (("l", "no"), ("u", "HO")) for j, j_ in (("l", "no"), ("u", "HO"))}
    case = lambda n: "u" if n.isupper() else "l"
    out = {}
    for a in (*letters, *marks):
        for b in (*letters, *marks):
            if a in marks and b in marks and not (a in ("period", "comma") and b.startswith("quote")):
                continue
            space, closest = between(side[a][1], side[b][0])
            if a in marks:
                usual = max(between(side[a][1], side[x][0])[0] for x in "no")
            elif b in marks:
                usual = max(between(side[x][1], side[b][0])[0] for x in "no")
            else:
                usual = normal[case(a), case(b)]
            extra = space - usual - SLACK
            most, share = (6, SHARE) if a == "l" and b in "vwy" else (24, SHARE) if a in marks else (MOST, 0.95) if b in ("period", "comma") else (MOST, SHARE)
            k = -min(most, extra * share, max(0, closest - CLOSEST * 1.6)) if extra > 0 else 0
            if closest < CLOSEST:
                k = CLOSEST - closest
            if abs(k) >= 6:
                out[a, b] = round(k / 2) * 2
    return out, groups


def rules(glyphs):
    """The font's own features: kerning, a slashed zero and a one with a foot."""
    found, groups = pairs()
    first, second = sorted({a for a, _ in found}), sorted({b for _, b in found})
    lines = ["languagesystem DFLT dflt;", "languagesystem latn dflt;"]
    lines += [f"@{n} = [{' '.join(groups.get(n, [n]))}];" for n in sorted({*first, *second})]
    lines += ["feature kern {", "lookupflag IgnoreMarks;"]
    lines += [f"pos @{a} @{b} {k};" for (a, b), k in sorted(found.items())]
    lines += ["} kern;", "feature zero { sub zero by zero.slash; } zero;", "feature cv01 { sub one by one.base; } cv01;"]
    lines += [f"table GDEF {{ GlyphClassDef [{' '.join(g for g in glyphs if g != '.notdef')}],,,; }} GDEF;"]
    return "\n".join(lines)


if __name__ == "__main__":
    found, _ = pairs()
    print(len(found), "pairs")
    for p in ("AV", "To", "Ta", "Ty", "LT", "AH", "HA", "nn", "oo", "no", "vo", "ov", "ry", "ra", "rn", "fo", "ff", "fi", "ey", "ky", "xo", "Wa", "Yo", "PA", "Fa", "KO", "tt", "ta", "gy", "OO", "OA", "HO", "RT", "Li", "Th", "We"):
        print(p, found.get((p[0], p[1]), 0), end="  ")
    print("\nlowercase", {a + b: k for (a, b), k in found.items() if a.islower() and b.islower() and len(a + b) == 2})
    print("up", {a + "." : k for (a, b), k in found.items() if b == "period"}, {a + "'" : k for (a, b), k in found.items() if b == "quoteright"})
    print("apart", {a + " " + b: k for (a, b), k in found.items() if k > 0})
