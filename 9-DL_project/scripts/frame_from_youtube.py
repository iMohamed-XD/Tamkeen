import cv2
from pathlib import Path
import yt_dlp

SEARCHES = [                                      # ytsearchN: = top N videos for the query
    "ytsearch5:pencil case tour stationery",
    "ytsearch5:school supplies on desk ruler eraser sharpener",
    "ytsearch5:stationery haul",
]
OUT = Path(r"C:\Tamkeen\9-DL_project\data_web\multi\youtube")
OUT.mkdir(parents=True, exist_ok=True)
EVERY_SEC = 2                                     # one frame per 2 s
MAX_SEC = 300                                     # skip videos longer than 5 min
MAX_FRAMES_PER_VIDEO = 40                         # cap per video, avoids near-duplicates

opts = {
    # video-only mp4 up to 720p: no audio merge, so ffmpeg is NOT required
    "format": "bv*[height<=720][ext=mp4]/b[height<=720][ext=mp4]/b[height<=720]",
    "outtmpl": str(OUT / "%(id)s.%(ext)s"),
    "quiet": True,
    "ignoreerrors": True,                         # a failed video returns None instead of crashing
    "match_filter": yt_dlp.utils.match_filter_func(f"duration < {MAX_SEC}"),
}

with yt_dlp.YoutubeDL(opts) as ydl:
    for search in SEARCHES:
        result = ydl.extract_info(search, download=True)
        for info in (result or {}).get("entries", []):
            if not info:                          # skipped or failed entry
                continue
            video = Path(ydl.prepare_filename(info))
            if not video.exists():                # filtered out by duration
                continue
            cap = cv2.VideoCapture(str(video))
            step = max(1, int((cap.get(cv2.CAP_PROP_FPS) or 30) * EVERY_SEC))
            i = saved = 0
            while saved < MAX_FRAMES_PER_VIDEO:
                ok, frame = cap.read()
                if not ok:
                    break
                if i % step == 0:
                    cv2.imwrite(str(OUT / f"{video.stem}_{saved:04d}.jpg"), frame)
                    saved += 1
                i += 1
            cap.release()
            video.unlink()                        # delete the video, keep the frames
            print(video.stem, saved, "frames")