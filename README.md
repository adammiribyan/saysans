# Say Sans

Say Sans is a free font that shows you how to pronounce English words as you read.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="pictures/dark.png">
  <img alt="A passage by Dickens set in Say Sans, with small hints above the letters" src="pictures/light.png">
</picture>

Red letters show the sound. Gray letters are silent. Stress the part in bold. Try it at [adam.am/saysans](https://adam.am/saysans/).

There are three fonts. **Say Sans** writes its hints in English spelling, like "ee" and "oo", and only where a letter doesn't make its usual sound. **Say Sans IPA**, which is in beta, writes them in the International Phonetic Alphabet, for people who can read it. It covers every sound that the letter alone doesn't tell you. **Say Sans UK**, a prototype, writes the same kind of hints as Say Sans for standard southern British English.

This is an early version. Say Sans and Say Sans IPA use General American pronunciation.

## Use it

Download [SaySans.ttf](fonts/SaySans.ttf), [SaySansIPA.ttf](fonts/SaySansIPA.ttf) for the IPA beta, or [SaySansUK.ttf](fonts/SaySansUK.ttf) for the British prototype. On a Mac, double-click it and choose Install. On Windows, right-click it and choose Install. Choose Say Sans from your app's font menu, and set the line spacing to about 1.7 to leave room for the hints.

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

Say Sans IPA has only two settings, all hints or none.

I've tested the font with the text engines in macOS, Chrome and Safari. I haven't tested it on Windows, in Word or in Google Docs yet.

## How it works

The font adds the hints with the same OpenType rules that other fonts use to join letters. There is no neural net in it, and it works offline. These programs build it:

1. `source/words.py` matches letters to sounds. The sounds come from the CMU dictionary, with the corrections in `data/`.
2. `source/learn.py` turns those matches into about 83,000 ordered rules, such as "c before e says s". It checks general rules on words it set aside and turns off the ones that are often wrong. It adds exceptions for common words and tricky spellings.
3. `source/homographs.py` learns when to use each pronunciation of words like "read" and "record". The font looks only at the word before and the word after. If those don't settle it, the word stays plain.
4. `source/letters.py` and `source/signs.py` draw every letter from scratch.
5. `source/build.py` packs it all into one font.

Say Sans IPA is built from the same files. `source/ipa.py` holds its symbols and its spelling choices. It marks a word in full or not at all, so any word it doesn't know stays plain.

Say Sans UK is built from the same drawings, with sounds from the Britfone dictionary instead of CMUdict. `source/uk.py` holds what is British about it. An r is gray where it is silent, as in "car", and black where the next word brings it back, as in "far away". Any word it doesn't know stays plain, unless it is a regular form, like "-s" or "-ing", of a word it knows.

## How the words were checked

Two AI models, GPT and Gemini, wrote down the pronunciation of every marked word without seeing ours. Where both gave the same answer and ours was different, we changed ours. A small neural net, trained from scratch on a Mac, proposed readings for words that had no hints, and we added the ones both models agreed with. The corrections are in `data/heard.txt` and the added words in `data/net.txt`.

## Build it

You need [uv](https://docs.astral.sh/uv/). Each font takes a few minutes.

```sh
uv run source/make.py
uv run pytest
uv run source/score.py
```

Put `SAY=ipa` in front for Say Sans IPA, and use `source/make_ipa.py` to build it. For Say Sans UK, use `SAY=uk` and `source/make_uk.py`, and test it with `SAY=uk uv run pytest tests/test_uk.py`.

`make.py` writes the font to `fonts/` and the web page to `build/site/`. The film on the web page is not in this repository.

## Fix a word

Add or edit a lowercase entry in `data/added.txt`, using the [CMU dictionary's alphabet](http://www.speech.cs.cmu.edu/cgi-bin/cmudict), and build again. This is the entry for "simile":

```
simile S IH1 M AH0 L IY0
```

Some words will still have no hints. You can also open an issue and tell me the word and how you say it.

## What it gets wrong

- For words with two pronunciations, it often doesn't show which one is meant. Codex and Gemini wrote 780 test sentences with such words. The font showed the right pronunciation in 376 and the wrong one in 1. In the other 403 it didn't show which.
- Rare names and new words may have fewer hints, or none.
- In rare cases, hints above neighboring words touch, as in "nuclei Isaiah".
- If a word has a letter that the font doesn't have, like the ḥ in "Aḥmad", some programs take that letter from another font. The rest of the word may then get hints as if it were a word of its own. The same can happen when only a part of a word is in italics or has a link.
- I haven't tested it with English learners in a formal study, and nobody who reads IPA has reviewed Say Sans IPA yet. If you do, please open an issue and tell me what's wrong.

- No British speaker has reviewed Say Sans UK yet. It leaves every word with two pronunciations plain, like "record" and "live", because the data for choosing between them is American.

## Licenses

- The font in `fonts/` is under the [SIL Open Font License 1.1](fonts/OFL.txt). You can use it in personal and paid work.
- The code is under the [Apache License 2.0](LICENSE).
- The data in `data/cmudict`, `data/homographs` and `data/britfone` has its own licenses, in those folders. [CREDITS.txt](CREDITS.txt) has the full notices.
