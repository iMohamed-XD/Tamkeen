from pathlib import Path
import yaml
from ultralytics import YOLO

root = Path(r"C:\Tamkeen\9-DL_project\dataset")          # val/test are identical in dataset and dataset_B
RUNS = Path(r"C:\Tamkeen\9-DL_project\runs\detect")
WEIGHTS = {"v1": RUNS / "stationery_v1" / "weights" / "best.pt",  # adjust if your first run has another folder name
            "A": RUNS / "A" / "weights" / "best.pt",
            "B": RUNS / "B" / "weights" / "best.pt"}
NAMES = ['eraser', 'marker', 'pen', 'pencil', 'ruler', 'sharpener']
MAXBOX = 3                                                # <= MAXBOX GT boxes counts as sparse


def n_boxes(split, img):
    f = root / split / "labels" / (img.stem + ".txt")
    return len([l for l in f.read_text().splitlines() if l.strip()]) if f.exists() else 0


def make_yaml(split, group):
    imgs = sorted((root / split / "images").glob("*"))
    sel = imgs if group == "all" else [p for p in imgs if (n_boxes(split, p) <= MAXBOX) == (group == "sparse")]
    lst = root / f"{split}_{group}.txt"
    lst.write_text("\n".join(str(p) for p in sel))
    y = root / f"eval_{split}_{group}.yaml"
    y.write_text(yaml.safe_dump({"path": str(root), "train": str(root / "train" / "images"),
                                "val": str(lst), "names": NAMES}))
    return y, len(sel)


def main():
    groups = [("valid", "all"), ("valid", "sparse"), ("valid", "dense"),
                ("test", "all"), ("test", "sparse"), ("test", "dense")]
    yamls = {g: make_yaml(*g) for g in groups}
    rows = {}
    for tag, w in WEIGHTS.items():
        model = YOLO(str(w))
        assert list(model.names.values()) == NAMES, f"{tag}: wrong model {model.names}"
        for g, (y, n) in yamls.items():
            m = model.val(data=str(y), split="val", workers=0, verbose=False, plots=False)
            rows[(tag, g)] = (m.box.map50, m.box.map)
            if g == ("test", "sparse"):
                per = {NAMES[int(c)]: round(float(a), 3) for c, a in zip(m.box.ap_class_index, m.box.ap)}
                print(f"{tag} test-sparse per-class mAP50-95: {per}", flush=True)
    print(f"\n{'set':14s}{'n':>5s}  " + "  ".join(f"{t:>13s}" for t in WEIGHTS) + "    (mAP50/mAP50-95)")
    for g, (y, n) in yamls.items():
        cells = "  ".join(f"{rows[(t, g)][0]:.3f}/{rows[(t, g)][1]:.3f}".rjust(13) for t in WEIGHTS)
        print(f"{g[0] + '-' + g[1]:14s}{n:5d}  {cells}")


if __name__ == "__main__":
    main()