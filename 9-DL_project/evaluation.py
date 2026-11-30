from pathlib import Path
import yaml, imagehash
from PIL import Image
from ultralytics import YOLO

root = Path(r"C:\Tamkeen\9-DL_project\dataset")
WEIGHTS = r"C:\Tamkeen\9-DL_project\runs\detect\stationery_v1\weights\best.pt"  # adjust to your training run folder
names = ['eraser', 'marker', 'pen', 'pencil', 'ruler', 'sharpener']


def H(p):
    return imagehash.phash(Image.open(p).convert("RGB"))


def main():
    # 1) hash every image exactly once
    train_h = [H(p) for p in (root / "train" / "images").glob("*")]
    print(len(train_h), "train hashes done", flush=True)

    keep = []
    for p in sorted((root / "valid" / "images").glob("*")):
        h = H(p)                                       # once per val image
        if min(h - t for t in train_h) > 8:            # 97 x 2322 integer comparisons
            keep.append(p)
    (root / "val_clean.txt").write_text("\n".join(str(p) for p in keep))
    print(len(keep), "val images kept", flush=True)

    # 2) absolute-path yaml (avoids the Roboflow '../' quirk)
    cfg = {"path": str(root), "train": str(root / "train" / "images"),
           "val": str(root / "val_clean.txt"), "test": str(root / "test" / "images"),
           "names": names}
    yaml_path = root / "data_eval.yaml"
    yaml_path.write_text(yaml.safe_dump(cfg))

    # 3) load the fine-tuned weights and verify class names
    model = YOLO(WEIGHTS)
    assert list(model.names.values()) == names, f"wrong model: {model.names}"

    for split in ["val", "test"]:
        m = model.val(data=str(yaml_path), split=split, workers=0, verbose=False)
        print(f"{split:5s} mAP50={m.box.map50:.3f}  mAP50-95={m.box.map:.3f}  "
              f"P={m.box.mp:.3f}  R={m.box.mr:.3f}", flush=True)

    # 4) test confusion matrix at deployment-like threshold + GT-vs-pred grids
    model.val(data=str(yaml_path), split="test", conf=0.25, plots=True,
              workers=0, name="test_conf025")


if __name__ == "__main__":
    main()