from pathlib import Path
import re, uuid, csv

NEW_DIR = Path(r"C:\Tamkeen\9-DL_project\data\new_data_clean")   # cleaned output of preprocess.py
OLD_DIR = Path(r"C:\Tamkeen\9-DL_project\data_copy\test")        # images already on Roboflow
MAP_CSV = NEW_DIR / "rename_map_v2.csv"
EXTS = {".jpg", ".jpeg", ".png", ".webp", ".bmp", ".tif", ".tiff"}

# EDIT THIS: session folder -> split. Decide by per-class test box counts (Diagnostics.py).
# Placeholder follows the 2 test / 1 valid / 2 train recommendation; use all "test" if you prefer.
SPLIT_BY_SESSION = {"1": "test", "2": "test", "3": "valid", "4": "train", "5": "train"}   # replace with your decision
PREFIX = {"test": "test_", "valid": "cam_", "train": "cam_"}     # valid/train share one counter
CAM_WIDTH = 4
START_TEST = 160
DRY_RUN = False  # True = print only, don't rename files

def nat(s):              # natural sort: img2 < img10
    return [int(t) if t.isdigit() else t.lower() for t in re.split(r"(\d+)", s)]

if MAP_CSV.exists():     # guard: a second run would renumber everything
    raise SystemExit(f"{MAP_CSV} exists: already renamed. Delete it only if you restored the originals.")

# 1) next test number
pat = re.compile(r"test_(\d+)", re.I)
digits = [m.group(1) for f in OLD_DIR.iterdir()
          if f.is_file() and f.suffix.lower() in EXTS and (m := pat.match(f.stem))]
if not digits:
    raise SystemExit(f"No test_<n> files in {OLD_DIR}")
width = max(len(d) for d in digits) if any(d.startswith("0") for d in digits) else 0
next_no = {"test_": START_TEST if START_TEST is not None else max(int(d) for d in digits) + 1,
           "cam_": 1}
print(f"existing test files: {len(digits)}, highest = {max(int(d) for d in digits)}, "
      f"first new test number = {next_no['test_']}")

# 2) validate sessions
folders = sorted((p for p in NEW_DIR.iterdir() if p.is_dir()), key=lambda p: nat(p.name))
unknown = [d.name for d in folders if d.name not in SPLIT_BY_SESSION]
if unknown:
    raise SystemExit(f"Sessions without a split: {unknown}")

# 3) plan: (session, original path, split, new name), deterministic order
plan = []
for d in folders:
    split = SPLIT_BY_SESSION[d.name]
    pre = PREFIX[split]
    for f in sorted((x for x in d.iterdir() if x.is_file() and x.suffix.lower() in EXTS),
                    key=lambda x: nat(x.name)):
        w = width if pre == "test_" else CAM_WIDTH
        plan.append((d.name, f, split, f"{pre}{next_no[pre]:0{w}d}{f.suffix.lower()}"))
        next_no[pre] += 1

for s in ("test", "valid", "train"):
    print(f"{s:5s}: {sum(1 for p in plan if p[2] == s)} images")

# 4) pass 1: temp names (no collisions with files already named test_*/cam_*)
temps = []
for sess, f, split, new in plan:
    tmp = f.with_name(f"__tmp_{uuid.uuid4().hex}{f.suffix}")
    if not DRY_RUN:
        f.rename(tmp)
    temps.append((sess, f, tmp, split, new))

# 5) pass 2: final names
rows = []
for sess, orig, tmp, split, new in temps:
    print(f"{sess}/{orig.name} -> {new}  [{split}]")
    rows.append((sess, orig.name, new, split))
    if not DRY_RUN:
        tmp.rename(orig.parent / new)

if not DRY_RUN:
    with open(MAP_CSV, "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["session", "old_name", "new_name", "split"])
        w.writerows(rows)
print("DRY RUN: nothing renamed" if DRY_RUN else "done, wrote rename_map.csv")