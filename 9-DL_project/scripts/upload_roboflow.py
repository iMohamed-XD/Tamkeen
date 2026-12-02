import base64, csv, os, time
from pathlib import Path
import requests
from dotenv import load_dotenv

load_dotenv()
API_KEY = os.getenv("ROBOFLOW_API_KEY")
PROJECT = "stationeryv2"                                   # verify in the Roboflow URL
NEW_DIR = Path(r"C:\Tamkeen\9-DL_project\data\new_data_clean")
MAP_CSV = NEW_DIR / "rename_map_v2.csv"
DONE_LOG = NEW_DIR / "uploaded.txt"                        # resume support: one new_name per line
DRY_RUN = False  # True = print only, don't upload

if not API_KEY:
    raise SystemExit("ROBOFLOW_API_KEY missing in .env")
if not MAP_CSV.exists():
    raise SystemExit(f"Run renamev2.py first ( {MAP_CSV} not found)")

done = set(DONE_LOG.read_text().split()) if DONE_LOG.exists() else set()
rows = list(csv.DictReader(MAP_CSV.open(encoding="utf-8")))
todo = [r for r in rows if r["new_name"] not in done]
print(f"{len(rows)} in map, {len(done)} already uploaded, {len(todo)} to upload")

def upload(path, name, split, batch):
    for attempt in range(3):                               # retry transient failures
        try:
            r = requests.post(
                f"https://api.roboflow.com/dataset/{PROJECT}/upload",
                params={"api_key": API_KEY, "name": name, "split": split, "batch": batch},
                data=base64.b64encode(path.read_bytes()),
                headers={"Content-Type": "application/x-www-form-urlencoded"},
                timeout=60)
            r.raise_for_status()
            return r.json()
        except requests.RequestException as e:
            print(f"  attempt {attempt + 1}/3 failed for {name}: {e}")
            time.sleep(3 * (attempt + 1))
    return None

ok = fail = 0
for r in todo:
    path = NEW_DIR / r["session"] / r["new_name"]
    if not path.exists():
        print(f"MISSING {path}")
        fail += 1
        continue
    print(f"{r['new_name']:16s} -> {r['split']:5s} (batch session_{r['session']})")
    if DRY_RUN:
        continue
    res = upload(path, r["new_name"], r["split"], f"friends_session_{r['session']}")
    if res and res.get("success"):
        with DONE_LOG.open("a") as fh:
            fh.write(r["new_name"] + "\n")
        ok += 1
    else:
        print(f"  FAILED: {res}")
        fail += 1
    time.sleep(0.2)                                        # stay under rate limits

print("DRY RUN: nothing uploaded" if DRY_RUN else f"uploaded {ok}, failed {fail}")