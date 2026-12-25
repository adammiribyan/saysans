"""The promises the font makes, checked on the finished file in `fonts/`. Run `uv run source/make.py` once first."""

import pytest
import score
import uharfbuzz as hb
from homographs import AMBIGUOUS
from settle import MARK
from words import CACHE, DATA, OUT, load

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


@pytest.mark.parametrize("text", ("dry ice", "Dry ice", "try using", "hi Isaac", "fly united", "photo ideas", "my idea", "go use it", "semi-idle", "reply-using"))
def test_hints_of_two_words_never_touch(ours, text):
    assert not touching(ours, text)


@pytest.mark.parametrize("writer, right, wrong", (("codex", 206, 0), ("gemini", 157, 3)))
def test_two_way_words(ours, writer, right, wrong):
    tally, mistakes = score.everyday(writer, ours)
    assert sum(tally.values()) == 390 and tally["right"] >= right and tally.get("wrong", 0) <= wrong, mistakes


def test_running_text(ours):
    tally, mistakes = score.running(ours)
    assert tally["marked"] >= 11500 and tally["wrong"] <= 10, mistakes


@pytest.mark.parametrize("word, letter, hint", (("hyperbole", 8, "ee"), ("simile", 5, "ee"), ("epitome", 6, "ee"), ("anemone", 6, "ee"), ("recipe", 5, "ee"), ("mistletoe", 7, "oh"), ("programmes", 9, "z"), ("irresistibly", 4, "z"), ("fewer", 1, "yoo"), ("onomatopoeia", 8, "ee")))
def test_reported_words(ours, word, letter, hint):
    assert score.drawn(ours, word)[letter][0] == hint


@pytest.mark.parametrize("word", ("nestled", "nestling", "mistletoe", "castle", "whistle", "rustled", "pestle", "listen"))
def test_silent_t(ours, word):
    assert score.drawn(ours, word)[word.index("t")][1] == "grey"
