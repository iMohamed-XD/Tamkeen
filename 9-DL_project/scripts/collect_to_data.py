from pathlib import Path
import hashlib, shutil

WEB = Path(r"C:\Tamkeen\9-DL_project\webcam_test")   # where webcam_capture.py saves frames
DATA = Path(r"C:\Tamkeen\9-DL_project\webcam_clean")   # where the collected data will be stored
CLASSES = ["pen", "pencil", "marker", "ruler", "sharpener", "eraser"]   # unindexed/other excluded
EXTS = {".jpg", ".jpeg", ".png", ".webp", ".bmp", ".heic", ".heif", ".tif", ".tiff"}
DRY_RUN = False          # set to False after reading the printed summary


def sha1(path, chunk=1 << 20):
    h = hashlib.sha1()
    with path.open("rb") as f:
        while block := f.read(chunk):
            h.update(block)
    return h.hexdigest()


for cls in CLASSES:
    dst_dir = DATA / cls
    if not dst_dir.is_dir():
        print(f"{cls}: {dst_dir} does not exist, skipped")
        continue

    # hashes of files already in data/<cls>, so identical files are never copied twice
    seen = {sha1(p) for p in dst_dir.iterdir() if p.is_file()}

    sources = [WEB / cls, WEB / "api" / cls]
    copied = dup = 0
    for root in sources:
        if not root.is_dir():
            continue
        for src in sorted(p for p in root.rglob("*") if p.is_file() and p.suffix.lower() in EXTS):
            h = sha1(src)
            if h in seen:
                dup += 1
                continue
            seen.add(h)
            # prefix "web_" marks crawled files; subfolder path keeps names unique
            tag = "_".join(src.relative_to(WEB).parts[:-1])            # e.g. "pen_bing_0", "api_ruler"
            dst = dst_dir / f"web_{tag}_{src.stem}{src.suffix.lower()}"
            if not DRY_RUN:
                shutil.copy2(src, dst)
            copied += 1
    print(f"{cls:10s} copied={copied:5d}  exact-duplicates skipped={dup}")

print("DRY RUN: nothing was copied" if DRY_RUN else "done")