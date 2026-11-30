from pathlib import Path
from collections import Counter, defaultdict
import re

root = Path(r"C:\Tamkeen\9-DL_project\dataset\train")
names = ['eraser', 'marker', 'pen', 'pencil', 'ruler', 'sharpener']
K_CHOSEN = 8                                    # sources with MORE than K boxes are marked crowded

def source(stem):                               # train-val_300_jpg.rf.<hash> -> train-val_300.jpg (Roboflow name)
    s = re.sub(r"[._]rf\..*$", "", stem)
    return re.sub(r"_(jpe?g|png)$", r".\1", s)

src_cls = defaultdict(list)                     # per source: class list of the copy with most boxes
for f in (root / "labels").glob("*.txt"):
    cls = [int(l.split()[0]) for l in f.read_text().splitlines() if l.strip()]
    s = source(f.stem)
    if len(cls) > len(src_cls[s]):
        src_cls[s] = cls

total = Counter(c for v in src_cls.values() for c in v)
print(f"{len(src_cls)} unique sources")
for K in (3, 5, 8):
    drop = [s for s, v in src_cls.items() if len(v) > K]
    left = Counter(c for s, v in src_cls.items() if len(v) <= K for c in v)
    print(f"\nK={K}: remove {len(drop)} sources, keep {len(src_cls) - len(drop)}")
    for i, n in enumerate(names):
        print(f"  {n:10s} boxes {total[i]:5d} -> {left[i]:5d}")

drop = sorted(s for s, v in src_cls.items() if len(v) > K_CHOSEN)
Path("crowded_sources.txt").write_text("\n".join(drop))
print(f"\nwrote crowded_sources.txt ({len(drop)} sources, K={K_CHOSEN})")