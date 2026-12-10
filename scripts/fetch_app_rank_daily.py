"""fetch_app_rank_daily.py — Task 17: daily store position and ratings of Warhammer 40,000: The App (+ other GW apps).

Public sources only, no login (robots.txt checked 9 Dec 2026), ~10 requests a day, 3 s apart:
  Apple top-chart RSS (itunes.apple.com/{cc}/rss/topfreeapplications/limit=200[/genre=6012]/json): top FREE apps,
     overall and Lifestyle (genre 6012), US and GB. Apple returns the top 100 only; rank blank = not in the top 100.
  Apple iTunes Lookup API: ratings count and average rating of the 40k app, US and GB (stand-in for installs).
  Google Play app page (hl=en, gl=US / GB): rating (per country), reviews count (worldwide), downloads band.
  Google Play Lifestyle top-charts page (gl=US / GB): the public page shows only the first ~50 apps; 'rank' here is the
     order the app first appears on that page (approximate), blank = not on the page.
Output: data/jan12/app_rank_daily.csv
  date, store, country, chart, app, rank, chart_size, ratings_count, rating, downloads, note
  python scripts/fetch_app_rank_daily.py
"""
import re, sys, time
from datetime import datetime, timezone
from pathlib import Path
import requests, pandas as pd

ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
from build_app_rank_history import parse_play

OUT = ROOT / "data" / "jan12" / "app_rank_daily.csv"
H = {"User-Agent": "research-dashboard/1.0 (daily app chart read; low volume)"}
TODAY = datetime.now(timezone.utc).strftime("%Y-%m-%d")
IOS = {"6443503982": "Warhammer 40,000: The App", "6467856784": "Warhammer Age of Sigmar", "6479447973": "Kill Team: The App",
       "1207779766": "(OLD) Warhammer 40,000: The App"}
PLAY = {"com.gamesworkshop.w40k": "Warhammer 40,000: The App", "com.gamesworkshop.aos4": "Warhammer Age of Sigmar",
        "com.gamesworkshop.kt3": "Kill Team: The App"}
_last = [0.0]


def get(url, **kw):
    time.sleep(max(0, 3 - (time.time() - _last[0])))
    _last[0] = time.time()
    try:
        r = requests.get(url, headers=H, timeout=60, **kw)
        return r if r.status_code == 200 else None
    except requests.RequestException:
        return None


def main():
    rows = []
    for cc in ("us", "gb"):
        for chart, path in (("top free (all apps)", "limit=200/json"), ("top free Lifestyle", "limit=200/genre=6012/json")):
            r = get(f"https://itunes.apple.com/{cc}/rss/topfreeapplications/{path}")
            if r is None:
                rows.append({"store": "app_store", "country": cc.upper(), "chart": chart, "app": "", "note": "feed unavailable"})
                continue
            ent = r.json().get("feed", {}).get("entry", [])
            ids = [e["id"]["attributes"]["im:id"] for e in ent]
            for i, name in IOS.items():
                rows.append({"store": "app_store", "country": cc.upper(), "chart": chart, "app": name,
                             "rank": ids.index(i) + 1 if i in ids else "", "chart_size": len(ids)})
        r = get("https://itunes.apple.com/lookup", params={"id": "6443503982", "country": cc})
        if r is not None and r.json().get("results"):
            a = r.json()["results"][0]
            rows.append({"store": "app_store", "country": cc.upper(), "chart": "ratings", "app": IOS["6443503982"],
                         "ratings_count": a.get("userRatingCount", ""), "rating": round(a.get("averageUserRating", 0), 3)})
        gl = cc.upper()
        r = get("https://play.google.com/store/apps/details", params={"id": "com.gamesworkshop.w40k", "hl": "en", "gl": gl})
        if r is not None:
            p = parse_play(r.text)
            rows.append({"store": "google_play", "country": gl, "chart": "ratings", "app": PLAY["com.gamesworkshop.w40k"],
                         "ratings_count": p.get("ratings_count", ""), "rating": p.get("rating", ""), "downloads": p.get("downloads", "")})
        r = get("https://play.google.com/store/apps/top/category/LIFESTYLE", params={"hl": "en", "gl": gl})
        if r is not None:
            order = list(dict.fromkeys(re.findall(r"details\?id=([\w.]+)", r.text)))
            for pkg, name in PLAY.items():
                rows.append({"store": "google_play", "country": gl, "chart": "Lifestyle top-charts page (first ~50, approx.)",
                             "app": name, "rank": order.index(pkg) + 1 if pkg in order else "", "chart_size": len(order)})
    new = pd.DataFrame(rows)
    new.insert(0, "date", TODAY)
    cols = ["date", "store", "country", "chart", "app", "rank", "chart_size", "ratings_count", "rating", "downloads", "note"]
    new = new.reindex(columns=cols); new["note"] = new["note"].astype(object)
    for c in ("rank", "chart_size", "ratings_count"):
        new[c] = pd.to_numeric(new[c], errors="coerce").astype("Int64")
    new.loc[(new["store"] == "google_play") & (new["chart"] == "ratings"), "note"] = \
        "Play: rating is for this country; reviews count is worldwide (same on every storefront)"
    if OUT.exists():
        old = pd.read_csv(OUT, dtype=str, keep_default_na=False)
        new = pd.concat([old[old["date"] != TODAY], new.astype(str).replace({"nan": "", "<NA>": ""})], ignore_index=True)
    new.to_csv(OUT, index=False)
    t = new[new["date"] == TODAY]
    print(t[t["app"].str.startswith("Warhammer 40")].to_string(index=False))


if __name__ == "__main__":
    main()
