#!/usr/bin/env python3
"""Find, crop and save a photo for each story and section of an edition.

Usage: PIXABAY_KEY=... python3 tools/fetch_pictures.py [YYYY-MM-DD]     (default: the latest edition)

Runs in GitHub Actions (.github/workflows/pictures.yml) after an edition is pushed. The key comes
only from the PIXABAY_KEY secret and is never printed or written to a file. For every article the
editor supplies "picture_query": a list of search phrases, best first. The photo is cropped to the
slot, turned grey and saved as a plain baseline JPEG: no dithering, the reader's firmware does that.

Writes p/<article id>.jpg and p/sec_<section id>.jpg and a "picture" entry on each article and
section of index.json, in editions/archive/<date> and, when it is the same date, editions/latest.
Nothing here can break an edition: a story without a photo simply has no "picture" entry.
"""
import io
import json
import os
import re
import shutil
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

from PIL import Image, ImageFilter, ImageOps

root = Path(__file__).resolve().parent.parent
ed = root / "editions"
cfg = json.loads((root / "config.json").read_text())["pictures"]
W = cfg["width"]
KEY = os.environ.get("PIXABAY_KEY", "").strip()
UA = "GodfreyGazette/1.0 (personal e-ink newspaper)"


def fetch(url):
    """Bytes of url. Errors never include the address, because API addresses carry the key."""
    for attempt in (1, 2, 3):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": UA}), timeout=30) as r:
                return r.read(8_000_000)
        except urllib.error.HTTPError as e:
            code = e.code
            if code not in (429, 500, 502, 503) or attempt == 3:
                raise RuntimeError(f"HTTP {code}") from None
        except (urllib.error.URLError, TimeoutError, OSError):
            if attempt == 3:
                raise RuntimeError("no answer") from None
        time.sleep(20 if attempt == 2 else 5)


def search(q):
    args = {"key": KEY, "q": q[:100], "image_type": "photo", "orientation": "horizontal",
            "safesearch": "true", "min_width": 1000, "per_page": 40}
    return json.loads(fetch("https://pixabay.com/api/?" + urllib.parse.urlencode(args))).get("hits", [])


def stems(s):
    return {re.sub(r"(ies|es|s)$", "", w) for w in re.findall(r"[a-z0-9]+", s.lower()) if len(w) > 2}


def pick(q, used):
    """The first unused hit whose tags hold every word of the phrase, else most of them."""
    words, best = stems(q), None
    for h in search(q):
        if h["id"] in used or h.get("isAiGenerated") or h.get("isLowQuality") or h.get("isGRated") is False:
            continue
        if h.get("webformatWidth", 0) < W or h["webformatWidth"] / max(1, h["webformatHeight"]) < 1.2:
            continue
        tags = stems(h.get("tags", ""))
        if tags & stems(" ".join(cfg["avoid_tags"])):
            continue
        score = len(words & tags) / max(1, len(words))
        if score == 1:
            return h
        if score >= 0.5 and (best is None or score > best[0]):
            best = (score, h)
    return best and best[1]


def band(g, h, peak):
    """The h rows with the most detail, leaning to the spot peak (0 top, 1 bottom) of the free room."""
    room = g.height - h
    if room <= 0:
        return g
    rows = g.filter(ImageFilter.FIND_EDGES).resize((1, g.height), Image.BOX).tobytes()
    top = max(range(room + 1), key=lambda t: sum(rows[t:t + h]) * (1 - 0.5 * abs(t / room - peak)))
    return g.crop((0, top, W, top + h))


def crop(im, h):
    """Grey, scaled to the slot width. A banner is cut from the story picture, so both show one subject."""
    g = ImageOps.autocontrast(im.convert("L"), cutoff=1)
    tall = max(h, cfg["story_height"])
    g = g.resize((W, max(tall, round(g.height * W / g.width))), Image.LANCZOS)
    g = band(g, tall, 0.45)
    if h < tall:
        g = band(g, h, 0.3)                       # heads and roofs sit high, so lean up
    # lift the mid tones a little: the panel renders greys darker than a screen does
    gamma = cfg["gamma"]
    return g.point([round(255 * (i / 255) ** (1 / gamma)) for i in range(256)])


def save(im, h, path):
    path.parent.mkdir(parents=True, exist_ok=True)
    for q in (72, 62, 52, 42):
        buf = io.BytesIO()
        crop(im, h).save(buf, "JPEG", quality=q, optimize=True, progressive=False)
        if buf.tell() <= cfg["max_bytes"]:
            break
    path.write_bytes(buf.getvalue())


def ascii_name(s):
    return re.sub(r"[^\x20-\x7e]", "", str(s)).strip()[:24] or "Unknown"


def main():
    latest = json.loads((ed / "latest" / "index.json").read_text())
    date = sys.argv[1] if len(sys.argv) > 1 and sys.argv[1] else latest["date"]
    if not re.fullmatch(r"\d{4}-\d\d-\d\d", date):
        sys.exit("the date must look like YYYY-MM-DD")
    home = ed / "archive" / date
    idx = json.loads((home / "index.json").read_text())

    have = [(home / t["picture"]["file"]).exists() if t.get("picture") else False
            for sec in idx["sections"] for t in [sec, *sec["articles"]]]
    if all(have):
        print(f"{date}: every story and section already has its photo")
        return 0
    if not KEY:
        print("::error::PIXABAY_KEY is not set, so this edition has no pictures. "
              "Add it under Settings, Secrets and variables, Actions.")
        return 1

    used = set()                                  # no photo twice within the kept editions
    for f in (ed / "archive").glob("*/index.json"):
        for s in json.loads(f.read_text())["sections"]:
            used |= {a["picture"]["id"] for a in s["articles"] if a.get("picture")}

    def find(queries, label):
        for q in queries:
            try:
                h = pick(q, used)
                if not h:
                    continue
                im = Image.open(io.BytesIO(fetch(h["webformatURL"])))
                im.load()
            except Exception as e:                # one bad photo never stops the rest
                print(f"{label}: '{q}' failed ({type(e).__name__}: {e})" if isinstance(e, RuntimeError)
                      else f"{label}: '{q}' failed ({type(e).__name__})")
                continue
            used.add(h["id"])
            print(f"{label}: '{q}' -> {h['id']} [{ascii(h.get('tags', ''))[:70]}]")
            return h, im
        print(f"{label}: no photo")
        return None, None

    def entry(h, file, height):
        return {"file": file, "w": W, "h": height, "credit": f"{ascii_name(h.get('user'))}, Pixabay",
                "id": h["id"], "page": h.get("pageURL", "")}

    count = total = 0
    for sec in idx["sections"]:
        for a in sec["articles"]:
            total += 1
            if a.get("picture") and (home / a["picture"]["file"]).exists():
                count += 1
                continue
            a.pop("picture", None)
            h, im = find(a.get("picture_query") or [], a["id"])
            if not h:
                continue
            count += 1
            f = f"p/{a['id']}.jpg"
            save(im, cfg["story_height"], home / f)
            a["picture"] = entry(h, f, cfg["story_height"])
            if a is sec["articles"][0]:           # the section banner is its top story's photo
                f = f"p/sec_{sec['id']}.jpg"
                save(im, cfg["banner_height"], home / f)
                sec["picture"] = entry(h, f, cfg["banner_height"])
        if not (sec.get("picture") and (home / sec["picture"]["file"]).exists()):
            sec.pop("picture", None)              # top story has no photo: a general one for the section
            h, im = find(cfg["section_queries"].get(sec["id"], []), sec["id"])
            if h:
                f = f"p/sec_{sec['id']}.jpg"
                save(im, cfg["banner_height"], home / f)
                sec["picture"] = entry(h, f, cfg["banner_height"])

    text = json.dumps(idx, ensure_ascii=True)
    (home / "index.json").write_text(text)
    if latest["date"] == date:
        (ed / "latest" / "index.json").write_text(text)
        shutil.rmtree(ed / "latest" / "p", ignore_errors=True)
        if (home / "p").exists():
            shutil.copytree(home / "p", ed / "latest" / "p")
    print(f"{date}: {count} of {total} stories have a photo")
    return 0


if __name__ == "__main__":
    sys.exit(main())
