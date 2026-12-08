"""
fetch_meta_ads.py — weekly pull of the Meta Ad Library for the "Warhammer" Facebook page (page ID 230219510706368),
active + inactive, via Apify's apify/facebook-ads-scraper. Task 6.

  python scripts/fetch_meta_ads.py

!! facebook.com/robots.txt disallows all crawlers and says automated collection needs Meta's written permission.
   The weekly step (META_ADS_ENABLED) stays off unless Emma explicitly accepts that. Meta's own Ad Library API is
   the compliant route (developer account + ID check; covers ads shown in the EU, with reach).

Each run asks only for ads newer than the last pull minus 21 days (first run: since 2026-06-01) and merges by ad id,
so weekly cost stays small (~$0.006 per ad; the 8 Dec baseline of 69 ads cost $0.40). Run cap maxTotalChargeUsd=$1.
Meta discloses no spend, reach or impressions for these (non-political, non-EU-detail) ads.

Outputs: data/jan12/meta_ads_warhammer.csv          one row per ad (dates, active, platforms, theme, link, title)
         data/jan12/meta_ads_warhammer_weekly.csv   ads started / active per week, by theme
"""
import os, re, sys, time, datetime as dt
from pathlib import Path
import requests, pandas as pd

ROOT = Path(__file__).parent.parent
OUT = ROOT / "data" / "jan12"
ADS, WEEKLY = OUT / "meta_ads_warhammer.csv", OUT / "meta_ads_warhammer_weekly.csv"
BASELINE = ROOT / "GAW Apify data" / "Meta_ads_Warhammer_page_since_2026-06-01.csv"   # Emma's 8 Dec themes (local)
PAGE = "230219510706368"
API, ACTOR, MAX_USD = "https://api.apify.com/v2", "apify~facebook-ads-scraper", 1.00
THEMES = [("Warhammer Academy (new players)", r"academy|new to warhammer|getting started|learn to paint"),
          ("Christmas gifting", r"christmas|gift|festive|holiday"),
          ("40k new edition (Armageddon)", r"armageddon|new40k|new edition"),
          ("Warhammer+ subscription", r"warhammer\+|warhammer plus|warhammerplus"),
          ("Tone Pro", r"tone pro|tonepro"),
          ("UK events tour", r"tour|event"),
          ("In-store promo", r"in-store|in store|desk mat")]


def token():
    return os.environ.get("APIFY_TOKEN") or next(
        l.split("=", 1)[1].strip() for l in open(ROOT / ".env") if l.startswith("APIFY_TOKEN="))


def theme(text):
    return next((t for t, p in THEMES if re.search(p, text, re.I)), "other")


def main():
    old = pd.read_csv(ADS, dtype=str, keep_default_na=False) if ADS.exists() else pd.DataFrame()
    since = "2026-06-01" if old.empty else str(dt.date.fromisoformat(old["pulled"].max()) - dt.timedelta(days=21))
    h = {"Authorization": f"Bearer {token()}"}
    body = {"startUrls": [{"url": "https://www.facebook.com/ads/library/?active_status=all&ad_type=all&country=ALL"
                                  f"&is_targeted_country=false&media_type=all&search_type=page&view_all_page_id={PAGE}"}],
            "onlyAdsNewerThan": since, "resultsLimit": 600, "isDetailsPerAd": False, "includeAboutPage": False,
            "enrichWithEcommerceData": False, "onlyTotal": False}
    r = requests.post(f"{API}/acts/{ACTOR}/runs", headers=h, json=body, params={"maxTotalChargeUsd": MAX_USD},
                      timeout=60).json()["data"]
    while r["status"] in ("READY", "RUNNING"):
        time.sleep(20)
        r = requests.get(f"{API}/actor-runs/{r['id']}", headers=h, timeout=60).json()["data"]
    items = requests.get(f"{API}/datasets/{r['defaultDatasetId']}/items", headers=h, timeout=120).json()
    cost = r.get("usageTotalUsd") or 0
    print(f"Meta ads since {since}: {r['status']} · {len(items)} ads · ${cost:.3f} · run {r['id']}")
    today = str(dt.date.today())
    rows = []
    for a in items:
        s = a.get("snapshot") or {}
        body_t = (s.get("body") or {}).get("text", "") if isinstance(s.get("body"), dict) else str(s.get("body") or "")
        text = " ".join(str(x) for x in (s.get("title"), body_t, s.get("linkUrl"), s.get("linkDescription")) if x)
        d = lambda t: dt.datetime.fromtimestamp(t, dt.timezone.utc).date().isoformat() if t else ""
        rows.append({"ad_archive_id": str(a.get("adArchiveID") or a.get("adArchiveId")), "start_date": d(a.get("startDate")),
                     "end_date": d(a.get("endDate")), "active": a.get("isActive"), "versions": a.get("collationCount"),
                     "platforms": "|".join(a.get("publisherPlatform") or []), "theme": theme(text),
                     "title": (s.get("title") or "")[:120], "link": (s.get("linkUrl") or "")[:200], "pulled": today})
    new = pd.DataFrame(rows)
    if not old.empty:
        new = pd.concat([old[~old["ad_archive_id"].isin(new["ad_archive_id"])], new.astype(str)], ignore_index=True)
    if BASELINE.exists():   # keep Emma's hand-checked themes for the ads she classified on 8 Dec
        b = pd.read_csv(BASELINE, dtype=str).set_index("ad_archive_id")
        new["theme"] = new.apply(lambda x: b.loc[x["ad_archive_id"], "theme"] if x["ad_archive_id"] in b.index else x["theme"], axis=1)
        new["market"] = new["ad_archive_id"].map(b["market"]).fillna("")
    new.to_csv(ADS, index=False)
    new["start_week"] = pd.to_datetime(new["start_date"]).dt.to_period("W-SUN").dt.start_time.dt.date.astype(str)
    w = new.groupby(["start_week", "theme"]).size().rename("ads_started").reset_index()
    w.to_csv(WEEKLY, index=False)
    print(f"  {len(new)} ads on file · " + ", ".join(f"{k} {v}" for k, v in new["theme"].value_counts().items()))
    if cost > MAX_USD:
        raise SystemExit(f"run cost ${cost:.2f} > ${MAX_USD:.2f}")


if __name__ == "__main__":
    main()
