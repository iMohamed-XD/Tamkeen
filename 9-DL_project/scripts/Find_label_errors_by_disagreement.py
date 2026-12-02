from pathlib import Path
from collections import defaultdict
import re
from ultralytics import YOLO

model = YOLO(r"C:\Tamkeen\9-DL_project\runs\detect\aug3\weights\best.pt")
base = Path(r"C:\Tamkeen\9-DL_project\dataset_new")
names = model.names
CONF, IOU_T = 0.3, 0.5                       # looser than before to catch more candidates

src_id = lambda stem: re.sub(r"[._]rf\..*$", "", stem)   # strip Roboflow ".rf.<hash>"

def iou(a, b):
    ix = max(0, min(a[2], b[2]) - max(a[0], b[0])); iy = max(0, min(a[3], b[3]) - max(a[1], b[1]))
    inter = ix * iy
    return inter / ((a[2]-a[0])*(a[3]-a[1]) + (b[2]-b[0])*(b[3]-b[1]) - inter + 1e-9)

for split in ("train", "valid", "test"):
    root = base / split
    by_src = defaultdict(set)                # source -> {(label, pred)}; a set dedupes the copies
    conf_max = defaultdict(float)
    for r in model.predict(str(root / "images"), conf=CONF, stream=True, verbose=False):
        lbl = root / "labels" / (Path(r.path).stem + ".txt")
        if not lbl.exists():
            continue
        h, w = r.orig_shape
        gt = [(int(l.split()[0]), *map(float, l.split()[1:5])) for l in lbl.read_text().splitlines() if l.strip()]
        gt = [(c, (cx-bw/2)*w, (cy-bh/2)*h, (cx+bw/2)*w, (cy+bh/2)*h) for c, cx, cy, bw, bh in gt]
        for box, c, p in zip(r.boxes.xyxy.cpu().numpy(), r.boxes.cls.cpu().numpy(), r.boxes.conf.cpu().numpy()):
            for g in gt:
                if iou(box, g[1:]) > IOU_T and int(c) != g[0]:
                    key = (src_id(Path(r.path).stem), names[g[0]], names[int(c)])
                    by_src[key[0]].add(key[1:])
                    conf_max[key] = max(conf_max[key], float(p))
    print(f"\n=== {split}: {len(by_src)} unique sources with suspects ===")
    for s, pairs in sorted(by_src.items()):
        print(s, [(l, p, round(conf_max[(s, l, p)], 2)) for l, p in sorted(pairs)])