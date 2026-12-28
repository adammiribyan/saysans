"""Words spelled one way and said two ways: learn when a neighboring word settles the reading, from labeled sentences.

Each neighbor is one of a few kinds of clue (S 'they', M 'can', T 'to', N 'the', P 'have', B 'was', V and N learned).
Q is a word such as 'did' or 'us' that both kinds of reading can follow: only a verb's own object after the word settles it.
The font marks a word only when a clue is there and makes one reading very likely. With no clue the word stays plain,
which also covers a neighbor lost at a line end.
"""

import collections
import csv
import json
import math
import re

import ipa
import uk
from words import DATA, OUT, hang, load

SOURCE = DATA / "homographs" / "data"
AMBIGUOUS = {p.stem for p in (SOURCE / "train").glob("*.tsv")}
FIXED = {
    "P": "have has had having i've we've you've they've",
    "B": "is are am was were be been being gets got isn't aren't wasn't weren't i'm you're we're they're he's she's it's",
    "T": "to",
    "M": "will can could would should cannot may might must shall don't doesn't didn't won't can't couldn't wouldn't shouldn't i'll you'll we'll they'll he'll she'll it'll let's please",
    "S": "i you we they who never always often usually",
    "N": "a an the my your his our their its",
    "Q": "not most me us him them anyone landlord do does did i'd you'd he'd she'd we'd they'd",
}
FIXED = {k: ws.split() for k, ws in FIXED.items()}
AFTER = {"V": "it them him us me myself yourself himself herself themselves".split()}
GRAMMAR = {("read", "P"): "read_past", ("read", "B"): "read_past", ("read", "M"): "read_present", ("read", "T"): "read_present", ("wound", "B"): "wound_vrb", ("content", "B"): "content_adj-nou-vrb"}
PREDICATE = set("close live perfect present separate appropriate moderate deliberate abstract content".split())
REPAIRED = {"abuses_vrb": "AX B Y UW1 Z AX Z", "moderate_vrb": "M AA1 D XR EY T", "approximate_vrb": "AX P R AA1 K S AX M EY T"}
RARE = {"row_2", "jesus_es", "affect_nou-psy", "lead_nou", "minute_adj", "rodeo_geo"}
UNSETTLED = {("close", "T", "0"), ("live", "T", "0"), ("live", "V", "0"), ("wound", "P", "0"), ("wound", "V", "0"), ("wound", "B", "0"), ("separate", "T", "0"), ("content", "B", "0"), ("sow", "0", "N"), ("wind", "T", "0")}
SURE, POOLED = 0.94, 5
LOOSE = {"this", "all"}
PARTICIPLES = {"wound", "learned"}
IPA = {"æ": "AE", "ɪ": "IH", "ʌ": "AH", "ə": "AX", "ɛ": "EH", "ɚ": "ER", "ɑː": "AA", "ɑ": "AA", "ɔː": "AO", "ɔ": "AO", "iː": "IY", "i": "IY", "uː": "UW", "ʊ": "UH", "eɪ": "EY", "aɪ": "AY", "aʊ": "AW", "oʊ": "OW", "ɔɪ": "OY", "ʤ": "JH", "ʧ": "CH", "ʃ": "SH", "ʒ": "ZH", "θ": "TH", "ð": "DH", "ŋ": "NG", "ɹ": "R", "r": "R", "j": "Y", "ɡ": "G", "g": "G", "h": "HH"} | {c: c.upper() for c in "bdfklmnpstvwz"}
VOWEL = set("AE IH AH AX EH ER AA AO IY UW UH EY AY AW OW OY".split())


def arpa(ipa):
    """Turn the data's pronunciations into the sound names used everywhere else here."""
    out, loud, i = [], False, 0
    while i < len(ipa):
        for n in (2, 1):
            s = IPA.get(ipa[i : i + n])
            if s:
                break
        if s:
            if s in VOWEL:
                s = s + "1" if loud else {"ER": "XR", "IH": "IX"}.get(s, s)
                loud = False
            out.append(s)
            i += n
        else:
            loud = loud or ipa[i] == "'"
            i += 1
    return tuple(out) if sum(s.rstrip("1") in VOWEL | {"XR", "IX"} for s in out) > 1 else tuple(s.rstrip("1") for s in out)


def readings():
    """Every reading of every such word, as sounds."""
    out = collections.defaultdict(dict)
    with open(SOURCE / "wordids.tsv", newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f, delimiter="\t"):
            out[row["homograph"]][row["wordid"]] = tuple(REPAIRED[row["wordid"]].split()) if row["wordid"] in REPAIRED else arpa(row["pronunciation"])
    return out


def around(left, right):
    """The word before and the word after, empty when punctuation or an edge comes between."""
    found = re.search(r"(?:^|[^\w’'/-])([A-Za-z]+(?:[’'][a-z]+)?) $", " " + left), re.match(r" ([A-Za-z]+(?:[’'][a-z]+)?)(?![\w’'/-])", right)
    return tuple(m.group(1).lower().replace("’", "'") if m else "" for m in found)


def written():
    """The same facts from the sentences that GPT and Gemini wrote for us, 14 for each reading from each model."""
    for path in sorted((DATA / "sentences").glob("*.tsv")):
        for line in path.read_text(encoding="utf-8").splitlines():
            word, reading, text = line.split("\t")
            found = re.search(rf"(?<![A-Za-z]){word}(?![A-Za-z])", text, re.I)
            yield word, reading, *around(text[: found.start()], text[found.end() :])


def same(text):
    return re.sub(r"[^a-z]+", " ", text.lower()).strip()


def sentences(part):
    """Word, correct reading, the word before and the word after, from Google's labeled Wikipedia sentences.

    A few sentences are in both of Google's parts. We leave those out of the training part.
    """
    tests = set()
    if part == "train":
        for path in (SOURCE / "eval").glob("*.tsv"):
            with open(path, newline="", encoding="utf-8") as f:
                tests |= {same(row["sentence"]) for row in csv.DictReader(f, delimiter="\t")}
    for path in sorted((SOURCE / part).glob("*.tsv")):
        with open(path, newline="", encoding="utf-8") as f:
            for row in csv.DictReader(f, delimiter="\t"):
                if same(row["sentence"]) in tests:
                    continue
                raw = row["sentence"].encode()
                yield row["homograph"], row["wordid"], *around(raw[: int(row["start"])].decode(), raw[int(row["end"]) :].decode())


def learn_clues(data):
    """Neighboring words that almost always go with a verb, or almost never do, across all the words at once.

    'This' and 'all' after a word prove little: 'the estimate this morning' has a noun. So do 'not' and 'us' before it: 'rain, not
    wind' and 'cost us lives' have nouns, 'do not wind it' and 'let us record' have verbs. 'Does' can start a question
    ('does live music start'), and 'she'd read' may mean 'had' or 'would'. A single person
    never comes right before a plain verb, so 'the landlord contract' has a noun.
    """
    typed = {h for h, rs in readings().items() if len(rs) == 2 and sum(r.endswith("_vrb") for r in rs) == 1}
    clues = []
    for side in (2, 3):
        count, spread = collections.defaultdict(lambda: [0, 0]), collections.defaultdict(set)
        for row in data:
            if row[0] in typed and row[side]:
                count[row[side]][row[1].endswith("_vrb")] += 1
                spread[row[side]].add(row[0])
        kinds = {w: "NV"[v > n] for w, (n, v) in count.items() if w not in (FIXED["Q"] if side == 2 else LOOSE) and n + v >= 5 and len(spread[w]) >= 4 and (max(n, v) + 0.5) / (n + v + 1) >= 0.93}
        kinds |= {w: k for k, ws in (FIXED if side == 2 else AFTER).items() for w in ws}
        clues.append(kinds)
    return clues, typed


def impossible(word, reading, clue):
    """A verb cannot follow every clue: nobody says 'is record', 'has produce', 'they lives' or 'the wind' for turning."""
    return reading.endswith("_vrb") and (clue == "N" or clue in "BP" and word not in PARTICIPLES or clue in "MTS" and word.endswith("s") and not word.endswith("ss"))


def decide(data, clues, typed, sure=SURE):
    """For each word and each pair of clues, the reading that is likely enough to show, if any.

    How often a clue goes with a reading comes from the word's own sentences, topped up with what noun-verb pairs do in
    general. A reading that is rare in the training text is not held against it much, since everyday text is different.
    """
    kinds = ("0VSMTNPBQ", "0VN")
    seen, size, pool, whole = collections.Counter(), collections.Counter(), collections.Counter(), collections.Counter()
    for h, r, *near in data:
        size[h, r] += 1
        verb = r.endswith("_vrb") if h in typed else None
        whole[verb] += 1
        whole["all"] += 1
        for side in (0, 1):
            k = clues[side].get(near[side], "0")
            seen[h, r, side, k] += 1
            pool[verb, side, k] += 1
            pool["all", side, k] += 1
    out, known = {}, readings()
    for h in sorted({row[0] for row in data}):
        rs = sorted(known[h])

        def fits(r, side, k):
            certain = GRAMMAR.get((h, k)) if side == 0 else None
            if certain:
                return 0.97 if r == certain else 0.03
            group = r.endswith("_vrb") if h in typed else "all"
            return (seen[h, r, side, k] + POOLED * pool[group, side, k] / whole[group]) / (size[h, r] + POOLED)

        for a in kinds[0]:
            for b in kinds[1]:
                if a == b == "0" or a == "Q" and b != "V" or (h, a, b) in UNSETTLED or (a in "SV" and b != "V" and h in PREDICATE):
                    continue
                p = {r: math.sqrt(size[h, r] + 1) for r in rs}
                for side, k in ((0, a), (1, b)):
                    if k != "0" and not (side == 0 and k in "SV" and h in PREDICATE):
                        p = {r: x * fits(r, side, k) for r, x in p.items()}
                r = max(p, key=p.get)
                if p[r] / sum(p.values()) >= sure and r not in RARE and not impossible(h, r, a):
                    out[h, a, b] = r
    return out


def test(table, clues, part="eval"):
    rows = list(sentences(part))
    got = [(table.get((h, clues[0].get(a, "0"), clues[1].get(b, "0"))), r, h, a, b) for h, r, a, b in rows]
    shown = [g for g in got if g[0]]
    return rows, shown, [g for g in shown if g[0] != g[1]]


def main():
    if uk.MODE:
        # The labeled readings are American, so for now every two-way word stays plain.
        json.dump({"clues": [{}, {}], "table": [], "paths": {}, "also": sorted(h + end for h in AMBIGUOUS for end in ("s", "'s"))}, open(OUT / "homographs.json", "w"))
        return
    data = [*sentences("train"), *written()]
    clues, typed = learn_clues(data)
    table = decide(data, clues, typed)
    rows, shown, wrong = test(table, clues)
    common = {h: collections.Counter(r for x, r, _, _ in data if x == h).most_common(1)[0][0] for h in AMBIGUOUS}
    print(f"test sentences {len(rows)}: shows a reading in {len(shown) / len(rows):.0%}, right in {1 - len(wrong) / len(shown):.1%} of those; always guessing the commoner reading is right in {sum(common[h] == r for h, r, _, _ in rows) / len(rows):.1%}")
    ids = readings()
    first, _, _, letter_table = load()
    paths = {f"{h}|{r}": hang(h, s, *letter_table) for h, rs in ids.items() for r, s in rs.items()}
    if ipa.MODE:
        paths = {k: ipa.tuned(k.split("|")[0], p) for k, p in paths.items()}
    also = sorted(h + end for h in typed | {"lead"} for end in ("s", "'s") if h != "dove" and h + end in first and h + end not in AMBIGUOUS)
    json.dump({"clues": clues, "table": [[*k, v] for k, v in table.items()], "paths": paths, "also": also}, open(OUT / "homographs.json", "w"))


if __name__ == "__main__":
    main()
