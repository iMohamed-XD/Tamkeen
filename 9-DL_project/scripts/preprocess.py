from pathlib import Path
from PIL import Image, ImageOps
import pillow_heif
import imagehash

pillow_heif.register_heif_opener()  # lets Pillow open .heic/.heif

SRC_DIR = Path(r"C:\Tamkeen\9-DL_project\data\new_data")
OUT_DIR = Path(r"C:\Tamkeen\9-DL_project\data\new_data_clean")  # cleaned copies
EXTS = {".jpg", ".jpeg", ".png", ".webp", ".bmp", ".heic", ".heif", ".tif", ".tiff"}
SESSIONS = {"6", "7", "8"}   # NEW: 1-5 are already cleaned and renamed
MAX_SIDE = 1280        # long side after resize (never upscales)
JPEG_QUALITY = 95
HASH_DIST = 4          # phash Hamming distance <= this => duplicate (0 = identical)
DRY_RUN = False

seen = []              # (hash, path) of kept images, global across the processed sessions
stats = {"ok": 0, "broken": 0, "dup": 0}

for src in sorted(p for p in SRC_DIR.rglob("*")
                  if p.is_file() and p.suffix.lower() in EXTS
                  and p.relative_to(SRC_DIR).parts[0] in SESSIONS):   # NEW condition
    rel_folder = src.parent.relative_to(SRC_DIR)       # keeps <session>/ structure
    try:
        with Image.open(src) as im:
            im = ImageOps.exif_transpose(im)           # bake EXIF rotation into pixels
            im = im.convert("RGB")                     # drops alpha/palette modes
            im.load()
    except Exception as e:                             # corrupt or unsupported file
        print(f"BROKEN  {src} ({e})")
        stats["broken"] += 1
        continue

    h = imagehash.phash(im)
    dup = next((p for (hh, p) in seen if h - hh <= HASH_DIST), None)
    if dup:
        print(f"DUP     {src.name} ~ {dup.name}")
        stats["dup"] += 1
        continue

    im.thumbnail((MAX_SIDE, MAX_SIDE), Image.LANCZOS)  # keeps aspect, only shrinks

    dst_dir = OUT_DIR / rel_folder
    dst = dst_dir / f"{src.stem}.jpg"
    n = 1
    while dst.exists():                                # avoid collisions (a.png vs a.jpg)
        dst = dst_dir / f"{src.stem}_{n}.jpg"
        n += 1

    if not DRY_RUN:
        dst_dir.mkdir(parents=True, exist_ok=True)
        im.save(dst, "JPEG", quality=JPEG_QUALITY)
    seen.append((h, src))
    stats["ok"] += 1
    print(f"OK      {src.name} -> {dst.relative_to(OUT_DIR)}  {im.size}")

print(stats)