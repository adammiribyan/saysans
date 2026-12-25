# Say Sans

Say Sans is a free font that shows you how to pronounce English words as you read.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="pictures/dark.png">
  <img alt="A passage by Dickens set in Say Sans, with small hints above the letters" src="pictures/light.png">
</picture>

Red letters show the sound. Gray letters are silent. Stress the part in bold. The hints use English spellings like "ee" and "oo", not the phonetic alphabet (IPA). Try it at [adam.am/saysans](https://adam.am/saysans/).

This is an early version. It uses General American pronunciation, so the hint for "cough" is "aw".

## Use it

Download [SaySans.ttf](fonts/SaySans.ttf). On a Mac, double-click it and choose Install. On Windows, right-click it and choose Install. Choose Say Sans from your app's font menu, and set the line spacing to about 1.7 to leave room for the hints.

If your app doesn't support color fonts, the hints may be black or missing.

On a website, put [SaySans.woff2](fonts/SaySans.woff2) next to your stylesheet.

```css
@font-face { font-family: "Say Sans"; src: url(SaySans.woff2) format("woff2"); }
.say { font-family: "Say Sans"; line-height: 1.8; }
```

The `HELP` setting controls how many hints you see. At 100 you see all of them. At 0 you see plain text. The most common hints disappear first, and the letters stay in place.

```css
.say { font-variation-settings: "HELP" 60; }
```

I've tested the font with the Mac text system and the browser engines in Chrome and Safari. I haven't tested it on Windows, in Word or in Google Docs yet.

## How it works

The font adds the hints with the same OpenType rules that other fonts use to join letters. It has no neural net or script, and needs no network. These programs build it:

1. `source/words.py` uses the CMU dictionary to match letters to sounds.
2. `source/learn.py` turns those matches into about 69,000 ordered rules, such as "c before e says s". It checks general rules on words it set aside and turns off the ones that are often wrong. It adds exceptions for common words and tricky spellings.
3. `source/homographs.py` learns when to use each pronunciation of words like "read" and "record". The font looks only at the word before and the word after. If those don't settle it, the word stays plain.
4. `source/letters.py` and `source/signs.py` draw every letter from scratch.
5. `source/build.py` packs it all into one font.

## Build it

You need [uv](https://docs.astral.sh/uv/). A build takes about four minutes.

```sh
uv run source/make.py
uv run pytest
uv run source/score.py
```

`make.py` writes the fonts to `fonts/` and the web page to `build/site/`. The film on the web page is not in this repository.

## Fix a word

Add or edit a lowercase entry in `data/added.txt`, using the [CMU dictionary's alphabet](http://www.speech.cs.cmu.edu/cgi-bin/cmudict), and build again. This is the entry for "simile":

```
simile S IH1 M AH0 L IY0
```

Some words will still have no hints. You can also open an issue and tell me the word and how you say it.

## What it gets wrong

- For words with two pronunciations, it often leaves the choice open. Codex and Gemini wrote 780 test sentences with such words. The font left the choice open in 414, showed the right pronunciation in 363 and the wrong one in 3.
- Rare names and new words may have fewer hints, or none.
- Hints on two words next to each other can still touch in rare pairs, such as "nuclei Isaiah".
- I haven't tested it with English learners in a formal study.

## Licenses

- The font in `fonts/` is under the [SIL Open Font License 1.1](fonts/OFL.txt). You can use it in personal and paid work.
- The code is under the [Apache License 2.0](LICENSE).
- The data in `data/cmudict` and `data/homographs` has its own licenses, in those folders. [CREDITS.txt](CREDITS.txt) has the full notices.

Copyright 2026 Adam Miribyan.
