"""
backfill_storefinder_weekly.py — one Wayback capture per ISO week of warhammer.com/api/storefinder
(June 2025 → today). Counts GW stores, independent stockists and Full Pro range-tagged indies
(stockRange ends _T150). One CDX query + one request per week, 5 s apart.
Output: data/jan12/storefinder_wayback_weekly.csv (cached; re-runs fetch only new weeks).
Note: Wayback has no capture of this endpoint after 2026-04-05 (checked 2026-12-08), and captures
carry no stockRange field, so Pro counts are only available from the live daily feed (13 Oct 2026 →).
"""
import re, gzip, json, time, datetime as dt
from pathlib import Path
import requests, pandas as pd

ROOT = Path(__file__).parent.parent
OUT = ROOT / "data" / "jan12" / "storefinder_wayback_weekly.csv"
URL = "https://www.warhammer.com/api/storefinder"
HDR = {"User-Agent": "research-dashboard/1.0 (weekly archive read)"}

def captures():
    r = requests.get("https://web.archive.org/cdx/search/cdx", headers=HDR, timeout=60, params={
        "url": "warhammer.com/api/storefinder", "output": "json", "filter": "statuscode:200",
        "fl": "timestamp", "from": "20250601", "collapse": "timestamp:8"})
    weeks = {}
    for (ts,) in r.json()[1:]:
        y, w, _ = dt.date(int(ts[:4]), int(ts[4:6]), int(ts[6:8])).isocalendar()
        weeks.setdefault(f"{y}-W{w:02d}", ts)
    return weeks

def counts(ts):
    c = requests.get(f"https://web.archive.org/web/{ts}id_/{URL}", headers=HDR, timeout=180).content
    if c[:2] == b"\x1f\x8b": c = gzip.decompress(c)
    data = json.loads(c)
    # de-duplicate exactly as fetch_gw_storefinder.location_key does, so counts match the live series
    norm = lambda x: re.sub(r"[^a-z0-9]+", "", str(x or "").lower())
    def key(s):
        if s.get("isWarHammerStore"): return f"gw:{s.get('objectID')}"
        g = s.get("_geoloc") or {}
        return f"in:{norm(s.get('name'))}@{round(g.get('lat', 0) or 0, 3)},{round(g.get('lng', 0) or 0, 3)}"
    uniq = {}
    for s in data: uniq.setdefault(key(s), s)
    gw = [s for s in uniq.values() if s.get("isWarHammerStore")]
    ind = [s for s in uniq.values() if not s.get("isWarHammerStore")]
    return {"gw_stores": len(gw), "indie_stockists": len(ind), "indie_raw_entries": sum(1 for s in data if not s.get("isWarHammerStore")),
            "indie_with_stock_range": sum(1 for s in ind if s.get("stockRange")),
            "full_pro_range": sum(1 for s in ind if str(s.get("stockRange") or "").endswith("_T150"))}

def main():
    done = pd.read_csv(OUT, dtype=str) if OUT.exists() else pd.DataFrame(columns=["iso_week"])
    rows = done.to_dict("records")
    for wk, ts in sorted(captures().items()):
        if wk in set(done["iso_week"]): continue
        try:
            rows.append({"iso_week": wk, "capture": ts, "date": f"{ts[:4]}-{ts[4:6]}-{ts[6:8]}", **counts(ts)})
            print(wk, rows[-1])
        except Exception as e:
            print(wk, "skipped:", e)
        time.sleep(5)
    pd.DataFrame(rows).sort_values("iso_week").to_csv(OUT, index=False)

if __name__ == "__main__":
    main()
