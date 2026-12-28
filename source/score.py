"""Compare the finished font with labeled readings and dictionary entries, through HarfBuzz, the engine Chrome uses.

`uv run source/score.py` prints two exams. Two-way words in everyday sentences: right, wrong or left plain. Then the marks
on words with a reference reading in the Wikipedia test sentences. The font learned from the same dictionary, so the second
exam finds slips in the build. It does not measure how often a reader will meet a mistake.
"""

import collections
import csv
import json
import re

import ipa
import uharfbuzz as hb
import uk
from homographs import AMBIGUOUS, SOURCE, readings
from marks import looks, respell
from settle import MARK
from words import DATA, OUT, ROOT, hang, load

WORD = re.compile(r"[A-Za-z]+(?:[’'][A-Za-z]+)*")
FONT = ROOT / "fonts" / ("SaySansIPA.ttf" if ipa.MODE else "SaySansUK.ttf" if uk.MODE else "SaySans.ttf")
NAMED = {"read": ("read_past", "read_present"), "close": ("close_adj-nou", "close_vrb"), "lead": ("lead_nou", "lead_nou-vrb"), "content": ("content_nou", "content_adj-nou-vrb"), "minute": ("minute", "minute_adj"), "learned": ("learned_vrb", "learned_adj"), "tear": ("tear_nou", "tear_vrb"), "bow": ("bow_nou-knot", "bow_nou-ship"), "wound": ("wound_nou-vrb", "wound_vrb"), "bass": ("bass", "bass_corp"), "row": ("row_1", "row_2"), "sow": ("sow", "sow_nou"), "dove": ("dove", "dove_vrb"), "polish": ("polish", "polish_geo")}


def opened(path=FONT):
    return hb.Font(hb.Face(hb.Blob.from_file_path(str(path))))


def drawn(font, text):
    """For each character: its hint, and whether it is gray or bold."""
    buf = hb.Buffer()
    buf.add_str(text)
    buf.guess_segment_properties()
    hb.shape(font, buf)
    out = collections.defaultdict(lambda: ["", ""])
    for i in buf.glyph_infos:
        name = font.glyph_to_string(i.codepoint)
        if name.startswith(MARK):
            out[i.cluster][0] += name[len(MARK) :].replace("er", "er" if ipa.MODE else "ur")
        elif re.fullmatch(r"[A-Za-z]\..*", name):
            out[i.cluster][1] = "grey" if "grey" in name else "strong" if "strong" in name else ""
    return out


def kinds(font, text):
    """Which drawing each character uses: '' for plain, or grey, strong, team, teamstrong and still."""
    buf = hb.Buffer()
    buf.add_str(text)
    buf.guess_segment_properties()
    hb.shape(font, buf)
    names = [(i.cluster, font.glyph_to_string(i.codepoint)) for i in buf.glyph_infos]
    found = {at: name.partition(".")[2] for at, name in names if not name.startswith(MARK)}
    return [found.get(i, "") for i in range(len(text))]


def stressed(p, i):
    """Whether this letter carries the stress, alone or as a silent partner in a team such as the ee of 'between' or the ear of 'early'."""
    ahead = next((x for x in p[i:] if x), ())
    if not p[i] and ahead[:1] == ("ER1",):
        return True
    while i > 0 and not p[i]:
        i -= 1
    return any(s[-1] == "1" for s in p[i])


def judge(got, at, size, paths):
    """Marks seen on one word, and the kinds of mistake under the accepted reading that forgives most."""
    best, seen = None, collections.Counter()
    for i in range(size):
        label, kind = got.get(at + i, ("", ""))
        seen["label"] += bool(label)
        seen[kind] += bool(kind)
    for p in paths:
        spoken, p = [bool(x) for x in p], [() if x == ("~",) else x for x in p]
        want = [respell(x) if x else "" for x in p]
        bad = collections.Counter()
        for i in range(size):
            label, kind = got.get(at + i, ("", ""))
            if label and label != want[i]:
                bad["place" if label in want[max(0, i - 1) : i + 2] else "sound"] += 1
            bad["grey"] += kind == "grey" and spoken[i]
            bad["bold"] += kind == "strong" and not stressed(p, i)
        if best is None or sum(bad.values()) < sum(best.values()):
            best = bad
    return seen, best


def whole(word, font, text, at, path):
    """Whether every sound that needs a symbol has one, the stress is on its vowel, and silent letters are gray. The IPA font marks a word in full or not at all."""
    got, drawing = drawn(font, text), kinds(font, text)[at : at + len(word)]
    want, have = [looks(c, x)[1] or "" for c, x in zip(word, path)], [got.get(at + i, ("", "")) for i in range(len(word))]
    hidden = all(c == "'" or (kind in ("", "strong") if x and x != ("~",) else kind in ("grey", "team", "teamstrong")) for c, x, kind in zip(word, path, drawing))
    return want == [label for label, _ in have] and any(s[-1] == "1" for x in path for s in x) == any("strong" in k for k in drawing) and hidden and not sum(judge(got, at, len(word), [path])[1].values())


def meanings():
    """The reading behind each A and B in the word list given to the writers."""
    ids, out = readings(), {}
    for line in (DATA / "everyday" / "words.tsv").read_text(encoding="utf-8").splitlines():
        w, *sides = line.split("\t")
        for side, text, n in zip("AB", sides, (0, 1)):
            hits = [NAMED[w][n]] if w in NAMED else [r for r in ids[w] if r.endswith("_vrb") == text.startswith("verb")]
            if len(hits) != 1 or hits[0] not in ids[w]:
                raise ValueError(f"no single reading for {w} {side}")
            out[w, side] = hits[0]
    return out


def spoken(word, sounds, table):
    """One reading of a two-way word, letter by letter, in the notation of the font being checked."""
    path = hang(word, sounds, *table)
    return ipa.tuned(word, path) if ipa.MODE and path else path


def everyday(name, font):
    """Two-way words in one writer's sentences. A word counts as answered only when its marks fit one reading and not the other."""
    known, ids, table, tally, wrong = meanings(), readings(), load()[3], collections.Counter(right=0, wrong=0, plain=0), []
    for line in (DATA / "everyday" / f"{name}.tsv").read_text(encoding="utf-8").splitlines():
        cells = line.strip().split("\t")
        found = [m for m in WORD.finditer(cells[-1]) if m[0].lower() == cells[0]] if len(cells) == 3 else []
        if len(found) != 1 or (cells[0], cells[1]) not in known:
            raise ValueError(f"cannot use this line of {name}.tsv: {line}")
        word, truth, at = cells[0], known[cells[0], cells[1]], found[0].start()
        got = drawn(font, cells[2])
        paths = {r: spoken(word, s, table) for r, s in ids[word].items()}
        seen, bad = judge(got, at, len(word), [paths[truth]])
        if not sum(seen.values()):
            tally["plain"] += 1
        elif sum(bad.values()) or ipa.MODE and not whole(word, font, cells[2], at, paths[truth]):
            tally["wrong"] += 1
            wrong.append(f"{truth}: {cells[2]}")
        else:
            clear = all(sum(judge(got, at, len(word), [p])[1].values()) for r, p in paths.items() if r != truth)
            tally["right" if clear else "plain"] += 1
    return dict(tally), wrong


def running(font):
    """Check marks on words with a reference reading. In the IPA font a marked word must also be marked in full, and listed words left plain are counted."""
    known = set(json.load(open(OUT / "known.json"))) if ipa.MODE else set()
    first, every, _, table = load()
    ids, tally, samples = readings(), collections.Counter(wrong=0), collections.Counter()
    for path in sorted((SOURCE / "eval").glob("*.tsv")):
        with open(path, newline="", encoding="utf-8") as f:
            rows = list(csv.DictReader(f, delimiter="\t"))
        for row in rows:
            raw = row["sentence"].encode()
            text, place = raw.decode(), len(raw[: int(row["start"])].decode())
            got = drawn(font, text)
            for m in WORD.finditer(text):
                w = m[0].lower().replace("’", "'")
                tally["words"] += 1
                if m.start() == place and w in AMBIGUOUS:
                    paths = [spoken(w, ids[w][row["wordid"]], table) or ()]
                else:
                    paths = [] if w in AMBIGUOUS or w not in first else [first[w], *every[w]]
                paths = [p for p in paths if len(p) == len(w)]
                if not paths:
                    tally["not scored"] += 1
                    continue
                seen, bad = judge(got, m.start(), len(w), paths)
                tally["marked"] += bool(sum(seen.values()))
                shown = sum(seen.values())
                tally["listed but plain"] += w in known and not shown
                if sum(bad.values()) or ipa.MODE and shown and not any(whole(w, font, text, m.start(), p) for p in paths):
                    tally["wrong"] += 1
                    samples[w] += 1
    return dict(tally), samples


if __name__ == "__main__":
    font = opened()
    for name in ("codex", "gemini"):
        tally, wrong = everyday(name, font)
        print(name, tally, *wrong, sep="\n  ")
    tally, samples = running(font)
    print("running text", tally, f"{tally.get('wrong', 0)} mismatches in {tally['marked']:,} marked words checked", samples.most_common(20), sep="\n  ")
