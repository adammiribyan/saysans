"""Learn the ordered letter-in-context rules that go inside the font, and which of them to trust.

Each rule reads: letter, exact letters to its left, exact letters to its right, sounds. '#' is a word edge, and later
rules correct earlier ones. Rules are learned from dictionary words, then checked on words kept aside: a rule that is
often wrong there says nothing. Last, common words are learned by heart: they get their own corrections wherever the rules
fall short. Abbreviations without a vowel, such as 'btw', stay plain. Rarer dictionary words get them only where a rule would show something wrong.
"""

import bisect
import collections
import json
import math
import multiprocessing
import re
import sys
import time

import ipa
import uk
from homographs import AMBIGUOUS
from marks import looks
from wordfreq import top_n_list
from words import DATA, OUT, ending, initials, load, marked, odd, plain, split, written

LONGEST, GAIN, ALIKE = 7, 2.5, 4
TRUST, TRUST_STRESS = 0.9, 0.85
KNOWN, TRICKY = 35000, 80000
EITHER = set("transfer transfers update updates upgrade upgrades address addresses research survey surveys recall recalls segment segments offset reset digest combat combats ally allies detail details".split())

TWO_WAY = set("misread reread closer bases bows slough dogged lima commune annex ferment lol oct des aka ios putting rainier used bowed absent fyi".split())
NUMBER = "fig no sat sec sun".split()
STRANGE = set("stephen stephens stephenson eighth edinburgh poignant rwanda lasagna guillermo".split())
UNSURE = set((DATA / "unsure.txt").read_text(encoding="utf-8").split())
ABBREVIATED = set("dr mr mrs ms st jr sr vs etc inc ltd prof dept ave vol feb apr jul aug sept nov dec tue tues thu thur thurs fri mon jan jun mar gen gov rev hon rep sen corp messrs wed calif colo conn penn tenn mich mont wis kan ala pa est pres sci vols tel maj https psa".split())
SHORT = set("to of a in i is it on be as at he by my or we an so me if up do no us go am oh hi ex ad ah ma ha pa uh eh ox um ow aw ax ya yo".split())


def weight(f):
    return 1 + max(0, math.log10(f * 1e7 + 1e-9))


def learn_letter(job):
    letter, items = job
    total = collections.Counter()
    for _, _, sound, w in items:
        total[sound] += w
    default = total.most_common(1)[0][0]
    now, rules = [default] * len(items), [("", "", default, len(items))]
    for size in range(1, LONGEST + 1):
        groups = collections.defaultdict(list)
        for n, (text, i, _, _) in enumerate(items):
            for left in range(max(0, size - (len(text) - 1 - i)), min(size, i) + 1):
                groups[text[i - left : i], text[i + 1 : i + 1 + size - left]].append(n)

        def best(ids):
            c, have = collections.Counter(), 0
            for n in ids:
                c[items[n][2]] += items[n][3]
                have += items[n][3] * (now[n] == items[n][2])
            sound, w = c.most_common(1)[0]
            return w - have, sound

        for g, key in sorted(((best(ids)[0], key) for key, ids in groups.items()), reverse=True):
            if g < GAIN:
                break
            g, sound = best(groups[key])
            if g >= GAIN:
                rules.append((*key, sound, len(groups[key])))
                for n in groups[key]:
                    now[n] = sound
    return letter, rules


def learn(data):
    """Rules per letter from (word, sounds per letter, weight per letter)."""
    jobs = collections.defaultdict(list)
    for w, path, weights in data:
        for i, (c, s, x) in enumerate(zip(w, path, weights)):
            if c != "'":
                jobs[c].append((f"#{w}#", i + 1, tuple(s), x))
    with multiprocessing.Pool(8) as pool:
        return dict(pool.map(learn_letter, sorted(jobs.items(), key=lambda j: -len(j[1])), chunksize=1))


def compile_rules(rules):
    """Map each letter to {context lengths: {context: rule number}} for quick use in Python."""
    out = {}
    for c, rs in rules.items():
        table = collections.defaultdict(dict)
        for n, r in enumerate(rs):
            table[len(r[0]), len(r[1])][r[0], r[1]] = n
        out[c] = table
    return out


def fire(word, index):
    """The rule each letter ends up using."""
    text, out = f"#{word}#", []
    for i in range(1, len(text) - 1):
        out.append(max((t[k] for (a, b), t in index.get(text[i], {}).items() if i >= a and (k := (text[i - a : i], text[i + 1 : i + 1 + b])) in t), default=None))
    return out


def speak(word, rules, index):
    return [() if n is None else rules[c][n][2] for c, n in zip(word, fire(word, index))]


def quiet_down(rules, words, every):
    """Silence rules, or just their stress, unless they hold up on words kept aside.

    Where the vowel of an ending such as 'ame' is left plain as unsure, so is its e. A gray e would say that the vowel is short.
    """
    index = compile_rules(rules)
    hits = collections.defaultdict(lambda: [0, 0, 0])
    for w in words:
        for i, (c, n) in enumerate(zip(w, fire(w, index))):
            if c == "'" or n is None:
                continue
            kind, text = looks(c, rules[c][n][2])
            truth = [looks(c, p[i]) for p in every[w]]
            h = hits[c, n]
            h[0] += 1
            h[1] += any((kind == "grey", text) == (k == "grey", t) for k, t in truth)
            h[2] += any((kind == "strong") == (k == "strong") for k, _ in truth)
    bucket = lambda r: (min(len(r[0]) + len(r[1]), 5), min(int(math.log2(r[3])), 6))
    pool = collections.defaultdict(lambda: [2, 1, 1])
    for (c, n), h in hits.items():
        for j in range(3):
            pool[bucket(rules[c][n])][j] += h[j]
    out, silent, flat, unsure = {}, 0, 0, []
    for c, rs in rules.items():
        out[c] = []
        for n, r in enumerate(rs):
            (count, good, stress), b = hits.get((c, n), (0, 0, 0)), pool[bucket(r)]
            sounds, (kind, text) = r[2], looks(c, r[2])
            if kind == "grey" and c == "h" and r[0][-1:] in tuple("cstpg"):
                sounds = None
                silent += 1
            elif (kind == "grey" or text) and (good + 4 * b[1] / b[0]) / (count + 4) < TRUST:
                sounds = None
                silent += 1
            elif kind == "strong" and (stress + 4 * b[2] / b[0]) / (count + 4) < TRUST_STRESS:
                sounds = tuple(s.rstrip("1") for s in sounds)
                flat += 1
            out[c].append((r[0], r[1], sounds, r[3]))
            if sounds is None and c in "aiou" and re.match("[^aeiouy#']e", r[1]):
                unsure.append((r[0] + c + r[1][0], r[1][2:], None, r[3]))
    fires = lambda left, right: next((r[2] for r in out["e"][::-1] if left.endswith(r[0]) and right.startswith(r[1])), None)
    out["e"] += [r for r in unsure if fires(*r[:2]) == ()]
    return out, silent, flat


def patch(rules, words, first, same):
    """Give words the font should know by heart their own corrections.

    A correction covers only the start of a word when every dictionary word that starts that way wants the same mark there. For
    stress, a start shorter than the word needs a few such words: 'symbiotic' alone says nothing about 'symbiote'. In a
    longer word such as 'tokenization', which has its stress elsewhere, the font keeps only the last bold vowel.
    """
    index, order, done = compile_rules(rules), sorted(first), set()
    out = {c: list(rs) for c, rs in rules.items()}

    def begins(start):
        return order[bisect.bisect_left(order, start) : bisect.bisect_left(order, start + "{")]

    for w in words:
        for i, (c, want, got) in enumerate(zip(w, first[w], speak(w, rules, index))):
            if c == "'" or same(c, want, got):
                continue
            look = looks(c, want)
            size = next((n for n in range(max(i + 1, 4), len(w) + 1) if (ipa.MODE or uk.MODE or look[0] != "strong" or n == len(w) or len(begins(w[:n])) >= ALIKE) and all(looks(c, first[x][i]) == look for x in begins(w[:n]))), None)
            key = (c, "#" + w[:i], w[i + 1 : size] if size else w[i + 1 :] + "#")
            if key not in done:
                done.add(key)
                out[c].append((*key[1:], want, 1))
    return out, len(done)


def tricky(w, path):
    """A final e that is spoken, as in 'simile', or a silent t, as in 'nestling': worth knowing even in rarer words."""
    ending = w.endswith("e") and w[-2:-1] not in tuple("aeiou") and path[-1] not in ((), ("~",))
    return ending or any(w[i - 1 : i] == "s" and w[i + 1 : i + 2] in ("l", "e") and not path[i] for i, c in enumerate(w) if c == "t")


def misled(c, want, got):
    """Whether the marks shown on a letter say something untrue. Leaving a letter plain is never untrue."""
    (kind, text), (due, label) = looks(c, got), looks(c, want)
    return bool(text and text != label) or kind in ("grey", "strong") and kind != due


def score(words, rules, every):
    """Whole words right, and of the marks a reader would see, how many are right and how many are missing."""
    index, sounds, both, shown, wrong, due, bad = compile_rules(rules), 0, 0, 0, 0, 0, 0
    parts = lambda c, s: {x for x in ((looks(c, s)[0] or None), ("label", looks(c, s)[1]) if looks(c, s)[1] not in (None, "er", "th") else None) if x}
    for w in words:
        got = speak(w, rules, index)
        said = tuple(s for x in got for s in x or () if s != "~")
        truth = [tuple(s for x in p for s in x if s != "~") for p in every[w]]
        sounds += plain(said) in [plain(t) for t in truth]
        both += said in truth
        options = []
        for p in every[w]:
            pairs = [(parts(c, a), parts(c, b)) for c, a, b in zip(w, got, p) if c != "'"]
            options.append((sum(len(a - b) for a, b in pairs), sum(len(a) for a, _ in pairs), sum(len(b) for _, b in pairs)))
        x, s, d = min(options)
        wrong, shown, due, bad = wrong + x, shown + s, due + d, bad + (x > 0)
    n = len(words)
    return f"whole word: sounds {sounds / n:.1%}, with stress {both / n:.1%} | marks: {1 - wrong / max(shown, 1):.1%} right, {(shown - wrong) / due:.0%} of those due are shown | words with a wrong mark {bad / n:.1%}"


def by_heart(first, freq):
    """For the IPA font, which marks a word in full or not at all: rules made only to spell the listed words, and that list.

    A rule is never trusted beyond the list, so nothing is held back. Every listed word ends up exactly as the dictionary has it.
    A word is left out if its letters cannot spell its sounds, if a label is on a letter where no other word has it, or if it is said in two ways.
    """
    ranked, by_hand = [w for w in first if w not in AMBIGUOUS and not initials(w, first[w])], written()
    known = [w for n, w in enumerate(ranked) if n < KNOWN or n < TRICKY and tricky(w, first[w]) or w in by_hand]
    skip = ABBREVIATED | EITHER | TWO_WAY | UNSURE | set(json.load(open(OUT / "homographs.json"))["also"])
    if uk.MODE:
        plainest = {w for w in top_n_list("en", 60) if w not in uk.SPOKEN_R}
        skip = skip - UNSURE | plainest | set("she we me be i'm i've i'll i'd".split())
    known = [w for w in known if w not in skip and (len(w) > 2 or w in SHORT) and (w in STRANGE or not odd(w, first[w]))]
    used = collections.Counter((c, text) for w in known for c, text in {(c, looks(c, s)[1]) for c, s in zip(w, first[w])})
    known = [w for w in known if w in STRANGE or all(used[c, looks(c, s)[1]] > 1 for c, s in zip(w, first[w]))]
    rules = learn([(w, first[w], [1] * len(w)) for w in known])
    same = lambda c, a, b: looks(c, a) == looks(c, b)
    while True:
        rules, extra = patch(rules, known, first, same)
        print(f"{sum(map(len, rules.values())):,} rules, {extra:,} of them corrections, for {len(known):,} words", flush=True)
        if not extra:
            return rules, known


def memorized(first):
    """The words the regular font knows by heart: the common ones, those written by hand, and their listed possessives."""
    proper, by_hand = [w for w in first if w not in AMBIGUOUS and (not odd(w, first[w]) or w in STRANGE - {"edinburgh"})], written()
    known = [w for n, w in enumerate(proper) if n < KNOWN or n < TRICKY and tricky(w, first[w]) or w in by_hand]
    return known + sorted({w + "'s" for w in known if w + "'s" in first} - set(known))


def main(mode="build"):
    began = time.time()
    first, every, freq, _ = load()
    if ipa.MODE or uk.MODE:
        rules, known = by_heart(first, freq)
        json.dump({c: [r[:3] for r in rs] for c, rs in rules.items()}, open(OUT / "rules.json", "w"))
        json.dump(known, open(OUT / "known.json", "w"))
        return
    parts = split(first, freq, AMBIGUOUS)
    lesson = lambda words: [(w, first[w], [weight(freq[w])] * len(w)) for w in words]
    if mode == "test":
        ranked = set(list(first)[:KNOWN])
        for name, data in (("common words", lesson(w for w in parts["train"] if w in ranked)), ("the whole dictionary", lesson(parts["train"]))):
            rules = learn(data)
            print(f"\nRules from {len(data):,} words, {name}: {sum(map(len, rules.values())):,} [{time.time() - began:.0f}s]", flush=True)
            calm, silent, flat = quiet_down(rules, parts["check"], every)
            for exam in ("common", "rare"):
                print(f"  {exam:6} always speaking | {score(parts[exam], rules, every)}")
                print(f"  {exam:6} holding back   | {score(parts[exam], calm, every)}", flush=True)
            print("  silenced", silent, "without stress", flat)
        return
    rules, silent, flat = quiet_down(learn(lesson(parts["train"] + parts["tune"] + parts["common"] + parts["rare"])), parts["check"], every)
    ranked, known = [w for w in first if w not in AMBIGUOUS], memorized(first)
    unfit = {w for w in ranked if odd(w, first[w]) and w not in STRANGE - {"edinburgh"}}
    learned = set(known)
    print(f"{sum(map(len, rules.values())):,} rules, {silent:,} silenced, {flat:,} without stress [{time.time() - began:.0f}s]", flush=True)
    first |= {w: [None] * len(w) for w in ranked if initials(w, first[w]) or w in UNSURE or w in unfit}
    first |= {w: [tuple(s.rstrip("1") for s in x) for x in first[w]] for w in EITHER}
    spelled = {w: [None] * len(w) for w in top_n_list("en", KNOWN) if re.fullmatch("[b-df-hj-np-tv-xz]{2,}", w) and w not in first}
    first |= spelled
    done, extra = patch(rules, [*known, *spelled], first, lambda c, a, b: looks(c, a) == looks(c, b))
    print(f"{extra:,} corrections for {len(known):,} words known by heart")
    rest = [w for w in ranked if w not in learned]
    done, extra = patch(done, rest, first, lambda c, a, b: b is None or not misled(c, a, b))
    print(f"{extra:,} corrections for {len(rest):,} rarer words")
    theirs = {w + "'s": [*first[w], (), tuple(marked(ending(plain(s for x in first[w] for s in x if s != "~"))))] for w in known if "'" not in w and w + "'s" not in first and any(first[w])}
    done, extra = patch(done, theirs, first | theirs, lambda c, a, b: b is None or not misled(c, a, b))
    print(f"{extra:,} corrections for {len(theirs):,} possessives the dictionary lacks")
    json.dump({c: [r[:3] for r in rs] for c, rs in done.items()}, open(OUT / "rules.json", "w"))


if __name__ == "__main__":
    main(*sys.argv[1:])
