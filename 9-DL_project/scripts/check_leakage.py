from pathlib import Path
import re, imagehash
from PIL import Image

root = Path(r"C:\Tamkeen\9-DL_project\dataset")
splits = ["train", "valid", "test"]
src_id = lambda p: re.sub(r"[._]rf\..*$", "", p.stem)   # strip the Roboflow ".rf.<hash>" suffix
files = {s: sorted((root / s / "images").glob("*")) for s in splits}

# 1) unique source images per split and cross-split overlap by source name
ids = {s: {src_id(p) for p in files[s]} for s in splits}
for s in splits:
    print(f"{s}: {len(files[s])} files, {len(ids[s])} unique sources")
print("train∩valid:", len(ids["train"] & ids["valid"]), " train∩test:", len(ids["train"] & ids["test"]))

# 2) perceptual-hash nearest distance from each val/test image to any train image
H = lambda p: imagehash.phash(Image.open(p).convert("RGB"))
train_h = [H(p) for p in files["train"]]
for s in ["valid", "test"]:
    d = [min(h - t for t in train_h) for h in map(H, files[s])]
    near = sum(x <= 8 for x in d)
    print(f"{s}: {near}/{len(d)} images within Hamming<=8 of a train image ({near/len(d):.0%})")