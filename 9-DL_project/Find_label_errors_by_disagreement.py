from pathlib import Path
from ultralytics import YOLO
import numpy as np

model = YOLO(r"C:\Tamkeen\9-DL_project\runs\detect\stationery_v1\weights\best.pt")  # adjust the run folder
root = Path(r"C:\Tamkeen\9-DL_project\dataset\train")
names = model.names

def iou(a, b):
    ix = max(0, min(a[2], b[2]) - max(a[0], b[0])); iy = max(0, min(a[3], b[3]) - max(a[1], b[1]))
    inter = ix * iy
    return inter / ((a[2]-a[0])*(a[3]-a[1]) + (b[2]-b[0])*(b[3]-b[1]) - inter + 1e-9)

suspects = []
for r in model.predict(str(root / "images"), conf=0.5, stream=True, verbose=False):
    lbl = root / "labels" / (Path(r.path).stem + ".txt")
    if not lbl.exists():
        continue
    h, w = r.orig_shape
    gt = [(int(l.split()[0]), *map(float, l.split()[1:5])) for l in lbl.read_text().splitlines() if l.strip()]
    gt = [(c, (cx-bw/2)*w, (cy-bh/2)*h, (cx+bw/2)*w, (cy+bh/2)*h) for c, cx, cy, bw, bh in gt]
    for box, c, p in zip(r.boxes.xyxy.cpu().numpy(), r.boxes.cls.cpu().numpy(), r.boxes.conf.cpu().numpy()):
        for g in gt:
            if iou(box, g[1:]) > 0.6 and int(c) != g[0]:
                suspects.append((Path(r.path).name, names[g[0]], names[int(c)], round(float(p), 2)))
print(len(suspects), "suspect boxes (label, prediction, confidence)")
for s in suspects[:60]:
    print(s)