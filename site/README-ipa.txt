Say Sans IPA 6.2 beta, for American English

Say Sans IPA shows you how to pronounce English words as you read, in the International Phonetic Alphabet.
Red letters show the sound. Gray letters are silent. Stress the part in bold.

INSTALL
On a Mac, double-click SaySansIPA.ttf and choose Install.
On Windows, right-click SaySansIPA.ttf and choose Install.
Choose "Say Sans IPA" from your app's font menu, and set the line spacing to about 1.7 to leave room for the hints.
If your app doesn't support color fonts, the hints may be black or missing.
I've tested the font with the text engines in macOS, Chrome and Safari.
I haven't tested it on Windows, in Word or in Google Docs yet.

ON A WEBSITE
Put SaySansIPA.woff2 next to your stylesheet.
@font-face { font-family: "Say Sans IPA"; src: url(SaySansIPA.woff2) format("woff2"); }
.say { font-family: "Say Sans IPA"; line-height: 1.8; }

NO HINTS
.say { font-variation-settings: "HELP" 0; }
This font shows all the hints or none.

BETA
A word is marked in full or left plain. Some words are still wrong, and nobody who reads IPA has reviewed the font yet.
Please report mistakes at https://github.com/adammiribyan/saysans/issues

LICENSE
Copyright 2026 Adam Miribyan. Say Sans IPA is free and open source under the SIL Open Font License 1.1. See OFL.txt.
Credits for the pronunciation data are in credits.txt.
