"""Make Say Sans UK into build/uk. `SAY=uk uv run source/make_uk.py`"""

import shutil
import time

import homographs
import learn
import uk
from words import CACHE, OUT, ROOT

import build

if __name__ == "__main__":
    if not uk.MODE:
        raise SystemExit("run this with SAY=uk in the environment")
    began = time.time()
    OUT.mkdir(parents=True, exist_ok=True)
    CACHE.unlink(missing_ok=True)
    for step in (homographs.main, learn.main, build.main):
        step()
        print(f"[{time.time() - began:.0f}s]", flush=True)
    for name in ("SaySansUK.ttf", "SaySansUK.woff2"):
        shutil.copy(OUT / name, ROOT / "fonts")
