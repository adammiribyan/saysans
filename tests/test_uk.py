"""What Say Sans UK promises, checked on the finished file. `SAY=uk uv run source/make_uk.py`, then `SAY=uk uv run pytest tests/test_uk.py`."""

import json

import pytest
import uk

if not uk.MODE:
    pytest.skip("set SAY=uk", allow_module_level=True)

import score
from homographs import AMBIGUOUS
from marks import looks
from words import OUT, load


@pytest.fixture(scope="module")
def font():
    return score.opened()


def hints(font, text):
    return {i: a for i, (a, _) in score.drawn(font, text).items() if a}


def greys(font, text):
    return [i for i, (_, k) in score.drawn(font, text).items() if k == "grey"]


@pytest.mark.parametrize("word, want", (("bath", {1: "ah"}), ("hot", {}), ("wash", {1: "o"}), ("water", {1: "aw"}), ("work", {1: "ur"}), ("tomato", {3: "ah", 5: "oh"}), ("near", {1: "ee", 3: "uh"}), ("here", {1: "ee", 2: "uh"}), ("fire", {1: "eye", 2: "uh"}), ("care", {1: "air"}), ("schedule", {0: "sh", 4: "j", 5: "oo"}), ("maths", {}), ("thought", {2: "aw"})))
def test_british_sounds(font, word, want):
    got = hints(font, word)
    assert got == want


@pytest.mark.parametrize("text, silent", (("car", True), ("far away", False), ("far behind", True), ("more apples", False), ("more tea", True), ("car, and", True), ("far one", True), ("never use it", True), ("never under", False)))
def test_the_last_r(font, text, silent):
    assert (text.index("r") in greys(font, text)) == silent


@pytest.mark.parametrize("word", ("blorptington", "kardashian", "record", "controversy", "zxcv", "smorgasbords", "I'd"))
def test_plain_when_unknown(font, word):
    assert not any(any(m) for m in score.drawn(font, word).values()) and not hints(font, word)


def test_every_known_word_matches_the_dictionary(font):
    """No hint is wrong, gray is only on silent letters, bold only on the stress, and every other word is plain."""
    first, known, wrong = load()[0], set(json.load(open(OUT / "known.json"))), []
    for w, path in first.items():
        for text in (w, w.capitalize()):
            marks = score.drawn(font, text)
            if w not in known:
                wrong += [(text, "should be plain")] * any(any(m) for m in marks.values())
                continue
            for i, c in enumerate(w):
                hint, kind = marks[i]
                due, label = looks(c, path[i])
                if hint and hint != label or kind == "grey" and due != "grey" or kind == "strong" and due != "strong" and path[i] not in ((), ("~",)):
                    wrong.append((text, i, (hint, kind), (label, due)))
    assert not wrong, (len(wrong), wrong[:25])


def test_two_way_words_stay_plain(font):
    assert not [w for w in AMBIGUOUS if hints(font, w)]


def test_only_one_style():
    from fontTools.ttLib import TTFont

    f = TTFont(score.FONT)
    assert [f["name"].getDebugName(i.subfamilyNameID) for i in f["fvar"].instances] == ["Regular"]
    assert f["name"].getDebugName(1) == "Say Sans UK"
