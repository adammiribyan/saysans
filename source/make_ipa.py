"""Make Say Sans IPA into build/ipa. `SAY=ipa uv run source/make_ipa.py`"""

import shutil
import time

import homographs
import ipa
import learn
from words import CACHE, OUT, ROOT

import build

if __name__ == "__main__":
    if not ipa.MODE:
        raise SystemExit("run this with SAY=ipa in the environment")
    began = time.time()
    OUT.mkdir(parents=True, exist_ok=True)
    CACHE.unlink(missing_ok=True)
    for step in (homographs.main, learn.main, build.main):
        step()
        print(f"[{time.time() - began:.0f}s]", flush=True)
    for name in ("SaySansIPA.ttf", "SaySansIPA.woff2"):
        shutil.copy(OUT / name, ROOT / "fonts")
