"""The promises Say Sans IPA makes. Run `SAY=ipa uv run source/make_ipa.py`, then `SAY=ipa uv run pytest`."""

import json

import ipa
import pytest
import score
import settle
import uharfbuzz as hb
from fontTools.ttLib import TTFont
from settle import MARK
from words import OUT, base, load

pytestmark = pytest.mark.skipif(not ipa.MODE, reason="needs SAY=ipa")
SAID = {
    "the": "ðə", "of": "əv", "she": "ʃi", "please": "pliz", "thought": "θɔt", "bird": "bɜrd", "sing": "sɪŋ", "measure": "meʒər", "should": "ʃʊd",
    "judge": "dʒʌdʒ", "church": "tʃɜrtʃ", "young": "jʌŋ", "women": "wɪmən", "colonel": "kɜrnəl", "gunwale": "gʌnəl", "enough": "ɪnʌf",
    "one": "wʌn", "usual": "juʒuəl", "fluctuate": "flʌktʃueɪt", "graduating": "grædʒueɪtɪŋ", "knight": "naɪt", "castle": "kæsəl", "quick": "kwɪk", "finger": "fɪŋgər", "singer": "sɪŋər", "I'm": "aɪm", "don’t": "doʊnt",
    "add": "æd", "account": "əkaʊnt", "happened": "hæpənd", "mission": "mɪʃən", "suggest": "sədʒest", "pizza": "pitsə", "current": "kɜrənt", "Nguyen": "wɪn", "Matthew": "mæθju", "back": "bæk",
    "near": "nɪr", "period": "pɪriəd", "unable": "ʌneɪbəl", "until": "əntɪl", "report": "rɪpɔrt", "enjoy": "ɪndʒɔɪ", "explanation": "ekspləneɪʃən", "causes": "kɔzɪz", "liberal": "lɪbərəl", "poor": "pʊr", "church's": "tʃɜrtʃɪz",
}
PLAIN = (
    "blorptastic", "Zorbulon", "abc123", "NASA", "US", "hello@example", "catnop", "cat2cat", "I'M", "DON'T", "I'LL", "U.S.A.", "A+", "putting", "update", "misread", "vignettes", "per-", "goin2", "F.B.I.", "I/O", "https", "rainier", "Edinbur\u00adgh",
)
PARTLY = (
    ("I want to record it", "record", "rɪkɔrd"), ("the record", "record", "rekərd"), ("Record", "Record", "record"), ("a cat", "a", "ə"), ("A cat sat", "A", "ə"), ("Is it? A cat", "A cat", "ə kæt"),
    ("Plan A works", "A", "a"), ("vitamin A.", "A", "a"), ("10 a.m.", "a.m.", "a.m."), ("10 am", "am", "am"), ("10 amateurs", "amateurs", "æmətʃərz"), ("type I diabetes", " I ", " i "), ("A is for apple", "A", "a"), ("I used  to swim", "used", "used"), ("used", "used", "used"), ("A is a vowel", "A", "a"), ("A or B?", "A", "a"), ("Mon. morning", "Mon", "mon"), ("No.1", "No", "no"), ("Gen. Grant", "Gen", "gen"), ("I listen to live music.", "live", "live"), ("They are content creators.", "content", "content"), ("a\tcat", "cat", "kæt"), ("What it was\nWound care", "Wound", "wound"), ("Kubernetes", "Kubernetes", "kubərnetiz"), ("A COLONEL AND I", "A COLONEL AND I", "a colonel and i"), ("I figure I should go.", " I should", " aɪ ʃʊd"), ("The book I read", " I ", " aɪ "), ("A 5-minute walk", "A", "ə"), ("What farmers sow is wheat.", "sow", "sow"), ("Pizza is hot.", "Pizza", "pitsə"), ("‘colonel’", "colonel", "kɜrnəl"), ("NASA is", "is", "ɪz"), ("Mary I ruled England", " I ", " i "), ("A comes before B", "A", "a"), ("violence as a means to", " a ", " ə "), ("Calif. 90210", "Calif", "calif"), ("Wed. afternoon", "Wed", "wed"), ("The does grazed", "does", "does"), ("When does it start?", "does", "dʌz"), ("When does live music start?", "live", "live"), ("I have wound care kits", "wound", "wound"), ("She’d read it tomorrow", "read", "read"), ("Factors that affect time.", "affect", "affect"), ("to close it", "close", "kloʊz"), ("to rerelease", "rerelease", "rirəlis"), ("triple-A", "triple-A", "trɪpəl-a"), ("one-of-a-kind", "one-of-a-kind", "wʌn-əv-a-kaɪnd"), ("(a) first", "a", "a"), ("the letter “a”", "“a”", "“a”"), ("A £10 note", "A", "ə"), ("has read/write access", "read", "read"), ("The site is now live.", "live", "live"), ("The landlord contract expired.", "contract", "contract"), ("China and Japan", "China", "tʃaɪnə"), ("World War I began", " I ", " i "), ("But I began", " I ", " aɪ "), ("Mom and I.", " I.", " aɪ."),
    ("the nursing sow this morning", "sow", "sow"), ("a written estimate this morning", "estimate", "estimate"), ("day-to-day", "day-to-day", "deɪ-tə-deɪ"), ("go‐go", "go‐go", "goʊ‐goʊ"), ("No. 1", "No", "no"), ("No, I", "No", "noʊ"), ("Vol. 2", "Vol", "vol"), ("Elizabeth I ruled", " I ", " i "), ("rain, not wind", "wind", "wind"), ("agenda", "agenda", "ədʒendə"), ("management", "management", "mænɪdʒmənt"), ("donʼt", "donʼt", "doʊnt"),
    ("They did record shows", "record", "record"), ("We did estimate costs", "estimate", "estimate"), ("Do separate forms exist?", "separate", "separate"), ("Let us record it", "record", "rɪkɔrd"), ("Listen to wind chimes", "wind", "wind"), ("to wind it", "wind", "waɪnd"),
    ("Hawai‘i", "Hawai‘i", "hawai‘i"), ("The lathe does work", "does", "dʌz"), ("A means of escape", "A", "ə"), ("There was a psa", "psa", "psa"), ("As a hostage I had", " I ", " aɪ "), ("Porsche", "Porsche", "pɔrʃə"), ("hotshot", "hotshot", "hɑtʃɑt"), ("Most live in cities", "live", "live"),
)


@pytest.fixture(scope="module")
def ours():
    return score.opened()


@pytest.fixture(scope="module")
def known():
    return json.load(open(OUT / "known.json"))


def seen(font, text):
    """The marks, and what a reader would say: symbols, plain letters as themselves, nothing for gray or shared letters."""
    marks, kinds, out = score.drawn(font, text), score.kinds(font, text), []
    shares = lambda i: "team" in kinds[i] and any(0 <= j < len(text) and (marks[j][0] or "team" in kinds[j]) for j in (i - 1, i + 1))
    for i, c in enumerate(text):
        label = marks[i][0]
        out.append(ipa.written(label) if label else "" if kinds[i] == "grey" or shares(i) or c in "'’ʼ" else c.lower())
    return marks, kinds, out


def read(font, text, word=None):
    out, word = seen(font, text)[2], word or text
    at = text.index(word)
    return "".join(out[at : at + len(word)])


@pytest.mark.parametrize("word", SAID)
def test_whole_transcription(ours, word):
    assert read(ours, word) == SAID[word]


@pytest.mark.parametrize("text, part, said", PARTLY)
def test_in_a_sentence(ours, text, part, said):
    assert read(ours, text, part) == said
    if said == part.lower():
        at, marks = text.index(part), score.drawn(ours, text)
        assert not [i for i in range(at, at + len(part)) if marks[i][0] or marks[i][1]]


@pytest.mark.parametrize("text", PLAIN)
def test_left_alone(ours, text):
    assert not [m for m in score.drawn(ours, text).values() if m[0] or m[1]]


@pytest.mark.parametrize("text", ("cat٢cat", "catЖcat", "Aḥmad"))
def test_foreign_letters_stop_the_marks_when_our_font_gets_the_whole_word(ours, text):
    """Most apps give such a letter to another font first, which splits the word. `test_apple_with_a_foreign_letter_inside_a_word` records that known limit."""
    assert not [m for m in score.drawn(ours, text).values() if m[0] or m[1]]


def test_every_listed_word_reads_as_the_dictionary_says(ours, known):
    """The sounds, in order; bold on the stressed vowel and nowhere else; gray only on letters that carry nothing."""
    first, wrong = load()[0], []
    for w in known:
        path = first[w]
        want = "".join(ipa.written(ipa.KEYS[base(s)]) for x in path for s in x if s != "~")
        loud = any(s[-1] == "1" for x in path for s in x)
        path = [() if x == ("~",) else x for x in path]
        for text in (w, w.capitalize()) if w != "a" else ("a",):
            marks, kinds, out = seen(ours, text)
            bold = [i for i, k in enumerate(kinds) if "strong" in k]
            gray = [i for i, k in enumerate(kinds) if k == "grey"]
            if "".join(out) != want or bool(bold) != loud or any(not score.stressed(path, i) for i in bold) or any(path[i] for i in gray) or not score.whole(w, ours, text, 0, first[w]):
                wrong.append((text, want, "".join(out), kinds))
    assert not wrong, (len(wrong), wrong[:20])


def test_the_check_of_whole_words_can_fail():
    plain = score.opened(OUT / "plain.ttf")
    assert not score.whole("bed", plain, "bed", 0, load()[0]["bed"])


def test_the_check_of_whole_words_sees_a_letter_that_should_be_silent(ours, monkeypatch):
    path, kinds = load()[0]["add"], score.kinds(ours, "add")
    assert score.whole("add", ours, "add", 0, path)
    monkeypatch.setattr(score, "kinds", lambda font, text: [*kinds[:-1], ""])
    assert not score.whole("add", ours, "add", 0, path)


def test_other_words_stay_plain(ours, known):
    listed = set(known)
    assert not [w for w in load()[0] if w not in listed and any(a or b for a, b in score.drawn(ours, w).values())]


@pytest.mark.parametrize("style", ("ss01", "ss02", "ss03"))
def test_choosing_a_reading_marks_no_unknown_word(ours, style):
    buf = hb.Buffer()
    buf.add_str("blorptastic Zorbulon catnop")
    buf.guess_segment_properties()
    hb.shape(ours, buf, {style: True})
    assert not [i for i in buf.glyph_infos if ours.glyph_to_string(i.codepoint).startswith(MARK)]


def test_help_is_all_or_nothing(ours):
    """Between full and plain, a word never keeps some of its symbols."""
    names = [g for g in TTFont(score.FONT).getGlyphOrder() if g.startswith(MARK)]
    for level in range(0, 101, 5):
        ours.set_variations({"HELP": level})
        there = {ours.get_glyph_extents(ours.glyph_from_string(g)).width > 2 for g in names}
        assert there == {level >= 50}, level
    ours.set_variations({"HELP": 100})


@pytest.mark.parametrize("level", (0, 25, 49, 49.9))
def test_below_half_nothing_is_marked(ours, level):
    """No symbol, no gray and no bold: only the plain drawings of the letters are left."""
    ours.set_variations({"HELP": level})
    marks = score.drawn(ours, "The knight should measure it.")
    ours.set_variations({"HELP": 100})
    assert not any(label or kind for label, kind in marks.values())


def test_the_shipped_file_is_the_built_one():
    assert score.FONT.read_bytes() == (OUT / "SaySansIPA.ttf").read_bytes()


def test_symbols_stay_near_their_letters(known):
    """A symbol may slide to make room, but its middle stays over its own letters or just beside them."""
    settle.start(score.FONT)
    far = []
    for w in known:
        line = settle.drawn(w)
        for n, (name, a, b) in enumerate(line):
            if name.startswith(MARK):
                left, right = line[n - 1][1:]
                for other, c, d in line[n - 2 :: -1] if n > 1 else ():
                    if ".team" not in other:
                        break
                    left = c
                for other, c, d in line[n + 1 :]:
                    if ".team" not in other and ".grey" not in other:
                        break
                    right = d
                out = max(left - (a + b) / 2, (a + b) / 2 - right, 0)
                if out > 120:
                    far.append((round(out), w, name))
    assert len(far) <= 5, sorted(far, reverse=True)[:30]


@pytest.mark.parametrize("text", ("idea's", "idea’s", "he’d use", "either/or", "yes/use"))
def test_hints_near_marks_never_touch(ours, text):
    settle.start(score.FONT)
    line = [x for x in settle.drawn(text) if x[0].startswith(MARK)]
    assert all(b[1] - a[2] >= 0 for a, b in zip(line, line[1:])), line
