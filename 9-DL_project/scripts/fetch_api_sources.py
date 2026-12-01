import os, time
from pathlib import Path
import requests
from dotenv import load_dotenv

load_dotenv()

ROOT = Path(r"C:\Tamkeen\9-DL_project\data_web\api")   # output: data_web/<class>/
MAX_PER_QUERY = 40                                 # images per source per query
SESSION = requests.Session()
SESSION.headers["User-Agent"] = "StationeryDatasetBot/0.1 (student project; your_email@example.com)"

QUERIES = {
    "ruler": ["ruler on desk", "hand holding ruler", "school ruler"],
    "sharpener": ["pencil sharpener", "pencil sharpener on desk"],
    "eraser": ["eraser stationery", "hand holding eraser"],
    "marker": ["marker pen", "whiteboard marker", "permanent marker on desk"],
    "multi": ["stationery on desk", "school supplies flat lay", "pencil case contents"],
}

# PEXELS_KEY = os.getenv("PEXELS_KEY")
PIXABAY_KEY = os.getenv("PIXABAY_KEY")
# FLICKR_KEY = os.getenv("FLICKR_KEY")


def get_json(url, **kw):
    """GET -> JSON, or None on any failure (so one bad source never stops the run)."""
    try:
        r = SESSION.get(url, timeout=20, **kw)
        r.raise_for_status()
        return r.json()
    except (requests.RequestException, ValueError) as e:
        print(f"  request failed: {url[:60]}... ({e})")
        return None


# ---- each source is a generator that yields image URLs -------------------
def pexels(q):
    if not PEXELS_KEY: return
    n, page = 0, 1
    while n < MAX_PER_QUERY:
        d = get_json("https://api.pexels.com/v1/search",
                     headers={"Authorization": PEXELS_KEY},
                     params={"query": q, "per_page": 40, "page": page})
        if not d or not d.get("photos"): return
        for p in d["photos"]:
            yield p["src"]["large"]                 # ~940 px wide
            n += 1
        page += 1


def pixabay(q):
    if not PIXABAY_KEY: return
    d = get_json("https://pixabay.com/api/",
                 params={"key": PIXABAY_KEY, "q": q, "image_type": "photo",
                         "per_page": min(MAX_PER_QUERY, 100), "safesearch": "true"})
    for h in (d or {}).get("hits", []):
        yield h["largeImageURL"]                    # 1280 px


def wikimedia(q):                                   # no key needed
    params = {"action": "query", "format": "json", "generator": "search",
              "gsrsearch": q, "gsrnamespace": 6, "gsrlimit": 50,
              "prop": "imageinfo", "iiprop": "url|mime", "iiurlwidth": 1280}
    n = 0
    while n < MAX_PER_QUERY:
        d = get_json("https://commons.wikimedia.org/w/api.php", params=params)
        if not d: return
        for pg in d.get("query", {}).get("pages", {}).values():
            info = (pg.get("imageinfo") or [{}])[0]
            if info.get("mime") in ("image/jpeg", "image/png") and info.get("thumburl"):
                yield info["thumburl"]
                n += 1
        if "continue" not in d: return
        params.update(d["continue"])                # next result page


def flickr(q):
    if not FLICKR_KEY: return
    d = get_json("https://www.flickr.com/services/rest/",
                 params={"method": "flickr.photos.search", "api_key": FLICKR_KEY,
                         "text": q, "media": "photos", "safe_search": 1,
                         "license": "1,2,3,4,5,6,7,9,10",     # CC / public domain only
                         "extras": "url_l,url_c,url_m", "sort": "relevance",
                         "per_page": min(MAX_PER_QUERY, 100),
                         "format": "json", "nojsoncallback": 1})
    for p in (d or {}).get("photos", {}).get("photo", []):
        url = p.get("url_l") or p.get("url_c") or p.get("url_m")
        if url:
            yield url


SOURCES = {
            #"pexels": pexels, 
            "pixabay": pixabay,
            "wikimedia": wikimedia,
            #"flickr": flickr
        }
EXT = {"image/jpeg": ".jpg", "image/png": ".png", "image/webp": ".webp"}


def download(url, out_dir, prefix):
    try:
        r = SESSION.get(url, timeout=20)
    except requests.RequestException:
        return False
    ext = EXT.get(r.headers.get("content-type", "").split(";")[0])
    if not r.ok or ext is None:
        return False
    n = len(list(out_dir.glob(f"{prefix}_*"))) + 1  # continue numbering on reruns
    (out_dir / f"{prefix}_{n:05d}{ext}").write_bytes(r.content)
    return True


for cls, queries in QUERIES.items():
    out = ROOT / cls
    out.mkdir(parents=True, exist_ok=True)
    seen = set()                                     # skip same URL from repeated queries
    for q in queries:
        for name, source in SOURCES.items():
            got = 0
            for url in source(q):
                if url in seen: continue
                seen.add(url)
                got += download(url, out, name)
                time.sleep(0.3)                      # be polite, stay under rate limits
            print(f"{cls:10s} | {q:28s} | {name:9s} | {got} saved")