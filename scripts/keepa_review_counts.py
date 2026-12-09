"""
keepa_review_counts.py — Amazon review-count history (Keepa COUNT_REVIEWS, csv index 17) for the Armageddon boxes,
Kill Team, and the Jan 12 basket on amazon.com + amazon.co.uk, Jun 2025 → now. Task 6.

  python scripts/keepa_review_counts.py

Products: scripts/keepa_jan12.py ARMAGEDDON + data/jan12/online_amazon_basket_asins.csv.
Keepa only returns review history with rating=1: ~1 token per product + up to 1 more when Keepa refreshes the
rating (≈ 2 tokens × ~50 products per marketplace). Cached in data/keepa_cache/ (git-ignored).

New reviews per week is a rough sales-volume proxy: only a small, unknown share of buyers leave a review, and
Amazon pools reviews across variations/listings of one product. Amazon is a small share of GW sales.
Output: data/jan12/amazon_review_counts_weekly.csv
"""
import sys, json, time, datetime as dt
from pathlib import Path
import requests, pandas as pd
sys.path.insert(0, str(Path(__file__).parent)); import net_retry  # noqa: E402,F401  (survive Wi-Fi drops)

sys.path.insert(0, str(Path(__file__).parent))
import keepa_jan12 as k

OUT = k.OUT / "amazon_review_counts_weekly.csv"


def fetch(asins, domain):
    f = k.CACHE / f"reviews_{domain}_{dt.date.today()}.json"
    if f.exists():
        return json.load(open(f))
    prods = []
    for i in range(0, len(asins), 10):
        chunk = asins[i:i + 10]
        need = 2 * len(chunk)
        while True:
            t = requests.get("https://api.keepa.com/token", params={"key": k.key()}, timeout=30).json()
            if t.get("tokensLeft", 0) >= need:
                break
            wait = (need - t.get("tokensLeft", 0)) * 60 + 5
            print(f"  waiting {wait // 60} min for Keepa tokens", flush=True)
            time.sleep(wait)
        r = requests.get("https://api.keepa.com/product", timeout=180, params={
            "key": k.key(), "domain": domain, "asin": ",".join(chunk), "history": 1, "rating": 1}).json()
        if r.get("error"):
            raise SystemExit(f"Keepa error: {r['error']}")
        prods += r.get("products") or []
        print(f"  {k.DOMAINS[domain][0]}: {len(chunk)} products · {r.get('tokensConsumed')} tokens · {r.get('tokensLeft')} left", flush=True)
    json.dump(prods, open(f, "w"))
    return prods


def main():
    basket = pd.read_csv(k.OUT / "online_amazon_basket_asins.csv", dtype=str)
    rows = []
    for domain, (mkt, _) in k.DOMAINS.items():
        items = {a: ("Armageddon" if "Kill Team" not in v[0] else "Kill Team: Armageddon", v[0]) for a, v in k.ARMAGEDDON.items()}
        for _, b in basket[basket["marketplace"] == mkt].iterrows():
            items.setdefault(b["asin"], (f"basket: {b['group']}", b["title"]))
        for p in fetch(list(items), domain):
            group, title = items.get(p["asin"], ("", ""))
            s = k.series(p.get("csv"), 17)
            if s.empty:
                rows.append({"marketplace": mkt, "group": group, "asin": p["asin"], "title": (p.get("title") or title)[:90],
                             "week_start": "", "reviews_total": None})
                continue
            d = k.daily(s, "2025-06-01", str(dt.date.today()))
            d = d.where(d >= 0)
            d.index = d.index.tz_localize(None)
            wk = d.groupby(d.index.to_period("W-SUN").start_time.date).last()
            for week, v in wk.items():
                rows.append({"marketplace": mkt, "group": group, "asin": p["asin"],
                             "title": (p.get("title") or title)[:90], "week_start": str(week), "reviews_total": v})
    a = pd.DataFrame(rows).sort_values(["marketplace", "asin", "week_start"])
    a["new_reviews_this_week"] = a.groupby(["marketplace", "asin"])["reviews_total"].diff()
    a.to_csv(OUT, index=False)
    have = a.dropna(subset=["reviews_total"])
    print(f"✓ {a['asin'].nunique()} products, {have['asin'].nunique()} with review history → {OUT.relative_to(k.ROOT)}")
    t = have[have["week_start"] >= "2025-06-01"].groupby(["marketplace", "week_start"])["new_reviews_this_week"].sum()
    print(t.unstack(0).tail(12).to_string())


if __name__ == "__main__":
    main()
