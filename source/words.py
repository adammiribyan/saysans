"""Every usable word in CMUdict and a few it lacks, with each of its sounds hung on the letter that spells it.

Letters may only carry sounds they can plausibly spell, so 'walked' puts t on the d and 'nation' puts sh on the t.
"""

import collections
import math
import multiprocessing
import os
import pathlib
import pickle
import random
import re

import ipa
import uk
from wordfreq import top_n_list, word_frequency

ROOT = pathlib.Path(__file__).resolve().parent.parent
DATA, OUT = ROOT / "data", ROOT / "build" / os.environ.get("SAY", "")
CACHE = OUT / "words.pkl"
WEAK = {"AH": "AX", "ER": "XR", "IH": "IX"}
STRONG = {v: k for k, v in WEAK.items()}
VOWELS = "aeiouy"
ENDINGS = {(c, (v, s)) for c, s in (("s", "Z"), ("d", "D"), ("v", "V")) for v in ("AX", "IX", "AH", "IH")}
OWN_BEAT = re.compile("(?<=[sxz])'s$|(?<=[cs]h)'s$|(?<=[cgsxz]e)'s$|(?<=[cs]he)'s$|(?<=[td])'d$|(?<=[^aeiouy])'ve$")
SEAM = re.compile("(?<=wher)eas$|e(over|after|apple|upon|ups?|outs?|abouts?|arms?|owners?|off)$")
VOICED = {"AA", "AE", "AH", "AO", "AW", "AY", "EH", "ER", "EY", "IH", "IY", "OW", "OY", "UH", "UW", "AX", "IX", "XR", "OG", "EA"}
SPELLS = dict(b="B", c="K S CH SH", d="D T JH", f="F V", g="G JH ZH F K", h="HH", j="JH HH Y ZH", k="K", l="L", m="M", n="N NG", p="P F", q="K", r="R ER XR", s="S Z SH ZH", t="T CH SH TH DH D ZH", v="V F", w="W V", x="K+S G+Z Z K K+SH G+ZH", y="Y", z="Z S T+S ZH", a="", e="", i="Y", o="W+AH W+AA W", u="W Y+UW Y+AX Y+UH Y+ER Y+XR Y")
REPAIRED = {"usually": "Y UW1 ZH AH0 L IY0", "casually": "K AE1 ZH AH0 L IY0", "eventually": "IH0 V EH1 N CH AH0 L IY0", "usual": "Y UW1 ZH UW0 AH0 L", "unusual": "AH0 N Y UW1 ZH UW0 AH0 L", "visual": "V IH1 ZH UW0 AH0 L", "casual": "K AE1 ZH UW0 AH0 L", "actual": "AE1 K CH UW0 AH0 L", "individual": "IH2 N D AH0 V IH1 JH UW0 AH0 L", "individuals": "IH2 N D AH0 V IH1 JH UW0 AH0 L Z", "individual's": "IH2 N D AH0 V IH1 JH UW0 AH0 L Z", "casualty": "K AE1 ZH AH0 L T IY0", "casualties": "K AE1 ZH AH0 L T IY0 Z", "really": "R IY1 L IY0", "thirty": "TH ER1 T IY0", "february": "F EH1 B R UW0 EH2 R IY0", "glasgow": "G L AE1 S G OW0", "insignificant": "IH2 N S IH0 G N IH1 F IH0 K AH0 N T", "neuronal": "N UH1 R AH0 N AH0 L", "mishap": "M IH1 S HH AE2 P", "strength": "S T R EH1 NG TH", "genuine": "JH EH1 N Y UW0 IH0 N", "genuinely": "JH EH1 N Y UW0 IH0 N L IY0", "lipid": "L IH1 P IH0 D", "imam": "IH0 M AA1 M", "aux": "AO1 K S", "eczema": "EH1 K S AH0 M AH0", "whey": "W EY1", "earths": "ER1 TH S", "earthy": "ER1 TH IY0", "fey": "F EY1", "menopause": "M EH1 N AH0 P AO2 Z", "brodie": "B R OW1 D IY0", "genitalia": "JH EH2 N AH0 T EY1 L Y AH0", "barre": "B AA1 R", "heterogeneous": "HH EH2 T ER0 AH0 JH IY1 N IY0 AH0 S", "dolce": "D OW1 L CH EY0", "inexplicable": "IH2 N IH0 K S P L IH1 K AH0 B AH0 L", "doable": "D UW1 AH0 B AH0 L", "terrorists": "T EH1 R ER0 IH0 S T S", "outta": "AW1 T AH0", "shoemaker": "SH UW1 M EY2 K ER0", "atheism": "EY1 TH IY0 IH2 Z AH0 M", "rainforest": "R EY1 N F AO2 R AH0 S T", "bae": "B EY1", "ow": "AW1", "misogyny": "M IH0 S AA1 JH AH0 N IY0", "coli": "K OW1 L AY0", "hehe": "HH IY1 HH IY0", "governmental": "G AH2 V ER0 M EH1 N T AH0 L"}
TWINS = (("isation", "ization"), ("is(e|ed|es|er|ers|ing|able)$", r"iz\1"), ("ys(e|ed|er|ers|ing)$", r"yz\1"), ("our", "or"), ("tre(s|d|)$", r"ter\1"), ("bre$", "ber"), ("ence(s|less|)$", r"ense\1"), ("ll(ed|ing|or|ors|er|ers|ery)$", r"l\1"), ("ogramme", "ogram"), ("mould", "mold"), ("sceptic", "skeptic"), ("artefact", "artifact"), ("geing$", "ging"), ("ilful", "illful"), ("lment", "llment"), ("^paed", "ped"), ("haem", "hem"), ("oeuvre", "euver"), ("sulph", "sulf"), ("yogh", "yog"), ("pyjama", "pajama"), ("jewellery", "jewelry"), ("plough", "plow"), ("cheque", "check"), ("grey", "gray"), ("orthopaed", "orthoped"), ("encyclopaed", "encycloped"), ("oestr", "estr"), ("foet", "fet"), ("moustache", "mustache"), ("enrol$", "enroll"))
STRANGERS = set("abour beltre bourges bourton castres chambre courbet courtin douro floury fourie lettre lettres mise mouret nour noura novembre ouran outre pilled sence sobre tilled toure votre youre".split())
if uk.MODE:
    SPELLS |= dict(r="R", o="W+AH W+AA W+OG W+AY W", u=SPELLS["u"] + " Y+AO")
SPELLS = {c: {tuple(x.split("+")) for x in s.split()} for c, s in SPELLS.items()}


def base(s):
    return s.rstrip("1")


def plain(p):
    """Sounds only, without stress or the separate names for weak vowels."""
    return tuple(STRONG.get(base(s), base(s)) for s in p)


def marked(p):
    """Keep stress only where it helps: the first main stress of a longer word, and the weak 'uh', 'er' and 'i'."""
    several, main = sum(s[-1].isdigit() for s in p) > 1, next((n for n, s in enumerate(p) if s[-1] == "1"), None)
    return tuple(WEAK.get(s[:-1], s[:-1]) if s[-1] == "0" else s[:-1] + "1" * (several and n == main) if s[-1].isdigit() else s for n, s in enumerate(p))


def cost(c, sounds, before):
    """How odd it is for this letter to carry these sounds, on a log scale; 0 is normal."""
    s = tuple(base(x) for x in sounds)
    if before.endswith("'") and (c, s) in ENDINGS:
        return 0
    if s == ("~",):
        return 0
    if not s:
        return -8 if c == "y" and not before else 0
    if c in VOWELS and len(s) == 1 and s[0] in VOICED:
        return -2 if s[0] in ("XR", "ER") and c != "o" and not uk.MODE else 0
    if s in SPELLS[c]:
        return 0
    if c in "lmn" and s[0] == "AX" and s[1:] in SPELLS[c]:
        return -3
    if c == "e" and s == ("Y", "UW"):
        return -1
    return -14


def decode(w, sounds, prob, total):
    """The likeliest way to share the sounds out among the letters."""
    best = {0: (0.0, ())}
    for i, c in enumerate(w):
        after = {}
        for j, (score, path) in best.items():
            for k in (0, 1, 2):
                if j + k <= len(sounds):
                    seg = sounds[j : j + k]
                    s = score + math.log(prob.get((c, plain(seg)), 0.01 if k == 0 else 1e-3) / (total[c] + 1)) + cost(c, seg, w[:i])
                    if j + k not in after or s > after[j + k][0]:
                        after[j + k] = s, path + (seg,)
        best = after
    return tidy(w, best[len(sounds)][1]) if len(sounds) in best else None


def tidy(w, path):
    """Hang a shared sound on the first letter of a vowel team or a double consonant, and on the first e of 'fewer' or 'weighed'."""
    path, seam = [tuple(x) for x in path], SEAM.search(w)
    for i, c in enumerate(w):
        j = w.find(c, i + 1)
        if c in "aeo" and j > i + 1 and not any(path[i:j]) and any(base(x) in VOICED for x in path[j]):
            path[i], path[j] = path[j], ()
    for i in range(len(w) - 2, -1, -1):
        a, b = path[i], path[i + 1]
        if seam and i == seam.start():
            continue
        team = w[i] in "aeio" and w[i + 1] in "aeiouyw" and b and base(b[0]) in VOICED
        soft = b and base(b[0]) == "AX" and i and w[i] in "ie" and w[i - 1] in "tcsgx"
        if not a and ((team and not soft) or (b and w[i] == w[i + 1] and w[i] not in VOWELS)):
            path[i], path[i + 1] = b, ()
        elif i and a == ("AX",) and not b and w[i] in "ie" and w[i + 1] in "aeou" and path[i - 1][-1:] in (("SH",), ("ZH",), ("CH",), ("JH",)):
            path[i], path[i + 1] = (), a
    return path


def near(w, path):
    """Write the vowel of 'near' and 'here' as ee, the way learner dictionaries do; CMUdict writes it as a short i.

    A letter that is silent only because its neighbor speaks for both (the e of 'her', the h of 'she', the i of 'nation')
    gets '~', so that it is never greyed out as if it could be skipped.
    """
    path = [tuple(x) for x in path]
    for i, c in enumerate(w):
        after = next((x for x in path[i + 1 :] if x), ())
        if (c == "e" or c == "i" and w[i + 1 : i + 2] == "e") and path[i] and path[i][0] in ("IH", "IH1") and after[:1] == ("R",):
            path[i] = (path[i][0].replace("IH", "IY"),)
        if path[i] or c == "'":
            continue
        back, ahead = path[i - 1][-1:] if i else (), path[i + 1 : i + 2]
        if c == "h" and w[i - 1 : i] in tuple("cstpg") and back in (("CH",), ("SH",), ("TH",), ("DH",), ("F",)):
            path[i] = ("~",)
        elif c in "ie" and w[i + 1 : i + 2] in tuple("aoue") and ahead[0] and back in (("SH",), ("ZH",), ("CH",), ("JH",)):
            path[i] = ("~",)
    for i in range(len(w) - 1, 0, -1):
        if w[i] == "r" and path[i][:1] in (("ER",), ("ER1",), ("XR",)):
            while i and w[i - 1] in VOWELS and not path[i - 1]:
                i -= 1
                path[i] = ("~",)
    return path


def hang(w, sounds, prob, total):
    """Sounds per character, leaving apostrophes silent. The endings of "church's", "that'd" and "would've" have a beat of their own."""
    if (end := OWN_BEAT.search(w)) and (w[end.start() + 1], tuple(base(x) for x in sounds[-2:])) in ENDINGS:
        stem = hang(w[: end.start()], sounds[:-2], prob, total)
        return stem and [*stem, (), ("AX" if end[0] == "'ve" else "IX", sounds[-1]), *[()] * (len(end[0]) - 2)]
    path = decode(w.replace("'", ""), sounds, prob, total)
    if path is None:
        return None
    it = iter(path)
    path = near(w, [() if c == "'" else next(it) for c in w])
    return uk.settled(w, path) if uk.MODE else path


def learn_table(pairs, rounds=5):
    """Expectation-maximisation with best paths: which letters spell which sounds, and how often."""
    prob = collections.defaultdict(lambda: 1e-4)
    for w, p in pairs:
        for c in w:
            for s in plain(p):
                prob[c, (s,)] += 1
    for _ in range(rounds):
        total, counts = collections.Counter(), collections.Counter()
        for (c, _), v in prob.items():
            total[c] += v
        for w, p in pairs:
            path = decode(w, p, prob, total)
            if path:
                counts.update((c, plain(s)) for c, s in zip(w, path))
        prob = counts
    total = collections.Counter()
    for (c, _), v in prob.items():
        total[c] += v
    return dict(prob), total


def dictionary():
    """Every word in CMUdict with its listed pronunciations, in order."""
    out = {}
    for line in (DATA / "cmudict" / "cmudict.dict").read_text(encoding="utf-8").splitlines():
        word, *sounds = line.split("#")[0].split()
        out.setdefault(re.sub(r"\(\d+\)$", "", word), []).append(sounds)
    return out


def twin(w, known):
    """The American spelling of a British word the dictionary lacks: 'flavour' is said like 'flavor'."""
    for old, new in () if w in STRANGERS else TWINS:
        other = re.sub(old, new, w)
        if other != w and other in known:
            return other
    return None


def written():
    """Words that CMUdict lacks or has wrong: written by hand in `data/added.txt`, and settled by two blind AI models in `data/heard.txt`,
    or read alike by our own small net and both models in `data/net.txt`."""
    if uk.MODE:
        return uk.rows(DATA / "uk" / "added.txt")
    return {w: [sounds.split()] for name in ("net.txt", "heard.txt", "added.txt") for w, sounds in (line.split(" ", 1) for line in (DATA / name).read_text(encoding="utf-8").splitlines())}


def added(known):
    """The written words, and British spellings read like their American twins."""
    out = written()
    for w in top_n_list("en", 120000):
        if w not in known and w not in out and re.fullmatch("[a-z]+", w) and (other := twin(w, known)):
            out[w] = known[other]
    return out


def ending(sounds):
    """How 's sounds after these sounds: a beat of its own in "church's", s in "cat's", z in "dog's"."""
    last = sounds[-1].rstrip("012")
    return ["IH0", "Z"] if last in ("S", "Z", "SH", "ZH", "CH", "JH") else ["S"] if last in ("P", "T", "K", "F", "TH") else ["Z"]


def possessives(entries):
    """CMUdict lists "ghana's" apart from "ghana", often with other sounds. Say each one like its word instead."""
    skip = written().keys() | {p.stem + "'s" for p in (DATA / "homographs" / "data" / "train").glob("*.tsv")}
    return {w: [[*p, *ending(p)] for p in entries[w[:-2]]] for w in entries if w.endswith("'s") and w not in skip and w[:-2] in entries}


def listed(w, prons):
    """The first listed pronunciation, except that Monday to Sunday end in 'day' and 'our' keeps one beat."""
    short = [p for p in prons if (w.endswith("day") and p[-1].startswith("EY")) or (prons[0][-1] == "ER0" and p[:-1] == prons[0][:-1] and p[-1] == "R")]
    return (short or prons)[0]


def chosen(w, prons):
    """The listed pronunciation, except that in American 'caught' and 'bought' take the same vowel as 'taught' and 'thought' where both accents are given."""
    if not uk.MODE and re.search("au|aw|ough|al[klt]|o(ff|ss|ng|st|th|g)", w):
        same = [p for p in prons if [x.replace("AO", "AA") for x in p] == [x.replace("AO", "AA") for x in prons[0]]]
        prons = sorted(same, key=lambda p: -sum(x.startswith("AO") for x in p)) + prons
    return listed(w, prons)


def set_table(*table):
    global TABLE
    TABLE = table


def hang_all(job):
    w, prons = job
    return w, hang(w, marked(chosen(w, prons)), *TABLE), [x for x in (hang(w, marked(p), *TABLE) for p in prons) if x]


def load():
    """The words, with weak vowels written the way learner dictionaries do."""
    first, every, freq, table = stored()
    if uk.MODE:
        return first, every, freq, table
    if ipa.MODE:
        return *ipa.readied(first, every), freq, table
    return {w: ipa.smooth(w, p) for w, p in first.items()}, {w: [ipa.smooth(w, p) for p in ps] for w, ps in every.items()}, freq, table


def british():
    """Britfone without the words whose stress moves, plus the regular forms it lacks."""
    known, unsure = uk.dictionary(DATA)
    out = {w: ps for w, ps in known.items() if w not in unsure}
    more = [w for w in top_n_list("en", 100000) if re.fullmatch("[a-z]+('s)?", w)] + [w + "'s" for w in out if w.isalpha()]
    two_way = {p.stem for p in (DATA / "homographs" / "data" / "train").glob("*.tsv")}
    for w in more:
        if w not in known and (found := uk.derived(w, out)) and found[0] not in two_way:
            out[w] = found[1]
    return out


def stored():
    """Words from commonest to rarest: how to read each, every accepted reading, how common it is, and the letter table."""
    if CACHE.exists():
        return pickle.loads(CACHE.read_bytes())
    known = british() if uk.MODE else dictionary()
    entries = {w: ps for w, ps in (known if uk.MODE else known | added(known)).items() if re.fullmatch("[a-z]+('[a-z]+)?", w) and len(w) <= 30}
    if not uk.MODE:
        entries |= {w: [p.split()] for w, p in REPAIRED.items()} | written()
        entries |= possessives(entries)
    freq = {w: word_frequency(w, "en") for w in entries}
    ranked = sorted(entries, key=lambda w: (-freq[w], w))
    lesson = [w for w in ranked if w in known][:20000]
    table = learn_table([(w.replace("'", ""), marked(listed(w, entries[w]))) for w in lesson])
    first, every = {}, {}
    for w in ranked:
        every[w] = []
    with multiprocessing.Pool(8, set_table, table) as pool:
        for w, path, others in pool.imap(hang_all, [(w, entries[w]) for w in ranked], 1000):
            if path:
                first[w], every[w] = path, others
    CACHE.parent.mkdir(exist_ok=True)
    CACHE.write_bytes(pickle.dumps((first, every, freq, table)))
    return first, every, freq, table


def odd(w, path):
    """Abbreviations and the like, where a letter would have to carry a sound it cannot spell."""
    return any(c != "'" and not (uk.MODE and c == "r" and s == ("AX",)) and cost(c, s, w[:i]) < -5 for i, (c, s) in enumerate(zip(w, path)))


def initials(w, path):
    """Whether a word is an abbreviation or a name like McCoy, better left alone than sounded out."""
    return w in ("ui", "naacp") or odd(w, path) and (len(w.removesuffix("'s")) <= 4 or w[:2] == "mc" or w in ("jorge", "gmail", "nvidia"))


def split(first, freq, skip=()):
    """Fixed random groups for the rule experiments. The released font learns from all of them except the check group."""
    words = [w for w, p in first.items() if not odd(w, p) and w not in skip]
    common, rare = words[:40000], words[40000:]
    rng = random.Random(0)
    rng.shuffle(common)
    rng.shuffle(rare)
    return {"common": common[:3000], "rare": rare[:5000], "check": common[3000:7000] + rare[5000:12000], "tune": common[7000:8000] + rare[12000:13000], "train": common[8000:] + rare[13000:]}


if __name__ == "__main__":
    import sys
    import time

    began = time.time()
    first, every, freq, table = load()
    print(len(first), "words", f"{time.time() - began:.0f}s; no fit for", len(every) - len(first))
    for w in sys.argv[1:]:
        print(w, " ".join(c + "=" + ("+".join(s) or "-") for c, s in zip(w, first[w])))
