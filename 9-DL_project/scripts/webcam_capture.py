import cv2
from pathlib import Path

OUT = Path(r"C:\Tamkeen\9-DL_project\webcam_test")
OUT.mkdir(parents=True, exist_ok=True)

cap = cv2.VideoCapture(0, cv2.CAP_DSHOW)       # CAP_DSHOW: faster/more stable on Windows
cap.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)

n = len(list(OUT.glob("frame_*.jpg")))         # continue numbering across runs
print("S = save frame, Q = quit")

while True:
    ok, frame = cap.read()
    if not ok:
        print("Camera read failed")
        break
    view = cv2.flip(frame, 1)          # mirrored preview, feels natural like a mirror
    cv2.putText(view, f"saved: {n}  (S=save, Q=quit)", (10, 30),
                cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 0), 2)
    cv2.imshow("webcam capture", view)        # overlay is only on the preview
    key = cv2.waitKey(1) & 0xFF
    if key == ord("s"):
        n += 1
        cv2.imwrite(str(OUT / f"frame_{n:04d}.jpg"), frame)   # saves the clean frame
    elif key == ord("q"):
        break

cap.release()
cv2.destroyAllWindows()