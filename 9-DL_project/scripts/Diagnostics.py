from pathlib import Path
from collections import Counter

root = Path(r"C:\Tamkeen\9-DL_project\dataset_new\train")
names = ['eraser', 'marker', 'pen', 'pencil', 'ruler', 'sharpener']

for split in ["train", "valid", "test"]:
    imgs = list((root / split / "images").glob("*"))
    cnt, empty = Counter(), 0
    for lbl in (root / split / "labels").glob("*.txt"):
        lines = [l.split()[0] for l in lbl.read_text().splitlines() if l.strip()]
        empty += (len(lines) == 0)
        cnt.update(int(c) for c in lines)
    total = sum(cnt.values())
    print(f"\n{split}: {len(imgs)} images, {total} boxes, {empty} empty labels")
    for i, n in enumerate(names):
        print(f"  {n:10s} {cnt[i]:5d}  ({cnt[i]/max(total,1):.0%})")