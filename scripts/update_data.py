"""ดึงข้อมูลจาก FRED (ฝั่งเซิร์ฟเวอร์ ไม่ติด CORS) แล้วเก็บเป็น JSON ใน data/"""
import json, os, sys, urllib.parse, urllib.request, datetime

KEY = os.environ.get("FRED_API_KEY", "").strip()
if not KEY:
    sys.exit("ไม่พบ FRED_API_KEY (ตั้งค่าใน Settings > Secrets and variables > Actions)")

REQUIRED = ["SAHMREALTIME", "VIXCLS", "GEPUCURRENT", "GDP"]
EQUITY = ["BOGZ1LM883164115Q", "NCBEILQ027S"]  # ต้องสำเร็จอย่างน้อย 1 ตัว
OUT = os.path.join(os.path.dirname(__file__), "..", "data")


def fetch(series_id):
    q = urllib.parse.urlencode({"series_id": series_id, "api_key": KEY,
                                "file_type": "json", "observation_start": "1995-01-01"})
    req = urllib.request.Request("https://api.stlouisfed.org/fred/series/observations?" + q,
                                 headers={"User-Agent": "fear-greed-dashboard"})
    with urllib.request.urlopen(req, timeout=60) as r:
        obs = json.load(r)["observations"]
    data = {o["date"]: float(o["value"]) for o in obs if o["value"] not in (".", "")}
    if len(data) < 5:
        raise ValueError("ข้อมูลว่าง")
    return data


def save(series_id, data):
    path = os.path.join(OUT, series_id + ".json")
    try:
        with open(path, encoding="utf-8") as f:
            old = json.load(f)
        if old.get("data") == data:
            print(series_id, "ไม่มีการเปลี่ยนแปลง")
            return
    except Exception:
        pass
    doc = {"updated": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="minutes"),
           "data": data}
    with open(path, "w", encoding="utf-8") as f:
        json.dump(doc, f, separators=(",", ":"))
    print(series_id, "อัปเดตแล้ว", len(data), "รายการ")


failed, eq_ok = [], 0
for sid in REQUIRED + EQUITY:
    try:
        save(sid, fetch(sid))
        if sid in EQUITY:
            eq_ok += 1
    except Exception as e:
        print("ล้มเหลว", sid, e)
        if sid in REQUIRED:
            failed.append(sid)
if eq_ok == 0:
    failed.append("equity(" + ",".join(EQUITY) + ")")
if failed:
    sys.exit("ดึงไม่สำเร็จ: " + ", ".join(failed))
