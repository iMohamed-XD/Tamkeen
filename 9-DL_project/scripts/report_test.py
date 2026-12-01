from pathlib import Path
import yaml
from ultralytics import YOLO

root = Path(r"C:\Tamkeen\9-DL_project\dataset")
WEIGHTS = r"C:\Tamkeen\9-DL_project\runs\detect\stationery_v1\weights\best.pt"   # adjust to your training run folder
MAXBOX = 3                                                               # <= MAXBOX GT boxes = sparse


def n_boxes(img):
    f = root / "test" / "labels" / (img.stem + ".txt")
    return len([l for l in f.read_text().splitlines() if l.strip()]) if f.exists() else 0


def main():
    cfg = yaml.safe_load((root / "data_eval.yaml").read_text())
    imgs = sorted((root / "test" / "images").glob("*"))
    groups = {"sparse": [p for p in imgs if n_boxes(p) <= MAXBOX],
              "dense": [p for p in imgs if n_boxes(p) > MAXBOX]}
    model = YOLO(WEIGHTS)
    for tag, lst in groups.items():
        lst_file = root / f"test_{tag}.txt"
        lst_file.write_text("\n".join(str(p) for p in lst))
        c = dict(cfg); c["test"] = str(lst_file)
        y = root / f"data_test_{tag}.yaml"
        y.write_text(yaml.safe_dump(c))
        m = model.val(data=str(y), split="test", workers=0, verbose=False, plots=False)
        print(f"{tag:6s} {len(lst):3d} images  mAP50={m.box.map50:.3f}  mAP50-95={m.box.map:.3f}  "
              f"P={m.box.mp:.3f}  R={m.box.mr:.3f}", flush=True)


if __name__ == "__main__":
    main()