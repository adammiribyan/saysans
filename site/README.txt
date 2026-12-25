Say Sans 6.1, an early version for American English

Say Sans shows you how to pronounce English words as you read.
Red letters show the sound. Gray letters are silent. Stress the part in bold.

INSTALL
On a Mac, double-click SaySans.ttf and choose Install.
On Windows, right-click SaySans.ttf and choose Install.
Choose "Say Sans" from your app's font menu, and set the line spacing to about 1.7 to leave room for the hints.
If your app doesn't support color fonts, the hints may be black or missing.
I've tested the font with the Mac text system and the browser engines in Chrome and Safari.
I haven't tested it on Windows, in Word or in Google Docs yet.

ON A WEBSITE
Put SaySans.woff2 next to your stylesheet.
@font-face { font-family: "Say Sans"; src: url(SaySans.woff2) format("woff2"); }
.say { font-family: "Say Sans"; line-height: 1.8; }

FEWER HINTS
.say { font-variation-settings: "HELP" 60; }
At 100 you see all the hints. At 0 you see plain text. The most common hints disappear first.
The letters stay in place.

LICENSE
Copyright 2026 Adam Miribyan. Say Sans is free and open source under the SIL Open Font License 1.1. See OFL.txt.
Credits for the pronunciation data are in credits.txt.
