"""Make everything from the data and the drawings: the rules, the font, the web page and the download. `uv run source/make.py`"""

import shutil
import time

import homographs
import ipa
import learn
import page
from words import CACHE, OUT, ROOT

import build


def main():
    if ipa.MODE:
        raise SystemExit("run source/make_ipa.py for the IPA font")
    began = time.time()
    OUT.mkdir(exist_ok=True)
    CACHE.unlink(missing_ok=True)
    for step in (homographs.main, learn.main, build.main):
        step()
        print(f"[{time.time() - began:.0f}s]", flush=True)
    fonts = ROOT / "fonts"
    fonts.mkdir(exist_ok=True)
    for name in ("SaySans.ttf", "SaySans.woff2"):
        shutil.copy(OUT / name, fonts)
    page.main()


if __name__ == "__main__":
    main()
