from pathlib import Path
import shutil, re

SRC = Path(r"C:\Tamkeen\9-DL_project\dataset")      # reviewed Roboflow export = version A
DST = Path(r"C:\Tamkeen\9-DL_project\dataset_B")    # A minus crowded train sources

drop = {l.strip() for l in Path("crowded_sources.txt").read_text().splitlines() if l.strip()}

def source(stem):                                    # train-val_300_jpg.rf.<hash> -> train-val_300.jpg
    s = re.sub(r"[._]rf\..*$", "", stem)
    return re.sub(r"_(jpe?g|png)$", r".\1", s)

if DST.exists():
    raise SystemExit(f"{DST} already exists, delete it first")

shutil.copytree(SRC / "valid", DST / "valid", ignore=shutil.ignore_patterns("*.cache"))
shutil.copytree(SRC / "test", DST / "test", ignore=shutil.ignore_patterns("*.cache"))

kept = removed = 0
for sub in ("images", "labels"):
    (DST / "train" / sub).mkdir(parents=True)
    for f in (SRC / "train" / sub).iterdir():
        if not f.is_file() or f.suffix == ".cache":
            continue
        if source(f.stem) in drop:
            removed += (sub == "images")
            continue
        shutil.copy2(f, DST / "train" / sub / f.name)
        kept += (sub == "images")

(DST / "data.yaml").write_text(
    f"path: {DST.as_posix()}\ntrain: train/images\nval: valid/images\ntest: test/images\n"
    "names: [eraser, marker, pen, pencil, ruler, sharpener]\n")
print(f"train images kept {kept}, removed {removed} (expect {3 * len(drop)} removed if every source has 3 copies)")