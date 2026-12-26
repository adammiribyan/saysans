"""Say Sans IPA: the same font with hints in the International Phonetic Alphabet. Built when the environment has SAY=ipa.

Every vowel is marked, and every consonant letter that is not its own IPA symbol, so in a marked word a plain letter means
itself. A word is marked in full or not at all. The symbols are drawn here with the pen used for the alphabet.
'Carry' and 'marry' get the vowel of 'very', as most Americans say them.
CMUdict writes weak vowels unevenly, so `tuned` brings them into line with learner dictionaries.
"""

import os
import re

import letters as A
import signs
from letters import oval, solid
from shape import IN, OUT, L, S, X, swing
from signs import bar, turned

MODE = os.environ.get("SAY") == "ipa"
BIGGER = 1.25 if MODE else 1

KEYS = dict(AA="ah", AE="a", AH="uh", AX="ax", AO="aw", AW="ow", AY="eye", B="b", CH="ch", D="d", DH="dh", EH="e", ER="ur", XR="er", EY="ay", F="f", G="g", HH="h", IH="i", IX="i", IY="ee", JH="j", K="k", L="l", M="m", N="n", NG="ng", OW="oh", OY="oy", P="p", R="r", S="s", SH="sh", T="t", TH="th", UH="uu", UW="oo", V="v", W="w", Y="y", Z="z", ZH="zh")
SYMBOLS = dict(ah="ɑ", a="æ", uh="ʌ", ax="ə", aw="ɔ", ow="aʊ", eye="aɪ", ch="tʃ", dh="ð", e="e", ur="ɜr", er="ər", ay="eɪ", i="ɪ", ee="i", j="dʒ", ng="ŋ", oh="oʊ", oy="ɔɪ", sh="ʃ", th="θ", uu="ʊ", oo="u", y="j", zh="ʒ")
OWN = dict(b="B", d="D", f="F", g="G", h="HH", k="K", l="L", m="M", n="N", p="P", r="R", s="S", t="T", v="V", w="W", z="Z")
WEAK_FORMS = {"the": ["DH", "~", "AX"], "a": ["AX"], "an": ["AX", "N"], "and": ["AX", "N", "D"], "of": ["AX", "V"], "to": ["T", "AX"], "was": ["W", "AX", "Z"]}
WEAK_FORMS = {w: [() if s == "" else (s,) for s in p] for w, p in WEAK_FORMS.items()}
VOWEL = set("AA AE AH AX AO AW AY EH ER XR EY IH IX IY OW OY UH UW".split())
AGAIN = "copyright rewrit rewrote rereleas rerun reread prerequisit deregulat leroy".split()
WEAK_UN = set("until unless uno".split())
NAMED = set("rebecca renault renee rene delaney belinda benevolent".split())
SHORT_I = re.compile("i(c|sts?$|ces?$|ced$|s$|ds?$)|e[ds]$|ag(e(?!n[dt]|dd|e)|ing)|edg")
START_I = re.compile("en(joy|titl|cour|abl|gag|dang|forc|roll|sur|rich|larg|dors|act|compass|croach|gulf|hanc|list|quir|rag|slav|tail|thron|tangl|trench|vision|circl|dur|trust|light|clos|chant|tic|crypt|vi[as]|dear|dow|cod|shrin|cas|thral|twin|amor|count)|em(ploy|brac|power|bark|barr|bed|bod|bell|broil|bold|batt)|es(sential|peci|tab|tat|cap|cort)|ex(trem|t|p|c(?!al)|a)")
LATIN = re.compile("re(lease|leasing|lation|quir|spons|mov|publi|mind|strict|veng|view|solv|solu|treat|liab|ligi|ly|tent|triev|cept|mote|member|membr|spect|tali|press|strain|posit|volv|surg|puls|fresh|miss|connai|plac|port|buk|mitt|tire)|pre(sent|par|tend|tent|vent|cis|dict|scri|caut|cari)")


def smooth(word, path):
    """Give 'raw' the vowel of 'saw', and write the u of 'fluctuate' as learner dictionaries do, a plain u; CMUdict has a weak vowel and a w. The s of "church's" says both its sounds."""
    path = [tuple(x) for x in path]
    for i, c in enumerate(word[:-1]):
        if c == "a" and path[i] in (("AA",), ("AA1",)) and re.match("[uw]([^aeiou]|$)", word[i + 1 :]) and word[i - 1 : i] != "e" and not word.startswith("restaur"):
            path[i] = (path[i][0].replace("AA", "AO"),)
        elif c == "u" and path[i][-1:] == ("AX",) and word[i + 1] in "aeio" and path[i + 1][:1] == ("W",):
            path[i], path[i + 1] = (*path[i][:-1], "UW"), path[i + 1][1:]
        elif c == "u" and path[i][-2:] == ("AX", "W"):
            path[i] = *path[i][:-2], "UW"
        elif word[i + 1] == "u" and path[i][-1:] == ("AX",) and path[i + 1] == ("W",):
            path[i], path[i + 1] = path[i][:-1], ("UW",)
    if word.endswith("'s") and path[-1] == ("Z",):
        i = len(word) - 3
        if word[i] not in "aeiouy" and path[i][-1:] in (("AX",), ("IX",)):
            path[i], path[-1] = path[i][:-1] or ("~",), ("IX", "Z")
    return path


def tuned(word, path):
    """One reading with its weak vowels, and the vowels before r and in 'au', written as learner dictionaries do."""
    path = smooth(word, path)
    said = [(i, k) for i, x in enumerate(path) for k, s in enumerate(x) if s != "~"]
    loud = any(s[-1] == "1" for x in path for s in x)

    def put(i, k, sound):
        path[i] = (*path[i][:k], sound + "1" * path[i][k].endswith("1"), *path[i][k + 1 :])

    for n, (i, k) in enumerate(said):
        s = path[i][k]
        j, m = said[n + 1] if n + 1 < len(said) else (i, None)
        after = path[j][m].rstrip("1") if m is not None else ""
        rest = word[i + 1 :]
        if s.rstrip("1") == "IY" and after == "R" and not word.startswith(tuple(AGAIN)):
            put(i, k, "IH")
        elif s.rstrip("1") == "AE" and after == "R":
            put(i, k, "EH")
        elif s == "ER" and loud and (after in VOWEL or not after):
            put(i, k, "XR")
        elif s.rstrip("1") == "UW" and after == "R":
            put(i, k, "UH")
        elif s == "AX" and SHORT_I.match(word[i:]):
            put(i, k, "IX")
        elif s == "IX" and re.match("it(y|ies|y's)$", word[i:]):
            put(i, k, "AX")
        elif s == "CH" and rest.startswith("ion") and n and path[said[n - 1][0]][said[n - 1][1]] == "N":
            put(i, k, "SH")
    if word.startswith("un") and path[0] == ("AX",) and word not in WEAK_UN:
        path[0] = ("AH",)
    second = next((s for x in path[1:] for s in x if s.rstrip("1") in VOWEL), "")
    if path[0] == ("EH",) and second[-1:] == "1" and START_I.match(word):
        path[0] = ("IX",)
    if start := re.match("(re|de|be|pre)[^aeiouy]", word):
        i = start.end() - 2
        if path[i] == ("AX",) and word not in NAMED or path[i] == ("IY",) and LATIN.match(word):
            path[i] = ("IX",)
    return path


def readied(first, every):
    """The dictionary as this font shows it, with the weak forms of a few very common words."""
    first = {w: tuned(w, p) for w, p in first.items()} | WEAK_FORMS
    return first, {w: [WEAK_FORMS[w]] if w in WEAK_FORMS else [first[w], *(tuned(w, p) for p in ps)] for w, ps in every.items() if w in first}


def written(key):
    """The IPA symbols a hint shows."""
    return "".join(SYMBOLS.get(k, k) for k in key.split("_"))


LOW = -102


def schwa(p):
    drawn, _ = A.e(p)
    return turned(drawn, 486, p.x), (46, 50)


def turned_v(p):
    drawn, sides = A.v(p)
    return turned(drawn, 484, p.x), sides


def open_o(p):
    """A mirrored c, wider than the letter so that it holds its own beside the other vowels."""
    s, w, v, h, top, m, t = p.side, 452, p.over, p.thin, p.x + p.over, p.x / 2, 78 * p.g**0.8
    lo, hi, c = 62, p.x - 62, 196
    return [solid(IN(0, lo, 180 - swing(c, -v, 0, lo)), OUT(9, lo + t, 360 - swing(c - 6, h - v, 9, lo + t)), S(c - 6, h - v, 0), S(w - s, m, 90), S(c - 6, top - h, 180), IN(9, hi - t, 180 + swing(c - 6, top - h, 9, hi - t)),
                  OUT(0, hi, swing(c, top, 0, hi)), S(c, top, 0), S(w, m, 270), S(c, -v, 180))], (30, 50)


def script_a(p):
    return A.d(A.SimpleNamespace(**vars(p) | {"asc": p.x}))


def small_cap_i(p):
    s, b, w = p.stem, p.bar, 306
    m = (w - s) / 2
    return [solid(L(0, 0), L(w, 0), L(w, b), L(m + s, b), L(m + s, p.x - b), L(w, p.x - b), L(w, p.x), L(0, p.x), L(0, p.x - b), L(m, p.x - b), L(m, b), L(0, b))], (44, 44)


def horseshoe(p):
    """An open bowl whose arms close in towards the top and turn out into two level feet."""
    s, v, h, b, y, w = p.side, p.over, p.thin, p.bar, p.x, 560
    side, foot, mouth, low = 46, 116, 214, 210
    return [solid(L(0, y), L(0, y - b), L(foot, y - b), OUT(foot, y - b, 236), S(side, low, 270), S(w / 2, -v, 0), S(w - side, low, 90), IN(w - foot, y - b, 124), L(w, y - b), L(w, y), L(w - mouth, y),
                  OUT(w - mouth, y, 304), S(w - side - s, low + 6, 270), S(w / 2, h - v, 180), S(side + s, low + 6, 90), IN(mouth, y, 56))], (38, 38)


def low_three(p):
    """A small-letter three: strokes keep the weight of the other vowels."""
    v, h, r, b, w = p.over, p.thin * 0.94, p.side, p.bar * 0.9, 440
    top, m, t, up, down = p.x + v, p.x * 0.522, 88, 392, 140
    return [solid(X(20, 450, None, swing(214, top, 20, 450)), S(214, top, 0), S(w - 26, up, 270), X(322, m + 4, 200, 340), S(w, down, 270), S(208, -v, 180), IN(0, 62, 180 - swing(208, -v, 0, 62)), OUT(11, 62 + t, 360 - swing(206, h - v, 11, 62 + t)), S(206, h - v, 0), S(w - r, down, 90), IN(222, m - b / 2, 180),
                  L(136, m - b / 2), L(136, m + b / 2), OUT(216, m + b / 2, 0), S(w - 26 - r, up - 4, 90), S(212, top - h, 180), IN(31, 450 - t, 180 + swing(212, top - h, 31, 450 - t)))], (40, 48)


def esh(p):
    """A long s: one stem, and the same hook at both ends turned about the middle."""
    s, h, top, x = p.stem, p.stem * 0.82, p.asc + 8, 150
    cx, cy = x + s / 2, (top + LOW) / 2
    half = [OUT(x + s, top - 176, 90), S(x + s + 84, top - h, 0), IN(x + s + 146, top - h - 11, 342), OUT(x + s + 155, top - 13, 162), S(x + s + 88, top, 180), IN(x, top - 166, 270)]
    back = [type(n)(2 * cx - n.x, 2 * cy - n.y, (n.came + 180) % 360 if n.came is not None else None, (n.goes + 180) % 360 if n.goes is not None else None) for n in half]
    return [solid(*half, *back)], (26, 10)


def ezh(p):
    """A flat-topped z that turns into a bowl hanging below the line."""
    s, h, b, y, w = p.side, p.thin, p.bar, p.x, 436
    neck, t = 296, 84
    return [solid(L(18, y), L(18, y - b), L(262, y - b), L(104, neck), L(104, neck - b), OUT(188, neck - b, 0), S(w - s, 62, 270), S(196, LOW + h, 180), IN(11, LOW + 58 + t, 180 - swing(196, LOW + h, 11, LOW + 58 + t)), OUT(0, LOW + 58, 360 - swing(198, LOW, 0, LOW + 58)), S(198, LOW, 0),
                  S(w, 66, 90), IN(254, neck - 2, 168), L(404, y - b * 0.9), L(404, y))], (34, 42)


def theta(p):
    y, w = 672, 484
    return oval(0, w, -p.over, y, p.side, p.thin) + [bar(p.side - 10, (y - p.over - p.bar) / 2, w - p.side + 10, (y - p.over + p.bar) / 2)], (48, 48)


def eth(p):
    w, r = 492, p.side
    body = oval(0, w, -p.over, 446, r, p.thin)
    return body + [solid(OUT(w, 208, 90), IN(214, 712, 138), L(140, 652), OUT(140, 652, 318), IN(w - r, 208, 270)), solid(L(70, 520), L(486, 652), L(486, 652 + p.bar * 0.76), L(70, 520 + p.bar * 0.76))], (50, 46)


def eng(p):
    """An n whose right leg ends in the hook of the j."""
    s, w, h, top, v = p.stem, 442, p.stem * 0.78, p.x + p.over, p.thin
    r = w - s
    return [solid(L(0, 0), L(s, 0), OUT(s, 306, 80), S(w * 0.587, top - v, 0, 0.58, 0.60), IN(r, 312, 270, 0.64), L(r, 52), OUT(r, 52, 270), S(r - 82, LOW + h, 180), IN(r - 146, LOW + h + 11, 162), OUT(r - 155, LOW + 13, 342), S(r - 78, LOW, 0), IN(w, 64, 90),
                  L(w, 326), OUT(w, 326, 90, 0.63), S(w * 0.60, top, 180, 0.60), IN(s, 410, 180 + swing(w * 0.60, top, s, 410, 0.93)), L(s, p.x), L(0, p.x - p.slant))], (82, 77)


def high_dot(p):
    """A round dot, a little higher than the alphabet's, so that a gap stays open under it at small sizes."""
    return [tuple((x, p.asc + 14 + (y - p.asc) * 0.80) for x, y in seg) for seg in A.dot(p.stem / 2 - 2, p.asc - p.dot, p.dot)]


def dotted_i(p):
    s = p.stem
    return [solid(L(0, 0), L(s, 0), *A.flag(p)), high_dot(p)], (60, 70)


def yod(p):
    s, h = p.stem, p.stem * 0.78
    return [solid(*A.flag(p), L(0, 52), OUT(0, 52, 270), S(-82, LOW + h, 180), IN(-146, LOW + h + 11, 162), OUT(-155, LOW + 13, 342), S(-78, LOW, 0), IN(s, 64, 90)), high_dot(p)], (60, 78)


DRAWINGS = {"ə": schwa, "ʌ": turned_v, "ɔ": open_o, "ɑ": script_a, "ɪ": small_cap_i, "ʊ": horseshoe, "ɜ": low_three, "ʃ": esh, "ʒ": ezh, "θ": theta, "ð": eth, "ŋ": eng, "j": yod, "i": dotted_i, "æ": signs.ae}


HANGING = "ʃʒŋj"


def drawing(c):
    """The drawing of one symbol, taken from the alphabet when the alphabet has it."""
    return DRAWINGS.get(c) or A.LETTERS[c][1]


def looks(sounds, letter, base):
    """What marks.looks answers for this font: a label unless the letter is its own symbol."""
    if sounds is None:
        return "", None
    if not sounds:
        return "grey", None
    if sounds[0] == "~":
        return "team", None
    kind = "strong" if any(s[-1] == "1" for s in sounds) else ""
    names, text = [base(s) for s in sounds], "_".join(KEYS[base(s)] for s in sounds)
    return kind, None if names == [OWN.get(letter)] else text
