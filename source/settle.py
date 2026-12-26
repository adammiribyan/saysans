"""Slide crowded hints apart. The letters stay where they are; each hint moves as little as possible to clear its neighbor.

Every word in the dictionary is drawn, and each run of letters whose hints would touch is solved once and remembered as a rule.
Hints that reach past the ends of two words, as in "dry ice", are parted by a second, smaller set of rules.
"""

import multiprocessing
import statistics

import ipa
import uharfbuzz as hb
from homographs import AMBIGUOUS
from words import load

CLEAR, CLEAR_TWO, CLEAR_WORDS = (75, 100, 90) if ipa.MODE else (130, 220, 60)
MARK = "uni200B.say_"
CLOSER, DRIFT = (0.7, 0.45, 0.3) if ipa.MODE else (), 110
COMMON, NEAR, FAR = 10000, 30, 400
BETWEEN = {("space",): " ", ("hyphen",): "-", ("comma", "space"): ", ", ("exclam", "space"): "! ", ("period", "space"): ". ", ("slash",): "/", ("endash",): "–", ("space", "parenleft"): " (", ("space", "quotesingle"): " '", ("quotesingle", "space"): "' ", ("space", "quotedbl"): ' "', ("quotedbl", "space"): '" ', ("parenright", "space"): ") ", ("semicolon", "space"): "; ", ("colon", "space"): ": "}


def start(path, tried=(1, *CLOSER)):
    global shaper, names, extents, parts
    parts, shaper, names, extents = tried, hb.Font(hb.Face(hb.Blob.from_file_path(str(path)))), {}, {}


def drawn(text, features=None):
    """Name, left edge, right edge of each glyph as drawn."""
    buf = hb.Buffer()
    buf.add_str(text)
    buf.guess_segment_properties()
    hb.shape(shaper, buf, features)
    out, x = [], 0
    for i, p in zip(buf.glyph_infos, buf.glyph_positions):
        g = i.codepoint
        if g not in names:
            e = shaper.get_glyph_extents(g)
            names[g], extents[g] = shaper.glyph_to_string(g), (e.x_bearing, e.width)
        left, width = extents[g]
        out.append((names[g], x + p.x_offset + left, x + p.x_offset + left + width))
        x += p.x_advance
    return out


def spread(hints):
    """The moves that keep hints apart, with smaller gaps where the full ones would carry a hint away from its letter."""
    for part in parts:
        moves, sizes = parted(hints, part)
        if max(map(abs, moves)) <= DRIFT:
            break
    return moves, sizes


def parted(hints, part):
    """Least total movement (in squares) that leaves a clear gap between neighbors, and the sizes of the groups that move together."""
    need, total, clear = [0.0], 0.0, part * (CLEAR_TWO if len(hints) == 2 else CLEAR)
    for (_, a, b), (_, c, d) in zip(hints, hints[1:]):
        total += (b - a) / 2 + (d - c) / 2 + clear
        need.append(total)
    wish = [(a + b) / 2 - n for (_, a, b), n in zip(hints, need)]
    blocks = []
    for w in wish:
        blocks.append([w, 1])
        while len(blocks) > 1 and blocks[-2][0] > blocks[-1][0]:
            w2, n2 = blocks.pop()
            w1, n1 = blocks.pop()
            blocks.append([(w1 * n1 + w2 * n2) / (n1 + n2), n1 + n2])
    even = [w for w, n in blocks for _ in range(n)]
    return [round(e - w) for e, w in zip(even, wish)], [n for _, n in blocks]


def crowded(job):
    """The runs of glyphs in one word whose hints should move, or the whole word as one run."""
    text, features, whole = job
    line = drawn(text, features)
    at = [n for n, g in enumerate(line) if g[0].startswith(MARK)]
    if len(at) < 2:
        return []
    moves, sizes = spread([line[n] for n in at])
    out, n = [], 0
    for size in [len(at)] if whole else sizes:
        places, by = at[n : n + size], moves[n : n + size]
        n += size
        if whole or max(map(abs, by)) > 1:
            first = places[0] - 1
            out.append((tuple(g for g, _, _ in line[first : places[-1] + 1]), tuple((k - first, m) for k, m in zip(places, by)), job))
    return out


def reach(text):
    """For the last and the first hint of a word: the glyphs from it to the word's edge, those from the next hint in, where the
    hint is among them, how far it sticks out, and its room to move inward."""
    line = drawn(text + "|")
    end, line = line[-1][1] - drawn("|")[0][1], line[:-1]
    at = [n for n, g in enumerate(line) if g[0].startswith(MARK)]
    if not at:
        return None
    glyphs, last, first = tuple(g for g, _, _ in line), at[-1], at[0]
    room = [min(FAR, line[m][1] - line[n][2] - NEAR) for n, m in zip(at, at[1:])] or [FAR]
    inner, outer = at[-2] if room[-1] < FAR else last, at[1] if room[0] < FAR else first
    return (glyphs[last - 1 :], glyphs[inner - 1 :], last - inner + 1, line[last][2] - end, room[-1]), (glyphs[: first + 1], glyphs[: outer + 1], first, -line[first][1], room[0])


def apart(path):
    """Moves for the last hint of one word and the first of the next, where the space, hyphen or comma between them is too narrow.

    Most pairs need only the letters around the gap. Among common words, a pair gets its own rule where that is not enough.
    """
    words = [w for w in list(load()[0])[:60000] if w not in AMBIGUOUS]
    usual, exact = ({}, {}), ({}, {})
    with multiprocessing.Pool(8, start, (path,)) as pool:
        for n, found in enumerate(pool.imap(reach, [t for w in words for t in (w, w.capitalize())], 1000)):
            for side, (short, long, place, out, room) in enumerate(found or ()):
                usual[side].setdefault(short, []).append(out)
                if n < 2 * COMMON:
                    exact[side].setdefault(long, (short, place, out, room))
    usual = [{run: statistics.mode(outs) for run, outs in side.items()} for side in usual]
    start(path)
    moves = {}
    for name, text in BETWEEN.items():
        wide = min(drawn(c + text + "|")[-1][1] - drawn(c + "|")[-1][1] for c in "yr")
        lack = lambda a, b: a + b + CLEAR_WORDS - wide
        tails, heads = ([(run, out) for run, out in sorted(side.items()) if lack(out, max(other.values())) > 0] for side, other in (usual, usual[::-1]))
        half = {(tail, head): lack(a, b) / 2 for tail, a in tails for head, b in heads if lack(a, b) > 0}
        moves |= {(*tail, *name, *head): ((1, -round(x)), (len(tail) + len(name) + len(head) - 1, round(x))) for (tail, head), x in half.items()}
        most = [max(out for _, _, out, _ in side.values()) for side in exact]
        tails, heads = ([(run, *x) for run, x in sorted(side.items()) if lack(x[2], other) > 0] for side, other in zip(exact, most[::-1]))
        for tail, near, back, a, left in tails:
            for head, far, place, b, right in heads:
                x, need = half.get((near, far), 0), lack(a, b)
                if need - 2 * x > CLEAR_WORDS - NEAR or x > min(left, right):
                    one = min(left, max(need / 2, need - right, 0))
                    moves[(*tail, *name, *head)] = (back, -round(one)), (len(tail) + len(name) + place, round(max(0, min(right, need - one))))
    print(f"{len(moves)} pairs of word ends with hints too close")
    return sorted(moves.items(), key=lambda x: (-len(x[0]), x[0]))


def shifts(path, missed=(), done=False):
    """Rules for every crowded run, plus whole-word rules for words where a shorter rule got in the way, and the words found.

    A font whose hints were already moved is `done`: there only the smallest gap we allow counts as crowded.
    """
    known = [w for w in load()[0] if w not in AMBIGUOUS]
    known += sorted({w + "'s" for w in known[:60000] if "'" not in w} - set(known))
    jobs = [(t, None, False) for w in known for t in (w, w.capitalize())] + [(t, {f"ss0{n}": True}, False) for w in sorted(AMBIGUOUS) for n in (1, 2, 3) for t in (w, w.capitalize())]
    found, words = {}, []
    with multiprocessing.Pool(8, start, (path, (1, *CLOSER)[-1:] if done else (1, *CLOSER))) as pool:
        for some in pool.imap(crowded, jobs + [(t, f, True) for t, f, _ in missed], 1000):
            for run, moves, job in some:
                if job[2]:
                    found[run] = moves, job[0]
                found.setdefault(run, (moves, job[0]))
                words.append(job)
    far = sorted(((max(abs(m) for _, m in moves), text) for moves, text in found.values()), reverse=True)
    print(f"{len(found)} crowded runs in {len(words)} words; furthest moves", far[:10])
    return [(run, moves) for run, (moves, _) in sorted(found.items(), key=lambda x: (-len(x[0]), x[0]))], words

