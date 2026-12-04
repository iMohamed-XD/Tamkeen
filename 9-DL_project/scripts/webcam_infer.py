import time
from pathlib import Path

import cv2
import torch
from ultralytics import YOLO

# ---------------- config ----------------
WEIGHTS = r"C:\Tamkeen\9-DL_project\models\best.pt"
SNAP_DIR = Path(r"C:\Tamkeen\9-DL_project\webcam_snapshots")
CAM_INDEX = 0          # try 1 or 2 if you have several cameras / virtual cams
IMGSZ = 960            # MUST match training size (run name says n960); lower = faster but less accurate
CONF = 0.25            # starting confidence threshold, adjustable live with + / -
MIRROR = True         # True = mirror view like a selfie (inference also runs on the mirrored frame)
# ----------------------------------------

SNAP_DIR.mkdir(parents=True, exist_ok=True)

use_gpu = torch.cuda.is_available()
device = 0 if use_gpu else "cpu"
print(f"device: {'GPU ' + torch.cuda.get_device_name(0) if use_gpu else 'CPU'}")

model = YOLO(WEIGHTS)
print("classes:", model.names)

cap = cv2.VideoCapture(CAM_INDEX, cv2.CAP_DSHOW)   # CAP_DSHOW: same backend as your webcam_capture.py
cap.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)
if not cap.isOpened():
    raise SystemExit(f"Cannot open camera {CAM_INDEX}")

print("Keys: Q = quit | S = save annotated frame | + / - = confidence +-0.05")

fps, t_prev, snaps = 0.0, time.perf_counter(), 0
while True:
    ok, frame = cap.read()
    if not ok:
        print("Camera read failed")
        break
    if MIRROR:
        frame = cv2.flip(frame, 1)                 # flip BEFORE inference so drawn labels are not mirrored

    # inference: half precision only on GPU; verbose off to avoid console spam
    res = model.predict(frame, imgsz=IMGSZ, conf=CONF, device=device,
                        half=use_gpu, verbose=False)[0]
    view = res.plot()                              # BGR image with boxes + "class conf" labels

    # smoothed FPS (exponential moving average)
    now = time.perf_counter()
    fps = 0.9 * fps + 0.1 * (1.0 / max(now - t_prev, 1e-6))
    t_prev = now

    # per-frame detection counts per class
    counts = {}
    for c in res.boxes.cls.int().tolist():
        counts[model.names[c]] = counts.get(model.names[c], 0) + 1
    info = f"FPS {fps:4.1f} | conf {CONF:.2f} | " + ", ".join(f"{k}:{v}" for k, v in counts.items())
    cv2.putText(view, info, (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)

    cv2.imshow("stationery detector", view)
    key = cv2.waitKey(1) & 0xFF
    if key == ord("q"):
        break
    elif key == ord("s"):
        snaps += 1
        cv2.imwrite(str(SNAP_DIR / f"snap_{snaps:04d}.jpg"), view)
    elif key in (ord("+"), ord("=")):
        CONF = min(0.95, CONF + 0.05)
    elif key in (ord("-"), ord("_")):
        CONF = max(0.05, CONF - 0.05)

cap.release()
cv2.destroyAllWindows()