"""Say Sans UK: the same font with standard southern British sounds. Built when the environment has SAY=uk.

The sounds come from Britfone. A word Britfone lacks stays plain, unless it is a regular form (-s, -ed, -ing, -ly) of one it has.
An r is gray where it is silent, as in 'car', and black where a following vowel brings it back, as in 'far away'.
"""

import collections
import os
import re

MODE = os.environ.get("SAY") == "uk"
VOICES = {"æ": "AE", "ɒ": "OG", "ɑː": "AA", "ɐ": "AH", "ə": "AH", "ɛ": "EH", "ɛə": "EA", "ɜː": "ER", "ɪ": "IH", "i": "IY", "iː": "IY", "ɔː": "AO", "ʊ": "UH", "uː": "UW", "aɪ": "AY", "aʊ": "AW", "eɪ": "EY", "əʊ": "OW", "ɔɪ": "OY"}
CENTRING = {"ɪə": "IY", "ʊə": "UH"}
OTHERS = dict(b="B", d="D", f="F", g="G", h="HH", j="Y", k="K", l="L", m="M", n="N", p="P", s="S", t="T", v="V", w="W", z="Z") | {"ɹ": "R", "ŋ": "NG", "θ": "TH", "ð": "DH", "ʃ": "SH", "ʒ": "ZH", "tʃ": "CH", "dʒ": "JH"}
LONG = {"IY", "UH", "UW", "AY", "AW", "OY", "EY", "OW"}
VOWELS = {*VOICES.values(), "AX", "IX", "XR"}
SPOKEN_R = "for are or your more their her were there our".split()
NO_LINK = "one once uni use usu usa eu ubi uk".split()


def sounds(text):
    """Britfone's symbols as the sound names used everywhere else here, with 1 for the main stress and 0 only on weak vowels."""
    out, said = [], text.split()
    for n, s in enumerate(said):
        mark, s = (s[0], s[1:]) if s[0] in "ˈˌ" else ("", s)
        level = "1" if mark == "ˈ" else "2"
        if s in OTHERS:
            out.append(OTHERS[s])
        elif s in CENTRING:
            out.append(CENTRING[s] + level)
            if said[n + 1 : n + 2] != ["ɹ"]:
                out.append("AH0")
        else:
            out.append(VOICES[s] + ("0" if s == "ə" and not mark or s == "ɪ" and not mark else level))
    return out


def rows(path):
    found = collections.defaultdict(list)
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.strip() and not line.startswith("##"):
            word, said = line.split(",", 1)
            found[re.sub(r"\(\d+\)$", "", word).lower()].append(sounds(said))
    return found


def beat(p):
    """Which vowel has the main stress."""
    levels = [s[-1] for s in p if s[-1].isdigit()]
    return levels.index("1") if "1" in levels else None


def dictionary(data):
    """Britfone's words with our corrections, and the words whose stress moves with the meaning or the speaker, which stay plain."""
    known, unsure = {}, set()
    for w, ps in rows(data / "britfone" / "britfone.main.3.0.1.csv").items():
        loud = [p for p in ps if beat(p) is not None] or ps
        known[w] = loud
        if len({beat(p) for p in loud}) > 1:
            unsure.add(w)
    mine = rows(data / "uk" / "added.txt")
    return known | mine, unsure - set(mine)


def derived(w, known):
    """A regular form of a known word, or None."""
    def of(*stems):
        return next((s for s in stems if len(s) > 2 and s in known), None)

    hush, soft = ("S", "Z", "SH", "ZH", "CH", "JH"), ("P", "T", "K", "F", "TH")
    twin = lambda s: s[:-1] if len(s) > 3 and s[-1] == s[-2] else ""
    if w.endswith("'s"):
        stem = w[:-2] if w[:-2] in known else None
    elif w.endswith("s") and not w.endswith("ss"):
        stem = of(w[:-1], w[:-3] + "y" if w.endswith("ies") else "")
        stem = stem or (s if w.endswith("es") and (s := of(w[:-2])) and (known[s][0][-1] in hush or s[-1] == "o") else None)
    elif w.endswith("ed"):
        stem = of(w[:-1], w[:-2], twin(w[:-2]), w[:-3] + "y" if w.endswith("ied") else "")
    elif w.endswith("ing"):
        stem = of(w[:-3] + "e", w[:-3], twin(w[:-3]))
    elif w.endswith("ly"):
        stem = of(w[:-2])
    else:
        return None
    if not stem:
        return None
    out = []
    for p in known[stem]:
        last = p[-1]
        if w.endswith("ing"):
            out.append([*p, *["R"] * (re.search("re?$", stem) is not None and last != "R"), "IH0", "NG"])
        elif w.endswith("ly"):
            out.append([*p, *["L"] * (last != "L"), "IY2"])
        elif w.endswith("ed"):
            out.append([*p, *(["IH0", "D"] if last in ("T", "D") else ["T"] if last in (*soft, "S", "SH", "CH") else ["D"])])
        else:
            out.append([*p, *(["IH0", "Z"] if last in hush else ["S"] if last in soft else ["Z"])])
    return stem, out


def settled(w, path):
    """Hang the glide of 'near', 'fire' and 'our' on the r that spells it, whichever vowel letter it landed on."""
    path = [tuple(x) for x in path]
    for r, c in enumerate(w):
        if c != "r" or path[r]:
            continue
        start = r
        while start and w[start - 1] in "aeiouyw":
            start -= 1
        carriers = [(i, k) for i in range(start, r) for k, _ in enumerate(path[i]) if path[i][k] != "~"]
        after = r + 1 if w[r + 1 : r + 2] == "e" and w[r + 2 :] in ("", "s", "d", "'s") else None
        if after and not carriers and start < r and path[after] and path[after] != ("AX",) and path[after] != ("~",):
            path[start], path[after] = path[after], ()
            path[start + 1 : r] = [("~",)] * (r - start - 1)
            continue
        last = carriers[-1] if carriers else None
        beats = sum(x.rstrip("1") in VOWELS for y in path for x in y)
        weak = len(carriers) > 1 and beats > 2 and path[carriers[-2][0]][carriers[-2][1]] == "IY"
        if len(carriers) > 1 and not weak and path[last[0]][last[1]] == "AX" and path[carriers[-2][0]][carriers[-2][1]].rstrip("1") in LONG - {"UW", "EY", "OW", "OY"}:
            i, k = last
            path[i] = path[i][:k] + path[i][k + 1 :] or ("~",)
            path[r] = ("AX",)
        elif after and last and path[after] == ("AX",) and path[last[0]][last[1]].rstrip("1") in LONG:
            path[after], path[r] = (), ("AX",)
        if path[r] == ("AX",) and sum(x.rstrip("1") in VOWELS for y in path for x in y) == 2:
            path = [tuple(x.rstrip("1") for x in y) for y in path]
    return path


def links():
    """Rules for the last r of a word: said before a vowel in the next word, but not before the y sound of 'use' or the w of 'one'."""
    said = [("", f"{e}# #{v}", ("R",)) for e in ("", "e") for v in "aeiou"]
    return said + [("", f"{e}# #{w}", ()) for e in ("", "e") for w in NO_LINK]
