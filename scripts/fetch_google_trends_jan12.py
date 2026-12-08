"""
fetch_google_trends_jan12.py — Google Trends weekly interest, Jun 2025 → today, for
"Warhammer", "Tone Pro", "Dawn of War", worldwide and US.
Each term is fetched on its own (its own 0–100 scale, 100 = that term's peak week) and the three
together (shared scale, so "Warhammer" vs "Dawn of War" sizes compare). Google Trends is an index,
not search counts. robots.txt disallows /trends/explore? only; this reads /trends/api/ (~16 requests, 3 s apart).
Output: data/jan12/online_trends.csv
"""
import json, time, datetime as dt, urllib.parse
from pathlib import Path
import requests, pandas as pd

OUT = Path(__file__).parent.parent / "data" / "jan12" / "online_trends.csv"
TERMS = ["Warhammer", "Tone Pro", "Dawn of War"]
GEOS = {"": "worldwide", "US": "US"}
TIME = f"2025-06-01 {dt.date.today().isoformat()}"
S = requests.Session()
S.headers["User-Agent"] = "Mozilla/5.0 (research-dashboard/1.0)"

def get(url, params):
    for i in range(4):
        r = S.get(url, params=params, timeout=60)
        if r.status_code == 200:
            return json.loads(r.text[r.text.index("{"):])
        print("  HTTP", r.status_code, "— waiting", 60 * (i + 1), "s"); time.sleep(60 * (i + 1))
    r.raise_for_status()

def series(terms, geo):
    req = {"comparisonItem": [{"keyword": t, "geo": geo, "time": TIME} for t in terms], "category": 0, "property": ""}
    ex = get("https://trends.google.com/trends/api/explore", {"hl": "en-US", "tz": "0", "req": json.dumps(req)})
    w = next(x for x in ex["widgets"] if x["id"] == "TIMESERIES")
    time.sleep(3)
    data = get("https://trends.google.com/trends/api/widgetdata/multiline",
               {"hl": "en-US", "tz": "0", "req": json.dumps(w["request"]), "token": w["token"]})
    rows = []
    for p in data["default"]["timelineData"]:
        wk = dt.datetime.utcfromtimestamp(int(p["time"])).date().isoformat()
        for t, v in zip(terms, p["value"]):
            rows.append({"week_start": wk, "term": t, "value": v, "partial": bool(p.get("isPartial"))})
    time.sleep(3)
    return rows

def main():
    S.get("https://trends.google.com/trends/", timeout=30)        # session cookie
    out = []
    for geo, label in GEOS.items():
        for t in TERMS:
            out += [dict(r, geo=label, scale="own (term peak = 100)") for r in series([t], geo)]
            print("ok", label, t)
        out += [dict(r, geo=label, scale="shared (3 terms together)") for r in series(TERMS, geo)]
        print("ok", label, "together")
    df = pd.DataFrame(out)[["week_start", "geo", "term", "scale", "value", "partial"]]
    OUT.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(OUT, index=False)
    print(f"✓ {len(df)} rows → {OUT}")

if __name__ == "__main__":
    main()
