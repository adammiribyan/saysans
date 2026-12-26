"""The promises the font makes, checked on the finished file in `fonts/`. Run `uv run source/make.py` once first."""

import json
import re
import sys

import ipa
import learn
import pytest
import score
import uharfbuzz as hb
from homographs import AMBIGUOUS
from marks import looks
from settle import MARK
from words import CACHE, DATA, OUT, ROOT, initials, load, odd

import build

SKIPPED = set("rer oer tth aayi aayy eeee oooo ooha aawu aaww oowu ooww ooyi ooyy sshh cchh".split())

if not CACHE.exists() or not (OUT / "plain.ttf").exists():
    pytest.exit("run `uv run source/make.py` first", 2)


def shape(font, text):
    buf = hb.Buffer()
    buf.add_str(text)
    buf.guess_segment_properties()
    hb.shape(font, buf)
    return [(font.glyph_to_string(i.codepoint), p.x_advance, p.x_offset) for i, p in zip(buf.glyph_infos, buf.glyph_positions)]


def places(font, text):
    """Where each letter starts, and where the text ends."""
    x, out = 0, []
    for name, advance, offset in shape(font, text):
        if not name.startswith(MARK):
            out.append(x + offset)
        x += advance
    return [*out, x]


def touching(font, text):
    x, last = 0, None
    for name, advance, offset in shape(font, text):
        if name.startswith(MARK):
            box = font.get_glyph_extents(font.glyph_from_string(name))
            left = x + offset + box.x_bearing
            if last is not None and left - last < 20:
                return True
            last = left + box.width
        x += advance
    return False


@pytest.fixture(scope="module")
def ours():
    return score.opened()


@pytest.fixture(scope="module")
def plain():
    return score.opened(OUT / "plain.ttf")


@pytest.fixture(scope="module")
def known():
    return list(load()[0])[:35000]


@pytest.fixture(scope="module")
def texts(ours, known):
    has = lambda c: ours.get_nominal_glyph(ord(c))
    lines = [t for p in sorted((DATA / "everyday").glob("*-paragraphs.txt")) for t in p.read_text(encoding="utf-8").splitlines() if t.strip()]
    return known + [w.capitalize() for w in known] + ["".join(filter(has, t)) for t in lines]


@pytest.mark.parametrize("level", (100, 90, 50, 15, 0))
def test_no_letter_moves(ours, plain, texts, level):
    ours.set_variations({"HELP": level})
    moved = [t for t in texts if places(ours, t) != places(plain, t)]
    ours.set_variations({"HELP": 100})
    assert not moved


def test_no_help_is_plain_text(ours, plain, texts):
    ours.set_variations({"HELP": 0})
    unlike = [t for t in texts if shape(ours, t) != shape(plain, t)]
    ours.set_variations({"HELP": 100})
    assert not unlike


def test_hints_never_touch(ours):
    assert not [w for w in load()[0] if w not in AMBIGUOUS and touching(ours, w)]


@pytest.mark.parametrize("text", ("dry ice", "Dry ice", "try using", "hi Isaac", "fly united", "photo ideas", "my idea", "go use it", "semi-idle", "reply-using", "Hi, Isaac!", "Hi! Ice cream?", "hi; Isaac", "reply: ice cream", "Try. Use it."))
def test_hints_of_two_words_never_touch(ours, text):
    assert not touching(ours, text)


@pytest.mark.parametrize("writer, right, wrong", (("codex", 206, 0), ("gemini", 157, 3)))
def test_two_way_words(ours, writer, right, wrong):
    tally, mistakes = score.everyday(writer, ours)
    assert sum(tally.values()) == 390 and tally["right"] >= right and tally.get("wrong", 0) <= wrong, mistakes


@pytest.mark.parametrize("text, part", (("a closer look", "closer"), ("Yesterday I misread the map.", "misread"), ("the putting green", "putting"), ("He used to swim.", "used"), ("I gave it to close friends.", "close"), ("a wind-up toy", "wind"), ("the read-only file", "read"), ("The rain, not wind, was cold.", "wind"), ("It cost us lives.", "lives"), ("the go-to record", "record"), ("We spoke to separate groups.", "separate"), ("They are content creators.", "content"), ("Gen. Grant", "Gen"), ("No.1", "No"), ("Who is Jesus?", "Jesus"), ("The lead is five points.", "lead"), ("the co-lead of the film", "lead"), ("This is minute one.", "minute"), ("In the wind my hat blew off.", "wind"), ("Nestle's", "Nestle's"), ("people.com", "people.com"), ("Calif. 90210", "Calif"), ("The does grazed", "does"), ("When does live music start?", "live"), ("She’d read it tomorrow", "read"), ("has read/write access", "read"), ("The site is now live.", "live"), ("We are now close to a deal.", "close"), ("He is currently present.", "present"), ("The two firms are now separate.", "separate"), ("The landlord contract expired.", "contract"), ("btw", "btw"), ("fyi", "fyi"), ("a TV", "TV"), ("www.women.org", "www.women.org"), ("No. 1", "No"), ("Sat. 3", "Sat"), ("Dec. 5", "Dec"), ("the peo-", "peo"), ("CAT'S", "CAT'S")))
def test_plain_when_unsure(ours, text, part):
    marks, at = score.drawn(ours, text), text.index(part)
    assert not any(any(marks[i]) for i in range(at, at + len(part)))


@pytest.mark.skipif(ipa.MODE, reason="these are respelled hints")
@pytest.mark.parametrize("word, hints", (("journey", {3: "ur", 5: "ee"}), ("courage", {3: "ur", 5: "j"}), ("entrepreneur", {0: "ah", 11: "ur"}), ("figure", {3: "y", 4: "ur"}), ("acre", {0: "ay", 2: "ur"}), ("centre", {0: "s", 4: "ur"}), ("haphazardly", {}), ("fierce", {1: "ee", 4: "s"}), ("pier", {1: "ee"}), ("raw", {}), ("audio", {3: "ee", 4: "oh"}), ("thawing", {}), ("news's", {1: "oo", 3: "z", 5: "iz"}), ("axe's", {4: "iz"}), ("colonel's", {1: "ur", 8: "z"}), ("choir's", {2: "w", 3: "eye", 4: "ur", 6: "z"}), ("kubernetes", {1: "oo", 8: "ee", 9: "z"})))
def test_hints_of_one_word(ours, word, hints):
    assert {i: a for i, (a, _) in score.drawn(ours, word).items() if a} == hints


@pytest.mark.parametrize("word, at", (("baseball", 1), ("tiki", 1), ("exquisite", 4), ("retiree", 5)))
def test_one_main_stress(ours, word, at):
    kinds = score.kinds(ours, word)
    assert [i for i, k in enumerate(kinds) if k == "strong"] == [at]


@pytest.mark.parametrize("word", ("more-over", "there-after", "pine-apple", "where-as", "home-owner", "fire-arm"))
def test_silent_e_inside_a_compound(ours, word):
    assert score.drawn(ours, word.replace("-", ""))[word.index("-") - 1][1] == "grey"


@pytest.mark.parametrize("text", ("a\u00adbout", "peo\u00adple"))
def test_soft_hyphen_keeps_the_word_plain(ours, text):
    assert not any(any(m) for m in score.drawn(ours, text).values())


@pytest.mark.parametrize("text", ("colonel--who", "colonel¹", "colonel, who", "‘colonel’"))
def test_marks_beside_dashes_and_footnotes(ours, text):
    assert any(any(m) for i, m in score.drawn(ours, text).items() if i < 8)


@pytest.mark.parametrize("text", ("dry 'ice'", "dry ‘ice’", 'dry "ice"', "dry “ice”", "crucifixion's", "symposium's", "Fourier's idea", "try. Ice", "Boyz's", "hi (iron)", "hi–iron"))
def test_hints_beside_quotes_never_touch(ours, text):
    assert not touching(ours, text)


@pytest.mark.skipif(ipa.MODE, reason="the IPA font leaves words it does not know plain")
@pytest.mark.parametrize("word", ("unidirectional", "compartmentalization", "persimmon", "tokenization", "serialization", "relatability", "parameterization"))
def test_never_two_main_stresses(ours, word):
    assert sum(kind == "strong" for kind in score.kinds(ours, word)) <= 1


def test_moderate(ours):
    marks = score.drawn(ours, "We moderate it.")
    assert [i for i, (_, kind) in marks.items() if kind == "strong"] == [4]


@pytest.mark.skipif(ipa.MODE, reason="the IPA font leaves words it does not know plain")
@pytest.mark.parametrize("word, stressed", (("institutionalization", "za"), ("tokenization", "za"), ("extraterritoriality", "al")))
def test_long_words(ours, word, stressed):
    marks = score.drawn(ours, word)
    assert [i for i, (_, kind) in marks.items() if "strong" in kind] == [word.rindex(stressed) + stressed.index("a")]


def test_a_perfect_result_has_a_count_of_mistakes(ours):
    assert {"right", "wrong", "plain"} <= set(score.everyday("codex", ours)[0]) and "wrong" in score.running(ours)[0]


def test_running_text(ours):
    tally, mistakes = score.running(ours)
    assert tally["marked"] >= 11500 and tally["wrong"] <= 10, mistakes


@pytest.mark.parametrize("word, letter, hint", (("hyperbole", 8, "ee"), ("simile", 5, "ee"), ("epitome", 6, "ee"), ("anemone", 6, "ee"), ("recipe", 5, "ee"), ("mistletoe", 7, "oh"), ("programmes", 9, "z"), ("irresistibly", 4, "z"), ("fewer", 1, "yoo"), ("onomatopoeia", 8, "ee")))
def test_reported_words(ours, word, letter, hint):
    if ipa.MODE:
        pytest.skip("these are respelled hints")
    assert score.drawn(ours, word)[letter][0] == hint


@pytest.mark.parametrize("word", ("nestled", "nestling", "mistletoe", "castle", "whistle", "rustled", "pestle", "listen"))
def test_silent_t(ours, word):
    assert score.drawn(ours, word)[word.index("t")][1] == "grey"


@pytest.mark.parametrize("word, silent", (("gunwale", "we"), ("boatswain", "tw"), ("forecastle", "reate")))
def test_sailing_words(ours, word, silent):
    marks = score.drawn(ours, word)
    assert "".join(c for i, c in enumerate(word) if marks[i][1] == "grey") == silent


@pytest.mark.skipif(ipa.MODE, reason="test_ipa.py checks whole words more strictly")
def test_known_words_match_the_dictionary(ours, known):
    """Every hint is the right one and none is missing, except on the familiar spellings the font skips on purpose. Bold sits on the stressed vowel and nowhere else, and gray only on silent letters.

    A silent twin, as in 'well', 'back' and 'sing', stays black by design. Abbreviations, words nobody agrees on or that are said in two ways, and rarer
    words with an odd spelling must have no marks at all.
    """
    first, wrong = load()[0], []
    known = learn.memorized(first)
    always = set(build.SHORT) | set(build.top_n_list("en", build.PLAINEST)) | {"i'm", "i've", "i'll", "i'd"} | set(json.load(open(OUT / "homographs.json"))["also"])
    skip = AMBIGUOUS | learn.EITHER | set(learn.SHORT) - always
    ranked = [w for w in first if w not in AMBIGUOUS]
    blank = always | learn.UNSURE | learn.TWO_WAY | {w for n, w in enumerate(ranked) if initials(w, first[w]) or odd(w, first[w]) and w not in learn.STRANGE - {"edinburgh"}}
    for w in known:
        path = first[w]
        if w in skip:
            continue
        for text in (w, w.capitalize()):
            marks, kinds = score.drawn(ours, text), score.kinds(ours, text)
            if w in blank:
                wrong += [(text, "should be plain")] * any(label or kind for label, kind in marks.values())
                continue
            _, bad = score.judge(marks, 0, len(w), [path])
            silent = [i for i, x in enumerate(path) if x == () and w[i] != "'" and kinds[i] not in ("grey", "team", "teamstrong") and w[i - 1 : i + 1] not in ("ck", "ng") and w[i] not in (w[i - 1 : i], w[i + 1 : i + 2])]
            silent += [i for i, k in enumerate(kinds) if k == "grey" and w[i] not in "aeiouy" and any(0 <= j < len(w) and w[j] == w[i] and path[j] not in ((), ("~",)) for j in (i - 1, i + 1))]
            lost = [c + label for i, c in enumerate(w) if (label := looks(c, path[i])[1]) and not marks[i][0] and c + label not in SKIPPED and c + label + w[i + 1 : i + 2] not in SKIPPED and not (c + label == "rur" and w[i - 1] in "eiu") and not (c + label in ("aa", "ee", "ii", "oah", "oaw") and "team" not in (kinds + [""])[i + 1])]
            if lost or sum(bad.values()) or any(s[-1] == "1" for x in path for s in x) != any("strong" in k for k in kinds) or silent:
                wrong.append((text, dict(bad), kinds))
    assert not wrong, (len(wrong), wrong[:20])


@pytest.mark.skipif(sys.platform != "darwin", reason="needs Apple's text engine")
def test_apple_with_letters_from_another_font(ours):
    from apple import places

    assert len(places(score.FONT)("colonel Ж colonel")) == 2 * len(places(score.FONT)("colonel"))


@pytest.mark.skipif(sys.platform != "darwin", reason="needs Apple's engine")
@pytest.mark.xfail(strict=True, reason="a known limit: a letter from another font splits the word before our rules run")
def test_apple_with_a_foreign_letter_inside_a_word(ours):
    from apple import places

    assert not places(score.FONT)("colonelḥ")


@pytest.mark.skipif(sys.platform != "darwin", reason="needs Apple's text engine")
def test_apple_puts_symbols_in_the_same_place(ours, known):
    from apple import places

    other = places(score.FONT)
    moved = []
    for w in known[:4000]:
        for text in (w + ".", w.capitalize() + ",", w):
            buf = hb.Buffer()
            buf.add_str(text)
            buf.guess_segment_properties()
            hb.shape(ours, buf)
            x, here = 0, []
            for i, p in zip(buf.glyph_infos, buf.glyph_positions):
                if (name := ours.glyph_to_string(i.codepoint)).startswith(MARK):
                    here.append((name, x + p.x_offset))
                x += p.x_advance
            if sorted(here) != sorted(other(text)):
                moved.append(text)
    assert not moved, (len(moved), moved[:20])


@pytest.mark.skipif(ipa.MODE, reason="the page lists the respelled hints")
def test_the_web_page_lists_every_hint_with_a_word_that_shows_it():
    ours = score.opened(ROOT / "fonts" / "SaySans.ttf")
    listed = re.findall(r"<li><b>(.*?)</b><span>.*?</span><em>(.*?)</em>", (ROOT / "site" / "index.html").read_text(encoding="utf-8"))
    assert len(listed) > 30
    assert not [(hint, word) for hint, word in listed if hint not in [label for label, _ in score.drawn(ours, word).values()]]
