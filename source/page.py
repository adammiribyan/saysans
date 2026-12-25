"""Put the web page and the download together in `build/site`: `uv run source/page.py [address] [counter]`

Run make.py first. The address is where the page will live. Link previews need the full address of their picture.
The counter is a Cloudflare Web Analytics token. Without one the page counts nobody.
The film is not kept with the code, so without it the page shows a still picture where the film would play.
"""

import re
import shutil
import sys
import zipfile

from words import OUT, ROOT

COPIED = "page.js OFL.txt credits.txt poster.png poster-dark.png card.jpg geist.woff2 geist-license.txt".split()
FILM = "film.js player.js film.vtt film.mp4 film-dark.mp4".split()
STREAMED = "film film-dark".split()
COUNTER = """<script defer src="https://static.cloudflareinsights.com/beacon.min.js" data-cf-beacon='{"token":"%s"}'></script>"""
PACKED = "OFL.txt credits.txt README.txt".split()


def keep(page, name, wanted):
    """Keep or drop the lines between {{NAME}} and {{/NAME}}."""
    return re.sub(rf"{{{{{name}}}}}\n(.*?){{{{/{name}}}}}\n", r"\1" if wanted else "", page, flags=re.S)


def main(address="", counter=""):
    site, source, fonts = OUT / "site", ROOT / "site", ROOT / "fonts"
    shutil.rmtree(site, ignore_errors=True)
    site.mkdir(parents=True)
    film = all((source / n).exists() for n in FILM + STREAMED)
    page = (source / "index.html").read_text(encoding="utf-8")
    page = keep(page, "PUBLISHED", address).replace("{{ADDRESS}}", address.rstrip("/") + "/")
    page = keep(keep(page, "FILM", film), "STILL", not film).replace("{{COUNTER}}", COUNTER % counter if counter else "")
    (site / "index.html").write_text(page, encoding="utf-8")
    for path in [source / n for n in COPIED + FILM * film] + [fonts / "SaySans.woff2", OUT / "plain.woff2"]:
        shutil.copy(path, site)
    for name in STREAMED * film:
        shutil.copytree(source / name, site / name)
    with zipfile.ZipFile(site / "SaySans.zip", "w", zipfile.ZIP_DEFLATED) as z:
        for path in [source / n for n in PACKED] + [fonts / "SaySans.ttf", fonts / "SaySans.woff2"]:
            z.write(path, f"Say Sans/{path.name}")


if __name__ == "__main__":
    main(*sys.argv[1:])
