import time
from pathlib import Path
import requests
from ddgs import DDGS

ROOT = Path(r"C:\Tamkeen\9-DL_project\data_web")

QUERIES = {
    "pen": ["pen", "ballpoint pen on desk", "pen in hand"],
    "pencil": ["pencil", "wooden pencil on desk", "pencils"],
    "ruler": ["ruler", "ruler on a desk", "hand holding a ruler", "school ruler plastic"],
    "sharpener": ["pencil sharpener", "pencil sharpener on a desk", "hand holding a pencil sharpener"],
    "eraser": ["eraser stationery", "eraser on a desk", "hand holding an eraser"],
    "marker": ["marker pen", "whiteboard marker on a desk", "hand holding a marker"],
}

# 1) NEW: helper goes above the loop. It wraps the SEARCH call, which is what failed.
def ddg_urls(query, n=100):
    for attempt in range(3):                      # retry transient failures
        try:
            return [r["image"] for r in DDGS(timeout=15).images(query, max_results=n)]
        except Exception as e:                    # RequestError, rate limit, etc.
            print(f"ddg failed ({attempt+1}/3) for '{query}': {e}")
            time.sleep(5 * (attempt + 1))
    return []                                     # give up on this query, continue

# 2) The loop now calls the helper instead of DDGS().images(...) directly
for cls, qs in QUERIES.items():
    out = ROOT / cls / "ddg"
    out.mkdir(parents=True, exist_ok=True)
    n = len(list(out.glob("*.jpg")))              # continue numbering on reruns
    for q in qs:
        for url in ddg_urls(q):
            try:
                resp = requests.get(url, timeout=10)
                if resp.ok and resp.headers.get("content-type", "").startswith("image"):
                    n += 1
                    (out / f"{n:05d}.jpg").write_bytes(resp.content)
            except requests.RequestException:
                pass                              # skip dead links
        time.sleep(2)                             # pause between queries to avoid blocking
    print(cls, "->", n, "images")