"""What a reader sees for each letter: which drawing of it, and which small label if any."""

import ipa
import uk
from words import base

SPELL = dict(AA="ah", AE="a", AH="uh", AX="uh", AO="aw", AW="ow", AY="eye", B="b", CH="ch", D="d", DH="th", EH="e", ER="ur", XR="ur", EY="ay", F="f", G="g", HH="h", IH="i", IX="i", IY="ee", JH="j", K="k", L="l", M="m", N="n", NG="ng", OW="oh", OY="oy", P="p", R="r", S="s", SH="sh", T="t", TH="th", UH="uu", UW="oo", V="v", W="w", Y="y", Z="z", ZH="zh")
USUAL = dict(a="AE", b="B", c="K", d="D", e="EH", f="F", g="G", h="HH", i="IH", j="JH", k="K", l="L", m="M", n="N NG", o="AA AO", p="P", q="K", r="R", s="S", t="T", u="AH W", v="V", w="W", x="K+S", y="Y IY IH", z="Z")
if uk.MODE:
    SPELL |= dict(OG="o", EA="air")
    USUAL["o"] = "OG"
NEEDED = {("t", "th"), ("s", "sh"), ("c", "ch"), ("r", "ur")}


def respell(sounds):
    if ipa.MODE:
        return "_".join(ipa.KEYS[base(s)] for s in sounds)
    return "".join(SPELL[base(s)] for s in sounds)


def looks(letter, sounds):
    """The drawing ('' plain, 'grey' silent, 'team' shared, 'strong' stressed) and the label.

    None leaves a letter plain, an empty tuple marks it silent, and a tilde marks a sound shared with its neighbor.
    """
    if ipa.MODE:
        return ipa.looks(sounds, letter, base)
    if sounds is None:
        return "", None
    if not sounds:
        return "grey", None
    if sounds[0] == "~":
        return "team", None
    kind, text, core = "strong" if any(s[-1] == "1" for s in sounds) else "", respell(sounds), "+".join(base(s) for s in sounds if base(s) != "AX")
    if uk.MODE and letter == "r" and sounds == ("AX",):
        return kind, "uh"
    if core == "XR":
        return kind, "er"
    quiet = not core or core in USUAL[letter].split() or (core == "IX" and letter in "eiuy")
    team = letter in "aeio" and core in USUAL[letter].split() and len(sounds) == 1
    return kind, text if not quiet or team or (letter, text) in NEEDED else None
