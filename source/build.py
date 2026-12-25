"""Turn the learned rules into a font that helps people read English aloud, using nothing but OpenType tables.

Say Sans marks only what the spelling hides: a small hint where a letter breaks its usual sound, gray for silent letters,
bold for the stressed vowel. No hint ever moves a letter, so text with hints and without them fills the same space.
"""

import collections
import copy
import json
import os
import shutil

import ease
import font as plain
import letters as drawings
from fontTools.colorLib.builder import ColorPaletteType, buildCOLR, buildCPAL
from fontTools.feaLib.builder import addOpenTypeFeaturesFromString
from fontTools.otlLib.maxContextCalc import maxCtxFont
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import TTFont
from fontTools.ttLib.tables import otTables as ot
from homographs import AMBIGUOUS
from marks import looks
from settle import MARK, apart, shifts
from voices import hint, voiced
from wordfreq import top_n_list
from words import OUT

LOW, VOWELS = "abcdefghijklmnopqrstuvwxyz", "aeiouy"
SPLIT, PLAINEST, LIFT = 1000, 60, 96
PALETTES = [["#C23B0A", "#76726C"], ["#FF9466", "#A9A59E"]]
KINDS = ("grey", "strong", "team", "teamstrong")
SHORT = "dr mr mrs ms st jr sr vs etc inc ltd prof dept".split() + list(LOW) + "she we me be".split()
VERSION = "6.100"
STORY = "Say Sans shows pronunciation and stress in American English."
STARTS, READINGS = "VSMTNPB", "123"
EDGES = ["edge"] + [f"edge.{x}" for x in (*STARTS, "endV", "endN", "r1", "r2", "r3", "plain")]


def base_font():
    """The plain letters as a font, with its own feature tables set aside to be joined to ours later."""
    plain.build(OUT / "plain.ttf", family="Say Sans")
    f = TTFont(OUT / "plain.ttf")
    f.flavor = "woff2"
    f.save(OUT / "plain.woff2")
    f = TTFont(OUT / "plain.ttf")
    kept = {t: f[t] for t in ("GSUB", "GPOS", "GDEF")}
    for t in kept.values():
        t.ensureDecompiled(recurse=True)
    for t in kept:
        del f[t]
    return f, kept


def add_glyphs(font, texts, every):
    """Add the word edge, five extra drawings of each letter, and one small zero-width hint per sound.

    Also returns how each changed letter travels back to its plain form, for the HELP slider.
    """
    glyf, hmtx = font["glyf"], font["hmtx"]
    new, moves = {e: (TTGlyphPen(None).glyph(), 0) for e in EDGES}, {}
    for g in every:
        strong, there = voiced(g, drawings.STRESSED)
        silent, back = voiced(g, drawings.SILENT)
        moves |= {f"{g}.strong": there, f"{g}.teamstrong": there, f"{g}.grey": back}
        for kind in (*KINDS, "still"):
            new[f"{g}.{kind}"] = copy.deepcopy(strong if "strong" in kind else silent if kind == "grey" else glyf[g]), hmtx[g][0]
    widths = {}
    for key, text in texts.items():
        drawn, widths[MARK + key] = hint(text)
        new[MARK + key] = drawn, 0
    order = font.getGlyphOrder() + list(new)
    font.setGlyphOrder(order)
    for name, (glyph, advance) in new.items():
        glyf[name] = glyph
        if glyph.numberOfContours:
            glyph.recalcBounds(glyf)
        hmtx[name] = advance, getattr(glyph, "xMin", 0)
    font["maxp"].numGlyphs = len(order)
    font["post"].extraNames, font["post"].mapping = [], {}
    return widths, moves


def class_def(groups):
    cd = ot.ClassDef()
    cd.classDefs = {g: n for n, glyphs in enumerate(groups, 1) for g in glyphs}
    return cd


def extension(kind, tables, flag=0):
    lk = ot.Lookup()
    lk.LookupType, lk.LookupFlag, lk.SubTable = 7, flag, []
    for t in tables:
        t.LookupType = kind
        e = ot.ExtensionSubst()
        e.Format, e.ExtensionLookupType, e.ExtSubTable = 1, kind, t
        lk.SubTable.append(e)
    lk.SubTableCount = len(lk.SubTable)
    return lk


def chain(rules, groups, actions, font):
    """An ordered lookup of (character, exact characters before, exact characters after, action); the first match wins."""
    number, around, tables = {c: n for n, c in enumerate(groups, 1)}, class_def(list(groups.values())), []
    starts = collections.defaultdict(list)
    for c, *rest in rules:
        starts[c].append(rest)
    for c, ordered in starts.items():
        for at in range(0, len(ordered), SPLIT):
            t, cov, group = ot.ChainContextSubst(), ot.Coverage(), ot.ChainSubClassSet()
            t.Format, cov.glyphs = 2, sorted(groups[c], key=font.getGlyphID)
            t.Coverage, t.BacktrackClassDef, t.InputClassDef, t.LookAheadClassDef = cov, around, class_def([groups[c]]), around
            group.ChainSubClassRule = []
            for left, right, action in ordered[at : at + SPLIT]:
                r = ot.ChainSubClassRule()
                r.Backtrack, r.Input, r.LookAhead, r.SubstLookupRecord = [number[x] for x in reversed(left)], [], [number[x] for x in right], []
                if action in actions:
                    s = ot.SubstLookupRecord()
                    s.SequenceIndex, s.LookupListIndex = 0, actions[action]
                    r.SubstLookupRecord.append(s)
                r.BacktrackGlyphCount, r.InputGlyphCount, r.LookAheadGlyphCount, r.SubstCount = len(r.Backtrack), 1, len(r.LookAhead), len(r.SubstLookupRecord)
                group.ChainSubClassRule.append(r)
            group.ChainSubClassRuleCount = len(group.ChainSubClassRule)
            t.ChainSubClassSet, t.ChainSubClassSetCount = [None, group], 2
            tables.append(t)
    return extension(6, tables, 8)


def numbers(two):
    """A number for each reading of each two-way word. Styles ss01 to ss03 ask for one by number, and ss04 asks for none."""
    out = {}
    for key in sorted(two["paths"]):
        h, r = key.split("|")
        out.setdefault(h, {})[r] = len(out.get(h, {})) + 1
    return out


def add_rules(font, rules, letters):
    """Clues between words, then two-way words, then the rules for every letter, then the tidying lookups."""
    gsub, two = font["GSUB"].table, json.load(open(OUT / "homographs.json"))
    lookups, actions = gsub.LookupList.Lookup, {}
    outcomes = {looks(c, s) for c, rs in rules.items() for _, _, s in rs} | {looks(c, s) for r, p in two["paths"].items() for c, s in zip(r.split("|")[0], p)}
    for kind, text in sorted(outcomes - {("", None)}, key=str):
        t = ot.MultipleSubst()
        t.Format, t.mapping = 1, {g: [f"{g}.{kind}" if kind else g] + ([MARK + text] if text else []) for gs in letters.values() for g in gs}
        actions[kind, text] = len(lookups)
        lookups.append(extension(2, [t]))
    for e in EDGES[1:]:
        t = ot.SingleSubst()
        t.mapping = {x: e for x in EDGES}
        actions[e] = len(lookups)
        lookups.append(extension(1, [t]))
    shapes = {c: [f"{g}{k}" for g in letters[c] for k in ("", *("." + k for k in KINDS))] for c in letters} | {"'": ["quotesingle", "quoteright"], " ": ["space"]}
    anywhere = shapes | {"#": EDGES}
    exact = shapes | {"#": ["edge"]} | {k: [f"edge.{k}"] for k in STARTS} | {"<": ["edge.endV"], ">": ["edge.endN"]} | {k: [f"edge.r{k}"] for k in READINGS}
    before, after = two["clues"]
    clues = [("#", f"#{w}# ", "", f"edge.{k}") for w, k in before.items()] + [("#", "", f" #{w}#", f"edge.end{k}") for w, k in after.items()]
    decide, spoken, numbered = [], [], numbers(two)
    for h, a, b, r in two["table"]:
        n = numbered[h][r]
        decide.append(("#" if a == "0" else a, "", h + {"0": "#", "V": "<", "N": ">"}[b], f"edge.r{n}"))
    for h, rs in numbered.items():
        for r, n in rs.items():
            for i, (c, s) in enumerate(zip(h, two["paths"][f"{h}|{r}"])):
                spoken.append((c, str(n) + h[:i], h[i + 1 :], looks(c, tuple(s))))
    spoken = [(c, a, b + end, x) for c, a, b, x in spoken for end in ("#", a[0])]
    every_end = {k: v for k, v in exact.items() if k not in "#<>"} | {"#": ["edge", "edge.endV", "edge.endN"]}
    told = [lookups[actions[f"edge.r{n}"]] for n in READINGS] + [lookups[actions["edge.plain"]]]
    new = [chain(clues, anywhere, actions, font), chain(decide, exact, actions, font), *told, chain(spoken, every_end, actions, font)]
    new.append(chain([(c, a, b, looks(c, s)) for c in LOW for a, b, s in rules[c][::-1]], anywhere, actions, font))
    main = len(lookups)
    lookups.extend(new)
    old = gsub.FeatureList.FeatureRecord[0].Feature.LookupListIndex
    edges, tidy = old[:4], old[4:]
    lookups.extend(lookups[i] for i in tidy)
    gsub.LookupList.LookupCount = len(lookups)
    chosen = {f"ss0{n + 1}": main + 2 + n for n in range(len(told))}
    for rec in gsub.FeatureList.FeatureRecord:
        rec.Feature.LookupListIndex = [chosen[rec.FeatureTag]] if rec.FeatureTag in chosen else [n for n in edges + list(range(main, len(lookups))) if n not in chosen.values()]
        rec.Feature.LookupCount = len(rec.Feature.LookupListIndex)


def features(font, widths, letters, top, used, crowded, ends):
    """Word edges, tidying of letter teams and familiar spellings, and the positions of every label."""
    hmtx, every = font["hmtx"], [g for gs in letters.values() for g in gs]

    def some(chars, *kinds):
        return "[" + " ".join(g + ("." + k if k else "") for c in chars for g in letters[c] for k in kinds or ("",)) + "]"

    inks = [g + s for g in every for s in ("", ".strong")]
    bases = " ".join(g + s for g in every for s in ("", *("." + k for k in KINDS)))
    sounded, consonants = ("", "strong"), "".join(c for c in LOW if c not in VOWELS)
    say = lambda *keys: "[" + " ".join(MARK + k for k in keys if MARK + k in widths) + "]"
    doubles = "".join(f"sub {some(c)} {some(c, 'grey')}' by {some(c)}; sub {some(c, 'grey')}' {some(c)} by {some(c)};" for c in consonants)
    tidy = f"""
 lookup TEAMS {{ lookupflag IgnoreMarks;
  sub {some(VOWELS, '', 'team')} {some(VOWELS + 'w', 'grey')}' by {some(VOWELS + 'w', 'team')};
  sub {some(VOWELS, 'strong', 'teamstrong')} {some(VOWELS + 'w', 'grey')}' by {some(VOWELS + 'w', 'teamstrong')};
  {doubles}
  sub {some('n')} {some('g', 'grey')}' by {some('g')}; sub {some('c')} {some('k', 'grey')}' by {some('k')};
 }} TEAMS;
 lookup PAIRS {{ lookupflag 0;
  sub {some(VOWELS, 'team')}' {some(VOWELS, 'team')} {some('r', 'strong')} by {some(VOWELS, 'teamstrong')};
  sub {some(VOWELS, 'team')}' {some('r', 'strong')} by {some(VOWELS, 'teamstrong')};
 }} PAIRS;"""
    regular = [("a", "ay", "iy"), ("e", "ee", "e"), ("o", "oo", "o"), ("o", "oh", "a"), ("a", "aw", "uw"), ("o", "ow", "uw"), ("o", "oy", "iy")]
    drop = "lookup DROP { " + "".join(f"sub {g} {m} by {g};" for g, m in used) + " } DROP;"
    tidy += f""" lookup FAMILIAR {{
  sub {some('t', *sounded)}' lookup DROP {say('th')}'; sub {some('aeiour', *sounded)}' lookup DROP {say('er')}';
  sub {some('s')}' lookup DROP {say('sh')}' {some('h', 'team')}; sub {some('c')}' lookup DROP {say('ch')}' {some('h', 'team')};
  sub {some('eiu', 'team', 'teamstrong')} {some('r', *sounded)}' lookup DROP {say('ur')}';
  {"".join(f"sub {some(a, *sounded)}' lookup DROP {say(text)}' {some(b, 'team', 'teamstrong')};" for a, text, b in regular)}
  {"".join(f"ignore sub {some(c, *sounded)}' {say(*t)}' {some(VOWELS + 'w', 'team', 'teamstrong')}; sub {some(c, *sounded)}' lookup DROP {say(*t)}';" for c, t in (("a", ("a",)), ("e", ("e",)), ("i", ("i",)), ("o", ("ah", "aw"))))}
 }} FAMILIAR;"""
    halt = [n for c, n in sorted(font.getBestCmap().items()) if chr(c).isdigit() or chr(c) in "@_" or c > 127 and chr(c).isalpha()]
    inside = f"[{' '.join(inks)}]"
    slide = lambda runs: "".join("pos " + " ".join(f"{g}' <{dict(moves)[n]} 0 0 0>" if n in dict(moves) else f"{g}'" for n, g in enumerate(run)) + ";" for run, moves in runs) or f"pos {next(iter(widths))} 0;"
    sets = "".join(f'feature ss0{n} {{ featureNames {{ name "{label}"; }}; sub edge by {e}; }} ss0{n};' for n, (e, label) in enumerate((("edge.r1", "First reading"), ("edge.r2", "Second reading"), ("edge.r3", "Third reading"), ("edge.plain", "No reading")), 1))
    return f"""
languagesystem DFLT dflt; languagesystem latn dflt;
@L=[{" ".join(every)}]; @Q=[quotesingle quoteright]; @LOW=[{" ".join(every[::2])}]; @UP=[{" ".join(every[1::2])}]; @LOWS=[{" ".join(g + ".still" for g in every[::2])}]; @UPS=[{" ".join(g + ".still" for g in every[1::2])}];
@S=[@LOWS @UPS]; @HALT=[@S {" ".join(halt)}]; @Z=[{" ".join(g + ".still" for g in every)}];
{"".join(f"markClass {m} <anchor {w // 2} 0> @SAY;" for m, w in widths.items())}
{"".join(f"markClass {m} <anchor {w // 2} 0> @MID;" for m, w in widths.items())}
lookup OPEN {{ {"".join(f"sub {g} by edge {g};" for g in every)} }} OPEN;
lookup SHUT {{ {"".join(f"sub {g} by {g} edge;" for g in every)} }} SHUT;
{drop}
feature ccmp {{
 lookup STILL {{ sub @UP' @UP by @UPS; sub @LOW @UP' by @UPS; sub @HALT @L' by @Z; sub @S @Q @L' by @Z; ignore sub [@L @Q] @L' hyphen; ignore sub [@L @Q] @L' @L hyphen; sub @L' hyphen by @Z; sub @L' @L hyphen by @Z; }} STILL;
 lookup BACK {{ rsub @L' @HALT by @Z; rsub @L' @Q @S by @Z; }} BACK;
 lookup STARTS {{ ignore sub @L @L'; ignore sub @L @Q @L'; sub @L' lookup OPEN; }} STARTS;
 lookup ENDS {{ ignore sub @L' @L; ignore sub @L' @Q @L; sub @L' lookup SHUT; }} ENDS;
 {tidy}
 lookup SWEEP {{ {"".join(f"sub {e} by NULL;" for e in EDGES)} }} SWEEP;
}} ccmp;
{sets}
{"".join(f"markClass {m} <anchor {w // 2} 0> @THIN;" for m, w in widths.items())}
lookup BETWEEN {{ {"".join(f"pos base {g} <anchor {(hmtx[g][0] + 560) // 2} {top}> mark @MID;" for g in inks)} }} BETWEEN;
lookup BESIDE {{ {"".join(f"pos base {g} <anchor {(hmtx[g][0] + 260) // 2} {top}> mark @THIN;" for g in inks)} }} BESIDE;
feature mark {{
 lookup CENTRE {{ {"".join(f"pos base {g} <anchor {hmtx[g][0] // 2} {top}> mark @SAY;" for g in inks)} }} CENTRE;
 lookup OVER {{ pos {inside} [{" ".join(widths)}]' lookup BETWEEN {some('aeouywh', 'team', 'teamstrong')};
  pos {inside} [{" ".join(widths)}]' lookup BESIDE {some('i', 'team', 'teamstrong')}; }} OVER;
 lookup SETTLE {{ {slide(crowded)} }} SETTLE;
 lookup APART {{ {slide(ends)} }} APART;
}} mark;
table GDEF {{ GlyphClassDef [{bases} {' '.join(EDGES)} {' '.join(g + '.still' for g in every)} space quotesingle quoteright], , [{" ".join(widths)}], ; }} GDEF;
"""


def widen(table, letters):
    """Give every new drawing of a letter the kerning of the letter it came from."""
    more = {g: [f"{g}.{k}" for k in (*KINDS, "still")] for gs in letters.values() for g in gs}
    grow = lambda names: [x for g in names for x in (g, *more.get(g, ()))]
    for lookup in table.LookupList.Lookup:
        for sub in lookup.SubTable:
            sub = getattr(sub, "ExtSubTable", sub)
            if sub.LookupType != 2:
                continue
            if sub.Format == 1:
                sets = dict(zip(sub.Coverage.glyphs, sub.PairSet))
                for one in sub.PairSet:
                    one.PairValueRecord = [r for old in one.PairValueRecord for r in [old, *(renamed(old, x) for x in more.get(old.SecondGlyph, ()))]]
                sub.Coverage.glyphs = grow(sub.Coverage.glyphs)
                sub.PairSet = [sets[g if g in sets else g.rsplit(".", 1)[0]] for g in sub.Coverage.glyphs]
            else:
                sub.Coverage.glyphs = grow(sub.Coverage.glyphs)
                for d in (sub.ClassDef1, sub.ClassDef2):
                    d.classDefs = {x: n for g, n in d.classDefs.items() for x in (g, *more.get(g, ()))}


def renamed(record, second):
    out = copy.copy(record)
    out.SecondGlyph = second
    return out


def rejoin(font, kept, letters):
    """Put the source font's own features back beside ours, for every language it knows."""
    order = font.getGlyphID
    widen(kept["GPOS"].table, letters)
    for tag in ("GSUB", "GPOS"):
        ours, theirs = font[tag].table, kept[tag].table
        start = len(ours.LookupList.Lookup)
        for lookup in theirs.LookupList.Lookup:
            for sub in lookup.SubTable:
                shift_records(getattr(sub, "ExtSubTable", sub), start)
            for sub in lookup.SubTable:
                cover = getattr(getattr(sub, "ExtSubTable", sub), "Coverage", None)
                if cover and lookup.LookupType == 2 and tag == "GPOS":
                    resort(getattr(sub, "ExtSubTable", sub), order)
        ours.LookupList.Lookup.extend(theirs.LookupList.Lookup)
        ours.LookupList.LookupCount = len(ours.LookupList.Lookup)
        mine = {r.FeatureTag: r.Feature for r in ours.FeatureList.FeatureRecord}
        records, made = [], {}

        def feature(name, lookups):
            key = name, tuple(lookups)
            if key not in made:
                r = ot.FeatureRecord()
                r.FeatureTag, r.Feature = name, ot.Feature()
                r.Feature.FeatureParams = mine[name].FeatureParams if name in mine else None
                r.Feature.LookupListIndex, r.Feature.LookupCount = list(lookups), len(lookups)
                made[key] = r
                records.append(r)
            return made[key]

        plans = []
        for script in theirs.ScriptList.ScriptRecord:
            for lang in [script.Script.DefaultLangSys, *(x.LangSys for x in script.Script.LangSysRecord)]:
                wanted = {name: list(f.LookupListIndex) for name, f in mine.items()}
                for n in lang.FeatureIndex:
                    r = theirs.FeatureList.FeatureRecord[n]
                    if r.FeatureTag != "aalt":
                        wanted[r.FeatureTag] = sorted({*wanted.get(r.FeatureTag, []), *(start + x for x in r.Feature.LookupListIndex)})
                plans.append((lang, [feature(k, v) for k, v in sorted(wanted.items())]))
        records.sort(key=lambda r: r.FeatureTag)
        for lang, chosen in plans:
            lang.FeatureIndex = sorted(next(n for n, r in enumerate(records) if r is c) for c in chosen)
            lang.FeatureCount = len(lang.FeatureIndex)
        ours.ScriptList, ours.FeatureList.FeatureRecord, ours.FeatureList.FeatureCount = theirs.ScriptList, records, len(records)
    classes = kept["GDEF"].table
    classes.GlyphClassDef.classDefs |= font["GDEF"].table.GlyphClassDef.classDefs
    font["GDEF"] = kept["GDEF"]


def shift_records(sub, by):
    """Lookups that call other lookups do it by number, so the numbers move when the lists are joined."""
    for name in ("SubstLookupRecord", "PosLookupRecord"):
        for r in getattr(sub, name, None) or []:
            r.LookupListIndex += by
    for group in ("ChainSubRuleSet", "ChainSubClassSet", "SubRuleSet", "SubClassSet", "ChainSubRule", "ChainSubClassRule", "SubRule", "SubClassRule"):
        for x in getattr(sub, group, None) or []:
            if x is not None:
                shift_records(x, by)


def resort(sub, order):
    glyphs = sub.Coverage.glyphs
    if sub.Format == 1:
        pairs = sorted(zip(glyphs, sub.PairSet), key=lambda x: order(x[0]))
        sub.Coverage.glyphs, sub.PairSet = [g for g, _ in pairs], [p for _, p in pairs]
        for one in {id(p): p for p in sub.PairSet}.values():
            one.PairValueRecord.sort(key=lambda r: order(r.SecondGlyph))
            one.PairValueCount = len(one.PairValueRecord)
        sub.PairSetCount = len(sub.PairSet)
    else:
        sub.Coverage.glyphs = sorted(glyphs, key=order)


def finish(font, name, top):
    """Line spacing, names and the other facts applications read."""
    glyf, os2 = font["glyf"], font["OS/2"]
    inked = {n: glyf[n] for n in font.getGlyphOrder() if glyf[n].numberOfContours}
    tops, lows = [g.yMax + top * n.startswith(MARK) for n, g in inked.items()], [g.yMin for g in inked.values()]
    font["hhea"].ascent = os2.sTypoAscender = max(tops) + 14
    os2.usWinAscent, os2.usWinDescent = max(max(tops), os2.sTypoAscender), max(-min(lows), os2.usWinDescent)
    os2.fsSelection |= 1 << 7
    os2.recalcAvgCharWidth(font)
    names, compact = font["name"], name.replace(" ", "")
    for rec in list(names.names):
        if rec.platformID == 1:
            names.removeNames(platformID=1)
        if rec.nameID in (1, 2, 3, 4, 5, 6, 7, 10, 16, 17, 25):
            names.removeNames(nameID=rec.nameID)
    for i, text in {1: name, 2: "Regular", 3: f"{VERSION};{compact}-Regular", 4: f"{name} Regular", 5: f"Version {VERSION}", 6: f"{compact}-Regular", 10: STORY}.items():
        names.setName(text, i, 3, 1, 0x409)
    font["head"].fontRevision = float(VERSION)


def build(name, crowded=(), ends=()):
    """One font: `crowded` lists the runs of hints to slide apart inside words, `ends` those between words."""
    rules = {c: [(a, b, None if s is None else tuple(s)) for a, b, s in rs] for c, rs in json.load(open(OUT / "rules.json")).items()}
    two = json.load(open(OUT / "homographs.json"))
    if len(AMBIGUOUS) < 150:
        raise SystemExit("the list of two-way words did not load")
    alone = SHORT + sorted(AMBIGUOUS) + two["also"] + [w for w in top_n_list("en", PLAINEST) if w.isascii() and w.isalpha()] + ["i'm", "i've", "i'll", "i'd"]
    for w in alone:
        for i, c in enumerate(w):
            if c != "'":
                rules[c].append(("#" + w[:i], w[i + 1 :] + "#", None))
    font, kept = base_font()
    cmap = font.getBestCmap()
    letters = {c: [cmap[ord(c)], cmap[ord(c.upper())]] for c in LOW}
    every = [g for gs in letters.values() for g in gs]
    seen = {(c, *looks(c, s)) for c, rs in rules.items() for _, _, s in rs} | {(c, *looks(c, tuple(s))) for r, p in two["paths"].items() for c, s in zip(r.split("|")[0], p)}
    widths, moves = add_glyphs(font, {t: "ur" if t == "er" else t for t in sorted({t for _, _, t in seen if t})}, every)
    top = drawings.PLAIN.asc + LIFT
    used = sorted({(g + ("." + k if k else ""), MARK + t) for c, k, t in seen if t for g in letters[c]})
    addOpenTypeFeaturesFromString(font, features(font, widths, letters, top, used, crowded, ends))
    add_rules(font, rules, letters)
    rejoin(font, kept, letters)
    colour = {m: [(m, 0)] for m in widths} | {f"{g}.grey": [(f"{g}.grey", 1)] for g in every}
    shades = [[tuple(int(c[n : n + 2], 16) / 255 for n in (1, 3, 5)) + (1.0,) for c in p] for p in PALETTES]
    font["COLR"], font["CPAL"] = buildCOLR(colour, version=0, glyphMap=font.getReverseGlyphMap()), buildCPAL(shades, paletteTypes=[ColorPaletteType.USABLE_WITH_LIGHT_BACKGROUND, ColorPaletteType.USABLE_WITH_DARK_BACKGROUND])
    finish(font, name, top)
    font["OS/2"].usMaxContext = maxCtxFont(font)
    ease.add(font, moves, {m: m.removeprefix(MARK) for m in widths})
    sizes = []
    for flavour in (None, "woff2"):
        font.flavor = flavour
        path = OUT / f"{name.replace(' ', '')}.{flavour or 'ttf'}"
        font.save(path)
        sizes.append(f"{path.name} {path.stat().st_size / 1024:.0f} KB")
    print(sum(map(len, rules.values())), "rules,", len(widths), "labels,", ", ".join(sizes), flush=True)


def main():
    """Build once, see which hints touch, build again with those moved apart, and repeat for words a shorter rule got wrong."""
    os.environ.setdefault("SOURCE_DATE_EPOCH", "1798000000")
    ready, crowded = OUT / "SaySans.ttf", OUT / "crowded.ttf"
    build("Say Sans")
    shutil.copy(ready, crowded)
    build("Say Sans", shifts(crowded)[0])
    missed = []
    while left := [j for j in shifts(ready)[1] if j not in missed]:
        print(f"{len(left)} words to space again")
        missed += left
        build("Say Sans", shifts(crowded, missed)[0])
    build("Say Sans", shifts(crowded, missed)[0], apart(ready))


if __name__ == "__main__":
    main()
