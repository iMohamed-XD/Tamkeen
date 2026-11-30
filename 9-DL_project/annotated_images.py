from pathlib import Path
from collections import Counter
import cv2
from ultralytics import YOLO

WEIGHTS = r"C:\Tamkeen\9-DL_project\runs\detect\stationery_v1\weights\best.pt"   # adjust to your training run folder
ROOT = Path(r"C:\Tamkeen\9-DL_project\dataset\test")
OUT = Path(r"C:\Tamkeen\9-DL_project\runs\inspect_test")
names = ['eraser', 'marker', 'pen', 'pencil', 'ruler', 'sharpener']
TARGET, CONF = 1, 0.05
OUT.mkdir(parents=True, exist_ok=True)


def iou(a, b):
    ix = max(0, min(a[2], b[2]) - max(a[0], b[0])); iy = max(0, min(a[3], b[3]) - max(a[1], b[1]))
    inter = ix * iy
    return inter / ((a[2]-a[0])*(a[3]-a[1]) + (b[2]-b[0])*(b[3]-b[1]) - inter + 1e-9)


def main():
    model = YOLO(WEIGHTS)
    hit, fate = 0, Counter()
    for r in model.predict(str(ROOT / "images"), conf=CONF, stream=True, verbose=False):
        h, w = r.orig_shape
        lbl = ROOT / "labels" / (Path(r.path).stem + ".txt")
        gt = []
        if lbl.exists():
            for line in lbl.read_text().splitlines():
                if line.strip():
                    c, cx, cy, bw, bh = line.split()[:5]
                    cx, cy, bw, bh = float(cx)*w, float(cy)*h, float(bw)*w, float(bh)*h
                    gt.append((int(c), cx-bw/2, cy-bh/2, cx+bw/2, cy+bh/2))
        preds = [(int(c), *b, float(p)) for b, c, p in zip(
            r.boxes.xyxy.cpu().numpy(), r.boxes.cls.cpu().numpy(), r.boxes.conf.cpu().numpy())]

        tgt_gt = [g for g in gt if g[0] == TARGET]
        if not tgt_gt:
            continue
        tgt_pr = [p for p in preds if p[0] == TARGET]
        missed = 0
        for g in tgt_gt:
            if any(iou(g[1:5], p[1:5]) > 0.5 for p in tgt_pr):
                hit += 1
                continue
            missed += 1
            # what did the model put on this box instead? (any class, IoU > 0.5)
            other = [p for p in preds if iou(g[1:5], p[1:5]) > 0.5]
            fate[names[max(other, key=lambda p: p[5])[0]] if other else "nothing"] += 1

        img = r.orig_img.copy()                              # BGR; GT green, predictions red
        for g in gt:
            cv2.rectangle(img, (int(g[1]), int(g[2])), (int(g[3]), int(g[4])), (0, 200, 0), 2)
            cv2.putText(img, names[g[0]], (int(g[1]), int(g[2]) + 14), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 200, 0), 1)
        for p in preds:
            cv2.rectangle(img, (int(p[1]), int(p[2])), (int(p[3]), int(p[4])), (0, 0, 255), 2)
            cv2.putText(img, f"{names[p[0]]} {p[5]:.2f}", (int(p[1]), int(p[4]) - 4), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 255), 1)
        # filename sorts by misses: sort descending in Explorer to see the worst images first
        cv2.imwrite(str(OUT / f"{missed:02d}of{len(tgt_gt):02d}_{Path(r.path).stem[:40]}.jpg"), img)

    total = hit + sum(fate.values())
    print(f"{names[TARGET]}: {total} GT boxes, {hit} detected as {names[TARGET]} at conf>={CONF}")
    print("missed boxes ended up as:", dict(fate))


if __name__ == "__main__":
    main()