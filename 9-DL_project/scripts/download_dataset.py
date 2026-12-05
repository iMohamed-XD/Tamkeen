import urllib.request
import zipfile
from pathlib import Path

# GitHub Release asset (confirm user/repo and tag match your release)
URL = "https://github.com/iMohamed-XD/Deep_learing_project/releases/download/v1.0/stationery_dataset_v6.zip"
DST = Path(r"C:\Tamkeen\9-DL_project\dataset")      # same location the other scripts expect
NAMES = ["eraser", "marker", "pen", "pencil", "ruler", "sharpener"]

if DST.exists():
    raise SystemExit(f"{DST} already exists, delete it first")

zip_path = DST.parent / "dataset_download.zip"
print("downloading", URL)
urllib.request.urlretrieve(URL, zip_path)

with zipfile.ZipFile(zip_path) as z:
    z.extractall(DST)
zip_path.unlink()                                    # keep only the extracted folder

# Roboflow's data.yaml uses relative ../train paths; rewrite with an absolute path
(DST / "data.yaml").write_text(
    f"path: {DST.as_posix()}\ntrain: train/images\nval: valid/images\ntest: test/images\n"
    f"names: [{', '.join(NAMES)}]\n")

for split in ("train", "valid", "test"):
    n = len(list((DST / split / "images").glob("*")))
    print(f"{split:6s} {n} images")
print("ready:", DST / "data.yaml")
