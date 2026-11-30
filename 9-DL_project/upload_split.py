from pathlib import Path
import shutil

ROOT = Path(r"C:\Tamkeen\9-DL_project\data_copy")
TEST = ROOT / "test"
DST = Path(r"C:\Tamkeen\9-DL_project\upload_split")
EXTS = {".jpg", ".jpeg", ".png"}
CHUNK = 10          # consecutive files that stay in the same split
DRY_RUN = True      # set to False after reading the counts

counts = {"train": 0, "valid": 0, "test": 0}

def put(f, split):
    counts[split] += 1
    if not DRY_RUN:
        out = DST / split
        out.mkdir(parents=True, exist_ok=True)
        shutil.copy2(f, out / f"{f.parent.name}_{f.name}")   # parent name avoids collisions

# test: copied untouched
for f in sorted(p for p in TEST.rglob("*") if p.suffix.lower() in EXTS):
    put(f, "test")

# train/valid: per class folder, 20% of chunks go to valid
for folder in sorted(d for d in ROOT.iterdir() if d.is_dir() and d != TEST):
    files = sorted(p for p in folder.iterdir() if p.suffix.lower() in EXTS)
    for i, f in enumerate(files):
        put(f, "valid" if (i // CHUNK) % 10 in (0, 1) else "train")

print(counts, "(DRY RUN)" if DRY_RUN else "(copied)")