from pathlib import Path
import re, uuid, csv

NEW_DIR = Path(r"C:\Tamkeen\9-DL_project\data\new_data_clean")   # cleaned output of preprocess.py
OLD_DIR = Path(r"C:\Tamkeen\9-DL_project\data_copy\test")        # images already on Roboflow
MAP_CSV = NEW_DIR / "rename_map_v2.csv"
EXTS = {".jpg", ".jpeg", ".png", ".webp", ".bmp", ".tif", ".tiff"}

NEW_SESSIONS = {"6", "7", "8"}       # NEW: only these are renamed in this run
SPLIT_BY_SESSION = {"1": "test", "2": "test", "3": "valid", "4": "train", "5": "train",
                    "6": "test", "7": "test", "8": "test"}   # 1-5: keep your real values
PREFIX = {"test": "test_", "valid": "cam_", "train": "cam_"}     # valid/train share one counter
CAM_WIDTH = 4
DRY_RUN = False   # True = print only; flip to False after checking the output

def nat(s):              # natural sort: img2 < img10
    return [int(t) if t.isdigit() else t.lower() for t in re.split(r"(\d+)", s)]

# 0) NEW guard: load the existing map, abort only if a new session was already renamed
prev = list(csv.DictReader(MAP_CSV.open(encoding="utf-8"))) if MAP_CSV.exists() else []
clash = NEW_SESSIONS & {r["session"] for r in prev}
if clash:
    raise SystemExit(f"Sessions {sorted(clash)} are already in {MAP_CSV.name}")

# 1) next numbers: continue after everything already used (OLD_DIR + earlier sessions)
pat = re.compile(r"test_(\d+)", re.I)
digits = [m.group(1) for f in OLD_DIR.iterdir()
          if f.is_file() and f.suffix.lower() in EXTS and (m := pat.match(f.stem))]
if not digits:
    raise SystemExit(f"No test_<n> files in {OLD_DIR}")
width = max(len(d) for d in digits) if any(d.startswith("0") for d in digits) else 0
used_test = [int(m.group(1)) for r in prev if (m := pat.match(Path(r["new_name"]).stem))]   # NEW
used_cam = [int(m.group(1)) for r in prev if (m := re.match(r"cam_(\d+)", r["new_name"], re.I))]  # NEW
next_no = {"test_": max([int(d) for d in digits] + used_test) + 1,
           "cam_": max(used_cam, default=0) + 1}
print(f"existing test files: {len(digits)} in OLD_DIR + {len(used_test)} from earlier sessions, "
      f"first new test number = {next_no['test_']}")

# 2) validate sessions (NEW: only the new folders)
folders = sorted((p for p in NEW_DIR.iterdir() if p.is_dir() and p.name in NEW_SESSIONS),
                 key=lambda p: nat(p.name))
unknown = [d.name for d in folders if d.name not in SPLIT_BY_SESSION]
if unknown:
    raise SystemExit(f"Sessions without a split: {unknown}")
print("sessions to rename:", [d.name for d in folders])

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
    first = not MAP_CSV.exists()
    with open(MAP_CSV, "a", newline="", encoding="utf-8") as fh:   # NEW: append, keep sessions 1-5 rows
        w = csv.writer(fh)
        if first:
            w.writerow(["session", "old_name", "new_name", "split"])
        w.writerows(rows)
print("DRY RUN: nothing renamed" if DRY_RUN else "done, appended to rename_map_v2.csv")