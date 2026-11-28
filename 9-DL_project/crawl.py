# uv add icrawler ddgs requests
from pathlib import Path
import requests
from icrawler.builtin import BingImageCrawler
from ddgs import DDGS

ROOT = Path("data_web")
QUERIES = {
    "pen": ["pen", "ballpoint pen on desk", "pen in hand"],
    "pencil": ["pencil", "wooden pencil on desk", "pencils"],
    "ruler": ["ruler", "ruler on a desk", "hand holding a ruler", "school ruler plastic"],
    "sharpener": ["pencil sharpener", "pencil sharpener on a desk", "hand holding a pencil sharpener"],
    "eraser": ["eraser stationery", "eraser on a desk", "hand holding an eraser"],
    "marker": ["marker pen", "whiteboard marker on a desk", "hand holding a marker"],
    "multi": ["stationery on a desk", "school supplies flat lay", "pencil case contents"],
}

# 1) Bing
for cls, qs in QUERIES.items():
    for i, q in enumerate(qs):
        BingImageCrawler(storage={"root_dir": str(ROOT / cls / f"bing_{i}")}).crawl(
            keyword=q, max_num=150, min_size=(300, 300))

# 2) DuckDuckGo
for cls, qs in QUERIES.items():
    out = ROOT / cls / "ddg"; out.mkdir(parents=True, exist_ok=True)
    n = 0
    for q in qs:
        for r in DDGS().images(q, max_results=100):
            try:
                resp = requests.get(r["image"], timeout=8)
                if resp.ok and resp.headers.get("content-type", "").startswith("image"):
                    (out / f"{n:05d}.jpg").write_bytes(resp.content); n += 1
            except requests.RequestException:
                pass  # skip dead links