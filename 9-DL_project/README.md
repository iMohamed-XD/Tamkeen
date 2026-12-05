# Stationery Object Detection (YOLO26)

Fine-tuning a pretrained **YOLO26** detector (Ultralytics; `n` for the baseline experiments, `s` for the final model) to find and label **6 stationery classes** in a photo or a laptop webcam stream:

`eraser, marker, pen, pencil, ruler, sharpener`

Objects outside these 6 classes should not be detected. Detection (not classification) was chosen so the model can localize a pen or pencil while it is held in a hand.

---

## 1. Project Layout

```
9-DL_project/
├── scripts/              # every script used to build the dataset / train / evaluate
├── data/                 # own + friends' photos (gitignored)
├── data_web/             # crawled images (gitignored)
├── data_copy/            # cleaned own images, test/ = images already on Roboflow (gitignored)
├── dataset/              # Roboflow YOLO26 export (gitignored; get it with scripts/download_dataset.py)
├── dataset_B/            # A minus crowded train sources (gitignored)
├── dataset_new/          # latest reviewed export (gitignored)
├── runs/                 # Ultralytics training output (gitignored)
├── main.ipynb            # Colab/local training + evaluation notebook (all runs)
├── models/best.pt        # final weights (gitignored; get from Drive)
├── pyproject.toml        # dependencies (uv)
└── .python-version       # 3.12
```

Large data is not in git. The shared Drive folder link is in `DriveLink.txt`.

---

## 2. How to Run

### 2.1 Requirements

- Python **3.12**
- [`uv`](https://docs.astral.sh/uv/) package manager
- NVIDIA GPU recommended (developed on an RTX 3050 4 GB Laptop GPU; `pyproject.toml` pins PyTorch to the **cu126** index)
- Windows (webcam script uses `cv2.CAP_DSHOW`; all paths are hardcoded as `C:\Tamkeen\9-DL_project\...`)

### 2.2 Setup

```bash
cd 9-DL_project
uv sync
```

Create `scripts/.env` from `scripts/.env.example`:

```
PIXABAY_KEY=your_key
ROBOFLOW_API_KEY=your_key
```

Verify the GPU:

```bash
uv run python -c "import torch; print(torch.__version__, torch.cuda.is_available())"
```

### 2.3 Get the dataset

The images are **not stored in git** (`dataset*/`, `data*/` and `*.zip` are gitignored). The final YOLO26-format export (Roboflow v6, `aug3_n960v2`, 2,169 train / 141 valid / 124 test images, about 150 MB) is published as the **GitHub Release asset** [`StationeryV2.v6i.yolo26.zip` (release v1.0)](https://github.com/iMohamed-XD/Deep_learing_project/releases/tag/v1.0), because GitHub blocks regular files over 100 MiB.

```bash
uv run scripts/download_dataset.py
```

This downloads the zip, extracts it to `dataset/`, and rewrites `dataset/data.yaml` with an absolute `path:` so Ultralytics finds the splits from any working directory. Result:

```
dataset/
├── data.yaml
├── train/{images,labels}
├── valid/{images,labels}
└── test/{images,labels}
```

If you only want to retrain or evaluate, download the dataset and skip to 2.5. Steps 1-9 in 2.4 are only needed to rebuild the dataset from scratch. The Drive folder in `DriveLink.txt` remains as a backup.

**Maintainer: publishing a new dataset version**

```bash
# zip the Roboflow export (the folder that contains data.yaml)
gh release create v1.1 StationeryV2.v7i.yolo26.zip --title "Dataset v7" --notes "Roboflow v7 export, YOLO26 format"
```

Then update `URL` in `scripts/download_dataset.py`. Each release file must be under 2 GiB; there is no total size or bandwidth limit.

### 2.4 Full pipeline (in order)

| # | Step | Command |
|---|------|---------|
| 1 | Crawl web images | `uv run scripts/crawl.py` |
| 2 | Fetch images from APIs | `uv run scripts/fetch_api_sources.py` |
| 3 | Extract multi-object frames from YouTube | `uv run scripts/frame_from_youtube.py` |
| 4 | Capture own webcam photos | `uv run scripts/webcam_capture.py` |
| 5 | Merge web files, drop exact duplicates | `uv run scripts/collect_to_data.py` |
| 6 | Clean/resize/dedupe friends' sessions | `uv run scripts/preprocess.py` |
| 7 | Rename sessions to `test_<n>` / `cam_<n>` | `uv run scripts/renamev2.py` |
| 8 | Upload to Roboflow | `uv run scripts/upload_roboflow.py` |
| 9 | Annotate, split, augment, export (YOLO26) in the Roboflow UI | manual |
| 10 | Check the export | `Diagnostics.py`, `check_leakage.py`, `Find_label_errors_by_disagreement.py` |
| 11 | Train locally (baseline A/B on the 4 GB GPU) | `uv run scripts/train_both_models.py` |
| 11b | Final training + val/test on Colab | `main.ipynb` (see 2.5) |
| 12 | Evaluate | `uv run scripts/evaluation.py`, `report_test.py`, `annotated_images.py` |

Set `DRY_RUN = True` in `rename.py`, `renamev2.py`, `upload_roboflow.py`, `upload_split.py`, `collect_to_data.py` and `preprocess.py` first. It prints the plan without touching files.

### 2.5 Training (notebook `main.ipynb`)

All training and evaluation after the first local run is in `main.ipynb` (structure in 3.5). The **final model** was trained on Colab (Tesla T4) with:

```python
from ultralytics import YOLO

COMMON = dict(imgsz=640, batch=16, epochs=100, patience=20, seed=0,
              deterministic=True, project="/content/drive/MyDrive/runs", exist_ok=True)
COMMONv2 = COMMON.copy()
COMMONv2.pop("imgsz")                      # override the image size below

model = YOLO("yolo26s.pt")
model.train(data="/content/aug3_n960v2/data.yaml", name="aug3_n960sv3",
            **COMMONv2, imgsz=960)
```

If the Colab session dies, continue from the checkpoint saved on Drive:

```python
YOLO("/content/drive/MyDrive/runs/aug3_n960sv3/weights/last.pt").train(resume=True)
```

Evaluate:

```python
metrics = model.val()                      # validation split
test_metrics = model.val(split="test")     # needs a `test:` key in data.yaml
```

The first, local baseline (`stationery_v1`) used `yolo26n.pt`, 50 epochs, imgsz 640, batch 16, patience 10, `device=0`, `workers=4`, `seed=0`.

### 2.6 Inference

```python
from ultralytics import YOLO
model = YOLO(r"models\best.pt")           # final weights (copy best.pt from the Drive run folder)
print(model.names)                         # {0:'eraser',1:'marker',2:'pen',3:'pencil',4:'ruler',5:'sharpener'}

model.predict("photo.jpg", conf=0.25, save=True)   # single image
model.predict(source=0, show=True, conf=0.25)      # laptop webcam
```

---

## 3. What Each File Does

### 3.1 Data collection

| File | Role |
|------|------|
| `crawl.py` | Downloads images per class from DuckDuckGo (`ddgs`) into `data_web/<class>/ddg/`. Search calls are wrapped in a 3-attempt retry with backoff because DDG rate-limited/failed. Numbering continues on reruns. |
| `fetch_api_sources.py` | Pulls images from **Pixabay** (key needed) and **Wikimedia Commons** (no key) per class, plus a `multi` class folder (several objects on a desk). Pexels and Flickr generators exist but are commented out. Deduplicates URLs, sleeps between requests. |
| `frame_from_youtube.py` | Uses `yt_dlp` to download short (<5 min, ≤720p, video-only so no ffmpeg needed) stationery videos, saves one frame per 2 s (max 40 per video) with OpenCV, then deletes the video. Source of multi-object scenes. |
| `webcam_capture.py` | Live webcam preview; press **S** to save a clean (un-annotated, un-mirrored) 1280×720 frame, **Q** to quit. Used to create in-domain images. |

### 3.2 Cleaning, naming, splitting

| File | Role |
|------|------|
| `collect_to_data.py` | Copies images from `webcam_test/<class>` and `webcam_test/api/<class>` into `webcam_clean/<class>`, skipping exact duplicates by SHA-1 hash. |
| `preprocess.py` | For selected sessions: fixes EXIF rotation, converts to RGB (HEIC supported via `pillow-heif`), removes near-duplicates with perceptual hash (Hamming ≤ 4), resizes long side to 1280, saves JPEG q95. Broken files are reported and skipped. |
| `rename.py` | Renames files in each class folder to `<class>_<n>.jpg` using a two-pass temp-name scheme (avoids collisions). |
| `renamev2.py` | Renames new friend sessions (6-8) to `test_<n>` or `cam_<n>`, continuing the numbering of images already on Roboflow, and appends to `rename_map_v2.csv` (session, old name, new name, split). Aborts if a session was already renamed. |
| `upload_split.py` | Dry-run-first splitter: `test` copied untouched; per class folder, files are split in **chunks of 10 consecutive files** (20% of chunks to valid, rest to train) so near-identical consecutive shots stay in the same split. |
| `download_dataset.py` | Downloads the published dataset zip from the GitHub Release, extracts it to `dataset/`, and rewrites `data.yaml` with an absolute path. Fails if `dataset/` already exists. |
| `upload_roboflow.py` | Uploads images to the Roboflow project via REST with the split and batch name from `rename_map_v2.csv`. Retries 3×, logs finished files to `uploaded.txt` so it can resume. |

### 3.3 Dataset diagnostics and repair

| File | Role |
|------|------|
| `Diagnostics.py` | Per split: image count, box count, empty labels, per-class box share. |
| `check_leakage.py` | Strips Roboflow `.rf.<hash>` suffixes to find the source image, checks source-name overlap between splits, and measures perceptual-hash distance from each val/test image to the nearest train image. |
| `Find_label_errors_by_disagreement.py` | Runs a trained model over train/valid/test; where a prediction overlaps a ground-truth box (IoU > 0.5) with a **different class**, the source is flagged as a possible label error, with max confidence. |
| `cutoff_measure.py` | Counts boxes per source image and shows how many boxes per class remain if "crowded" sources (more than K = 3, 5, 8 boxes) are removed. Writes `crowded_sources.txt` for K = 8. |
| `new_dataset.py` | Builds `dataset_B` = `dataset` minus the crowded training sources (all Roboflow copies of each); valid/test copied unchanged. |

### 3.4 Training and evaluation

| File | Role |
|------|------|
| `train_both_models.py` | Trains YOLO26n on `dataset` (run **A**) and `dataset_B` (run **B**): 50 epochs, imgsz 640, batch 16, patience 10, seed 0, RAM cache. |
| `evaluation.py` | Evaluates `v1`, `A`, `B` weights on valid and test, split into **sparse** (≤ 3 GT boxes) and **dense** groups; prints a comparison table (mAP50 / mAP50-95) and per-class AP on test-sparse. |
| `report_test.py` | Same sparse/dense test evaluation for a single weights file, with precision and recall. |
| `annotated_images.py` | For one target class (default marker), checks which GT boxes are missed at conf ≥ 0.05, reports what the model predicted instead, and writes images with GT (green) and predictions (red); filenames sort by number of misses. |

### 3.5 Training notebook (`main.ipynb`)

| Section | What it does |
|---------|--------------|
| From device | Checks `torch.cuda.is_available()`, trains the local baseline `stationery_v1` (YOLO26n, 50 epochs), runs `model.val()` and `model.val(split="test")`, plots 9 validation predictions at conf 0.25, saves `Stationery_yolo_finetuned.pt`. |
| Set up (Colab) | Mounts Google Drive, installs `ultralytics`, copies the Roboflow export zips from Drive and unzips each into `/content/<name>/`. Shared `COMMON` args: imgsz 640, batch 16, epochs 100, patience 20, seed 0, `deterministic=True`, outputs to Drive so checkpoints survive disconnects. |
| Runs 1-7 | Seven Colab runs, each followed by `val()`, `val(split="test")` and a prediction preview (see the table in section 5). Interrupted runs are continued with `resume=True` from `last.pt` (one run was continued from a second Google account). |
| From device again | Loads `models\best.pt` locally and prints the class names to confirm the 6-class mapping. |

Roboflow exports used (zip name on Drive to run dataset name):

| Dataset name | Roboflow version | Note |
|--------------|------------------|------|
| `aug3` | v2 | 3x augmentation |
| `aug3v2` | v4 | 3x augmentation, revised data |
| `aug5` | v3 | 5x augmentation (unzipped, not trained in this notebook) |
| `aug3_n960` | v5 | used for runs 4-6; `n960` = the planned **n**ano model at **960** px (the tag stayed after the small model was added) |
| `aug3_n960v2` | v6 | revised `aug3_n960`; used for the final run 7 (YOLO26s, 960 px) |

### 3.6 Other

| File | Role |
|------|------|
| `pyproject.toml` / `.python-version` | Dependencies (ultralytics, torch cu126, opencv, imagehash, yt-dlp, ddgs, …) and Python 3.12. |
| `.env.example` | Template for API keys. |
| `DriveLink.txt` | Link to the shared Google Drive folder. |
| `student_encoder_decoder.ipynb` (`10-Trasformeres/`) | Separate transformer exercise, unrelated to this project. |

---

## 4. Problems We Faced

1. **Very little own data.** Started with about 100 photos, mostly pen and pencil, only 1-2 each for ruler, sharpener, etc. Web crawling, APIs and YouTube frames were added.
2. **Domain gap.** About 75-80% of the data was web/API images, many of them cartoonish or stock-style, while the real use case is a webcam photo. Fixed partly by capturing webcam images (184 on Nov 29) and friends' shooting sessions, and by building val/test from own photos only.
3. **Crawler instability.** DuckDuckGo search calls failed or were rate-limited, so retries, sleeps and resume-friendly numbering were added. YouTube download avoids ffmpeg by taking video-only streams.
4. **Duplicates and leakage.** Roboflow augmentation produces 3 copies per source, so naive splits can leak. `check_leakage.py` showed no name overlap but found perceptual near-duplicates of train in 15/97 val and 13/256 test images. The chunked split in `upload_split.py` was added for the same reason.
5. **Large val-test gap.** First run: val mAP50 0.629 vs test mAP50 0.434. Val and test come from different distributions, and test is small.
6. **Crowded images dominate.** About 12% of images held 58% of all objects. Removing crowded sources (dataset B) did **not** help (test-sparse mAP50/mAP50-95: A 0.599/0.458 vs B 0.582/0.403), so that idea was dropped in favour of adding more carefully labelled camera images.
7. **Label quality.** Roboflow auto-labels were only partly reviewed (~50 images). The disagreement script flagged 26 boxes (14 unique sources), mostly marker/pen/pencil confusions.
8. **Weak classes.** Marker was weakest on the first test run (recall 0.22); pencil was weakest on validation in the final run (R 0.541). Eraser has only 13 val instances, so its validation metrics are unstable.
9. **Hardware.** 4 GB VRAM limits batch size and image size; later experiments and the final YOLO26s model moved to Colab (T4).
10. **Image-size mix-up.** The `n960` tag means nano at 960 px, but runs 4 and 5 (nano, then small) were trained with `imgsz=640` (the shared `COMMON` default), so they did not actually use 960. This was noticed and fixed: runs 6 and 7 override it with `imgsz=960`, so the final model **was** trained at 960 px.
11. **File management.** Renaming had to continue `test_<n>` numbering across sessions without clashing with files already on Roboflow, which led to the two-pass rename and the CSV map in `renamev2.py`.
12. **Colab limits.** Sessions disconnect, so every run writes checkpoints to Google Drive and is continued with `resume=True`; one run had to be continued from a second Google account. Reading images from mounted Drive was slow (the notebook shows Ultralytics' slow-storage warning), so datasets are copied and unzipped to `/content` first.
13. **Test set changed between dataset versions.** The test split has 97 images (`aug3`), 88 (`aug3v2`, `aug3_n960`) and 124 (`aug3_n960v2`), so test scores of different runs are not strictly comparable.

---

## 5. End Result

**Final model: YOLO26s** (9,467,502 parameters fused, 20.8 GFLOPs), trained on Google Colab (Tesla T4, Python 3.13, torch 2.14.1+cu130, Ultralytics 8.4.226) as run `aug3_n960sv3` on the `aug3_n960v2` dataset (Roboflow v6): **imgsz 960**, batch 16, up to 100 epochs with patience 20, seed 0, deterministic mode, pretrained `yolo26s.pt`. Evaluated with `model.val()` and `model.val(split="test")` on `best.pt`.

### Overall

| Split | Images | Instances | P | R | mAP50 | mAP50-95 |
|-------|--------|-----------|-------|-------|-------|----------|
| Validation | 141 | 196 | 0.854 | 0.706 | 0.774 | 0.673 |
| **Test** | 124 | 190 | 0.887 | 0.592 | **0.725** | **0.604** |

Inference speed on the T4: about 18.4 ms per image (plus 4 ms pre- and 2.5-4 ms post-processing).

### Per class: validation

| Class | Images | Inst. | P | R | mAP50 | mAP50-95 |
|-------|--------|-------|-------|-------|-------|----------|
| eraser | 11 | 13 | 0.671 | 0.615 | 0.763 | 0.732 |
| marker | 23 | 34 | 0.958 | 0.735 | 0.800 | 0.728 |
| pen | 42 | 52 | 0.773 | 0.808 | 0.825 | 0.736 |
| pencil | 29 | 37 | 0.757 | 0.541 | 0.590 | 0.479 |
| ruler | 33 | 42 | 0.966 | 0.684 | 0.787 | 0.609 |
| sharpener | 18 | 18 | 1.000 | 0.856 | 0.881 | 0.754 |

### Per class: test

| Class | Images | Inst. | P | R | mAP50 | mAP50-95 |
|-------|--------|-------|-------|-------|-------|----------|
| eraser | 22 | 26 | 0.843 | 0.500 | 0.679 | 0.594 |
| marker | 22 | 31 | 0.886 | 0.742 | 0.798 | 0.639 |
| pen | 34 | 65 | 0.886 | 0.596 | 0.751 | 0.599 |
| pencil | 19 | 20 | 0.854 | 0.600 | 0.675 | 0.610 |
| ruler | 22 | 30 | 0.944 | 0.559 | 0.772 | 0.556 |
| sharpener | 17 | 18 | 0.909 | 0.558 | 0.675 | 0.628 |

### Experiment history (Colab runs in `main.ipynb`)

| # | Run name | Model | imgsz | Dataset | Test images |
|---|----------|-------|-------|---------|-------------|
| 1 | `aug3` | YOLO26n | 640 | `aug3` (v2) | 97 |
| 2 | `aug3v2` | YOLO26n | 640 | `aug3v2` (v4) | 88 |
| 3 | `aug3v2s` | YOLO26s | 640 | `aug3v2` (v4) | 88 |
| 4 | `aug3_n960` | YOLO26n | 640 | `aug3_n960` (v5) | 88 |
| 5 | `aug3_n960s` | YOLO26s | 640 | `aug3_n960` (v5) | 88 |
| 6 | `aug3_n960sv2` | YOLO26s | 960 | `aug3_n960` (v5) | 88 |
| 7 | **`aug3_n960sv3`** | **YOLO26s** | **960** | **`aug3_n960v2` (v6)** | **124** |

Run 7 is the final model, and only its full metrics are listed in this README. Because the test split differs between dataset versions, compare runs mainly on the validation split (141 images in every version from v4 on).

### Progression

| Stage | Val mAP50 | Test mAP50 |
|-------|-----------|------------|
| First run (YOLO26n, Roboflow export v1) | 0.629 | 0.434 |
| Final (YOLO26s, `aug3_n960v2`) | 0.774 | 0.725 |

Test mAP50 improved by about 0.29 after adding in-domain camera images, reviewing labels, and moving to augmentation and the larger model. The val set (141 images) and test set (124 images) both contain 18-20 background images.

### Known limits

- **Recall is the weak side.** Precision is 0.85-0.89, but test recall is only 0.592 (val 0.706): the model rarely hallucinates objects but misses about 4 in 10 of them on unseen images.
- **Val-to-test gap is small now** (mAP50 0.774 vs 0.725, mAP50-95 0.673 vs 0.604), much smaller than in the first run (0.629 vs 0.434). Test instance counts per class are still small (18-65), so single-class numbers are noisy.
- **Pencil is the weakest class on validation** (R 0.541, mAP50 0.590, mAP50-95 0.479), but it is not the weakest on test (mAP50 0.675). Eraser has the lowest test recall (0.500). Class rankings flip between splits, so treat per-class conclusions with caution.
- **Marker is the most stable class** (mAP50 0.798-0.800 on both splits); sharpener is the best on validation but drops to 0.675 on test (R 0.556).
- Marker/pen/pencil remain the main confusion pairs (see `annotated_images.py`).

Next steps considered: more own camera photos for the low-recall classes (eraser, ruler, sharpener, pen), a confidence-threshold sweep to trade precision for recall, finishing the label review, and a controlled comparison of 960 px vs 640 px on one fixed test set (runs 5, 6, 7 used different data or sizes).

---

## 6. Notes and Known Quirks

- All paths are hardcoded to `C:\Tamkeen\9-DL_project\...`; change them before running elsewhere.
- `Diagnostics.py` sets `root` to `dataset_new\train` and then appends the split name, which yields `dataset_new\train\<split>\...`. Point `root` at `dataset_new` to get correct counts.
- `evaluation.py` assumes run folders `stationery_v1`, `A`, `B` under `runs/detect/`.
- `report_test.py` reads `dataset/data_eval.yaml`, which must exist in the export.
- Dataset and weights are gitignored. Get the dataset with `scripts/download_dataset.py` (GitHub Release) or from the Drive link; get `best.pt` from the Drive run folder.
- **Data licensing and privacy:** the dataset mixes web-crawled images (DuckDuckGo, Pixabay, Wikimedia Commons, YouTube frames) with photos taken by the team and friends.
